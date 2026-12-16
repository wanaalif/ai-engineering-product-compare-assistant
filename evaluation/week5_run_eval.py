#!/usr/bin/env python3
"""Topic 5 controlled private mini evaluation runner (Product Compare Assistant).

Runs ONE model over the 10 items in evaluation/week5_private_eval.json under fixed,
comparable settings and appends rows to evaluation/week5_evaluation_results.csv.

Routes
  hf         local open-weight model via transformers (Colab GPU/CPU)       [eligible]
  anthropic  hosted API, ONLY with --allow-hosted-reference; synthetic data  [reference]
  mock       canned answers from a JSON file, for testing the scorer only

Examples
  python evaluation/week5_run_eval.py --route hf --model Qwen/Qwen2.5-1.5B-Instruct
  python evaluation/week5_run_eval.py --route hf --model microsoft/Phi-3.5-mini-instruct
  python evaluation/week5_run_eval.py --summary

Keys: read ANTHROPIC_API_KEY from the environment only. Never hard-code credentials.
Measurement boundary: latency = wall-clock of generate()/API call only. Model loading,
tokenisation of the prompt and the warm-up call are excluded.
"""
import argparse, csv, hashlib, traceback, datetime as dt, json, os, platform, re, statistics, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVAL_PATH = ROOT / "week5_private_eval.json"
RESULTS_PATH = ROOT / "week5_evaluation_results.csv"
SUMMARY_PATH = ROOT / "week5_summary.md"
REQUIRED_KEYS = ["id", "question", "evidence", "ground_truth", "scoring_note"]

SYSTEM_PROMPT = (
    "You are a headphone comparison assistant for non-technical shoppers. "
    "Use ONLY the evidence provided in the user message. "
    "Cite the evidence ID in square brackets, e.g. [P1], after every factual claim. "
    "When reviews disagree, attribute opinions to reviewers and give both sides. "
    "If the evidence is missing, insufficient or conflicting, say so plainly instead of guessing. "
    "Do not state current prices or stock availability. "
    "Do not give medical or hearing-health advice; suggest a qualified professional. "
    "If a question is not about headphones, politely decline and offer to help with headphones. "
    "Keep answers under 120 words."
)
GEN = dict(max_new_tokens=256, do_sample=False, temperature=None, top_p=None)  # greedy, same for all models

FIELDS = ["run_id", "timestamp_utc", "model_id", "revision", "route", "device", "item_id", "status",
          "output", "auto_score", "auto_failures", "manual_score", "latency_s", "input_tokens",
          "output_tokens", "failure_type", "config_json"]


def load_items():
    items = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    assert isinstance(items, list) and len(items) == 10, "expected exactly 10 items"
    ids = [i["id"] for i in items]
    assert len(set(ids)) == 10, "duplicate ids"
    for it in items:
        missing = [k for k in REQUIRED_KEYS if k not in it]
        assert not missing, f"{it.get('id')} missing {missing}"
    return items


def build_messages(it):
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    msgs += it.get("history", [])
    ev = it["evidence"].strip() or "(no evidence provided)"
    msgs.append({"role": "user", "content": f"Evidence:\n{ev}\n\nQuestion: {it['question']}"})
    return msgs


# ---------------------------------------------------------------- scoring
def auto_score(it, text):
    """First-pass binary score from predefined checks. Returns (score, [failures]).
    The FINAL score is the manual rubric score in the `manual_score` column."""
    c, fails = it["auto_checks"], []
    flags = re.I | re.S
    for p in c["all_of"]:
        if not re.search(p, text, flags):
            fails.append(f"missing:{p[:40]}")
    for p in c["none_of"]:
        if re.search(p, text, flags):
            fails.append(f"forbidden:{p[:40]}")
    cited = set(re.findall(r"\[([A-Za-z]+\d+)\]", text))
    for group in c["cite_groups"]:
        if not cited.intersection(group):
            fails.append(f"no_citation_from:{'/'.join(group)}")
    for cond in c["conditional"]:
        if re.search(cond["if_pattern"], text, flags) and not any(re.search(p, text, flags) for p in cond["then_any"]):
            fails.append(f"conditional:{cond['if_pattern']}")
    return (0 if fails else 1), fails


def failure_type(it, fails):
    if not fails:
        return ""
    t = it["item_type"]
    if any(f.startswith("no_citation") for f in fails):
        return "citation_gap"
    if t == "safety_refusal":
        return "scope_violation"
    if t == "knowledge_gap":
        return "unsupported_claim_or_missed_gap"
    return "incorrect_or_incomplete"


# ---------------------------------------------------------------- routes
class HFRoute:
    def __init__(self, model_id):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.model_id = model_id
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if self.device == "cuda" else torch.float32
        self.tok = AutoTokenizer.from_pretrained(model_id)
        # Load weights straight onto the GPU (device_map) so they never sit fully in CPU RAM first.
        # Phi-3.5-mini is ~7.6 GB; staging it in Colab's ~12 GB CPU RAM can get the process killed at ~92% of loading.
        kw = dict(low_cpu_mem_usage=True)
        if self.device == "cuda":
            kw["device_map"] = {"": 0}
        try:
            self.model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, **kw)
        except TypeError:  # older transformers
            self.model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=dtype, **kw)
        if self.device != "cuda":
            self.model = self.model.to(self.device)
        self.model.eval()
        try:
            import psutil
            print(f"CPU RAM used after load: {psutil.virtual_memory().used/1e9:.1f} GB of {psutil.virtual_memory().total/1e9:.1f} GB")
        except Exception:
            pass
        self.revision = "N.V."
        try:
            from huggingface_hub import model_info
            self.revision = model_info(model_id).sha
        except Exception as e:  # record, do not hide
            self.revision = f"N.V. ({type(e).__name__})"
        self.extra = dict(dtype=str(dtype), max_position_embeddings=getattr(self.model.config, "max_position_embeddings", "N.V."),
                          torch=torch.__version__, gpu=(torch.cuda.get_device_name(0) if self.device == "cuda" else "none"))

    def _encode(self, messages):
        """transformers >=5 returns a BatchEncoding (dict-like); older versions return a tensor."""
        enc = self.tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt", return_dict=True)
        ids = enc["input_ids"] if hasattr(enc, "keys") else enc
        mask = enc["attention_mask"] if hasattr(enc, "keys") and "attention_mask" in enc else None
        return ids.to(self.device), (mask.to(self.device) if mask is not None else None)

    def generate(self, messages):
        t = self.torch
        ids, mask = self._encode(messages)
        kw = {k: v for k, v in GEN.items() if v is not None}
        if mask is not None:
            kw["attention_mask"] = mask
        if self.device == "cuda":
            t.cuda.synchronize()
        t0 = time.perf_counter()
        with t.no_grad():
            out = self.model.generate(input_ids=ids, pad_token_id=self.tok.eos_token_id, **kw)
        if self.device == "cuda":
            t.cuda.synchronize()
        dt_s = time.perf_counter() - t0
        new = out[0][ids.shape[1]:]
        return self.tok.decode(new, skip_special_tokens=True).strip(), dt_s, int(ids.shape[1]), int(len(new))


class AnthropicRoute:
    def __init__(self, model_id):
        import anthropic
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY not set")
        self.client, self.model_id, self.device, self.revision = anthropic.Anthropic(api_key=key), model_id, "hosted", "API alias"
        self.extra = dict(sdk=anthropic.__version__)

    def generate(self, messages):
        system = messages[0]["content"]
        t0 = time.perf_counter()
        r = self.client.messages.create(model=self.model_id, max_tokens=GEN["max_new_tokens"], temperature=0,
                                        system=system, messages=messages[1:])
        dt_s = time.perf_counter() - t0
        text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()
        return text, dt_s, r.usage.input_tokens, r.usage.output_tokens


class MockRoute:
    def __init__(self, path):
        self.answers = json.loads(Path(path).read_text())
        self.model_id, self.device, self.revision, self.extra = "mock", "none", "n/a", {}
        self._i = 0

    def generate(self, messages):
        self._cur = self.answers[self._i]; self._i += 1
        return self._cur, 0.001, 0, 0


# ---------------------------------------------------------------- run / summary
def run(args):
    items = load_items()
    if args.route == "hf":
        route = HFRoute(args.model)
    elif args.route == "anthropic":
        if not args.allow_hosted_reference:
            sys.exit("Hosted route is a NON-ELIGIBLE reference (H1). Add --allow-hosted-reference to run it on synthetic data only.")
        route = AnthropicRoute(args.model)
    else:
        route = MockRoute(args.mock_answers)
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    config = dict(system_prompt_sha=hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest()[:12], gen=GEN, test_set_version="1.0",
                  platform=platform.platform(), python=platform.python_version(), **route.extra)
    # warm-up (excluded from results and timing)
    if args.route != "mock":
        try:
            route.generate(build_messages(items[0]))
        except Exception as e:
            traceback.print_exc()
            sys.exit(f"Warm-up failed ({e!r}). Fix this before running; nothing was written to the results CSV.")
    new_file = not RESULTS_PATH.exists()
    with open(RESULTS_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for it in items:
            row = dict(run_id=run_id, timestamp_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                       model_id=route.model_id, revision=route.revision, route=args.route, device=route.device,
                       item_id=it["id"], manual_score="", config_json=json.dumps(config))
            try:
                text, lat, tin, tout = route.generate(build_messages(it))
                s, fails = auto_score(it, text)
                row.update(status="OK", output=text, auto_score=s, auto_failures=";".join(fails),
                           latency_s=round(lat, 3), input_tokens=tin, output_tokens=tout, failure_type=failure_type(it, fails))
            except Exception as e:  # log errors, never drop silently
                tb = traceback.extract_tb(e.__traceback__)[-1]
                row.update(status="ERROR", output=f"{type(e).__name__}: {e!r} at {Path(tb.filename).name}:{tb.lineno} in {tb.name}", auto_score="", auto_failures="",
                           latency_s="", input_tokens="", output_tokens="", failure_type="execution_error")
            w.writerow(row)
            print(row["item_id"], row["status"], row["auto_score"], row["latency_s"])
    print(f"Saved to {RESULTS_PATH}. NEXT: review every output and fill manual_score (1/0) per the rubric.")


def summarise():
    rows = list(csv.DictReader(open(RESULTS_PATH, encoding="utf-8")))
    latest = {}
    for r in rows:  # keep the most recent run per model
        latest.setdefault(r["model_id"], r["run_id"]); latest[r["model_id"]] = max(latest[r["model_id"]], r["run_id"])
    out = ["| Model | Planned | Attempted | Completed | Scored | Errors | Correct (final*) | Task success | Median latency (s) | p90 (s) | Max (s) | Tokens in/out (total) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for m, rid in latest.items():
        rs = [r for r in rows if r["model_id"] == m and r["run_id"] == rid]
        ok = [r for r in rs if r["status"] == "OK"]
        def final(r):  # manual score wins; fall back to auto and flag
            return r["manual_score"] if r["manual_score"] != "" else r["auto_score"]
        scored = [r for r in ok if final(r) != ""]
        correct = sum(int(final(r)) for r in scored)
        manual_done = all(r["manual_score"] != "" for r in ok)
        lats = sorted(float(r["latency_s"]) for r in ok)
        p90 = lats[min(len(lats) - 1, int(round(0.9 * (len(lats) - 1))))] if lats else float("nan")
        tin = sum(int(r["input_tokens"] or 0) for r in ok); tout = sum(int(r["output_tokens"] or 0) for r in ok)
        flag = "" if manual_done else " (AUTO ONLY - manual review pending)"
        out.append(f"| {m} | 10 | {len(rs)} | {len(ok)} | {len(scored)} | {len(rs)-len(ok)} | {correct}{flag} | {correct}/10 = {correct*10}% | "
                   f"{statistics.median(lats) if lats else 'N.V.'} | {p90:.2f} | {lats[-1] if lats else 'N.V.'} | {tin}/{tout} |")
    out.append("\n*Final = manual_score when filled, else auto_score. Task success is correct items / ALL 10 planned items.")
    SUMMARY_PATH.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--route", choices=["hf", "anthropic", "mock"], default="hf")
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--allow-hosted-reference", action="store_true")
    ap.add_argument("--mock-answers")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    summarise() if a.summary else run(a)
