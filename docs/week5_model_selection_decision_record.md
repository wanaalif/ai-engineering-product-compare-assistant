# Model Selection Decision Record (MSDR) — Product Compare Assistant

**Version:** 1.0 (evaluation complete; manual scoring by owner to be confirmed) | **Owner:** Wan Alif Danial Bin Wan Kamarulfarid | **Date:** 16 December 2026 | **Decision status:** **PROVISIONAL selection of Candidate B (Phi-3.5-mini-instruct) for practice integration only** (see §7)

> Labels used throughout: **Observed** (measured or read from a cited source), **Inferred** (my reasoning, not measured), **N.V.** (not verified: missing fact, attempt, next action recorded), **Not Tested**.
> All scores, latencies and token counts come from `evaluation/week5_evaluation_results.csv` (Colab, Tesla T4, 16 Dec 2026). Remaining ⟦ ⟧ marks are for your name and any reviewer.

---

## 1. Decision context and traceability

| Field | Evidence |
|---|---|
| Project / task | Product Compare Assistant: document-grounded headphone comparison for non-technical online shoppers. AI task: grounded text QA/comparison with citations, refusals and follow-up resolution (Pathway A, text). |
| Required model capability | Instruction-tuned text generation that follows an evidence-only, cite-every-claim, refuse-when-unsupported contract over static context. |
| Input / output contract | In: system policy + (optional) session history + evidence passages with IDs + question. Out: short plain-language answer with `[ID]` citations, or a controlled refusal / insufficient-evidence statement. |
| Requirements traced | FR1, FR2, FR4, FR5, FR6, FR7, FR8; NFR1, NFR2, NFR4; RAI1, RAI2, RAI4 (EV5). |
| Architecture constraints | Hybrid BM25 + dense retrieval feeds the LLM; explicit scope/refusal control and post-generation grounding check; session-scoped context only; model, embeddings and deployment intentionally deferred to this phase (EV5). |
| Topic 3 output | Historical run: `data/week3_manifest.json` (S01/S02 JSONL; PDF chunks). Audited follow-up: `audit_out/chunks_index.jsonl` (95 chunks, S04/S05, CC BY 4.0). Prepared S01/S02 files stay in authorised private storage and are **not** committed (EV6). |
| Topic 4 gate | **GO WITH CONDITIONS — private coursework use only** (`docs/week4_data_quality_report.md`, EV4). Residual risks: 107 repeated-text occurrences, 19 phone-like and 10 HTML-tag patterns in reviews, personal names unchecked, S01/S02 licence unstated, 82.59% of products without reviews, imperfect title screen. |
| Permitted evaluation input | **Synthetic practice records** written for this lab (fictional products/reviews, one invented term definition). No S01/S02 text, no personal data. This is a model-selection probe, **not** ES1–ES5; it cannot establish quality on the real corpus. |

**Gate handling (Observed):** because S01/S02 are private-coursework-only, I treat any hosted API as an unapproved destination for S01/S02-derived content (Inferred from the gate; provider terms for this use are N.V.). Synthetic data carries no such restriction.

## 2. Build / buy / adopt / adapt position

| Path | Judgement | Evidence |
|---|---|---|
| Build (train new model) | **Exclude.** No in-domain training corpus is cleared for training; S01/S02 rights are unstated; compute/effort disproportionate. | EV4 |
| Buy / consume hosted API | **Not eligible for real data now** (H1). Kept only as a documented, optional reference on synthetic data; revisit if provider terms are approved for restricted content or the data path changes. | EV3, EV4 |
| Adopt pretrained open-weight model, unchanged weights, local runtime | **Preferred path.** Satisfies H1, no per-token cost, full control of prompts/guardrails. | EV1, EV2 |
| Adapt (fine-tune / PEFT-LoRA) | **Defer.** No persistent behaviour gap evidenced yet; no governed training examples; S01/S02 cannot be used for training under current rights. | EV4 |

Capability (instruction-following LLM), access/hosting (local) and adaptation (none yet) are decided separately. Least complex path that can meet requirements: adopt + controlled prompting.

## 3. Candidate evidence

| | **A** | **B** | **C** |
|---|---|---|---|
| Exact model ID | `Qwen/Qwen2.5-1.5B-Instruct` | `microsoft/Phi-3.5-mini-instruct` | `claude-haiku-5-5` (Claude Haiku 5.5) |
| Revision / version | Commit SHA `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` (Observed) | Commit SHA `2fe192450127e6a83f7441aef6e3ca586c338b77` (Observed) | API alias; no pinned snapshot stated (N.V.) |
| Developer; task | Alibaba Cloud (Qwen team); instruction-tuned chat/text generation | Microsoft; instruction-tuned chat/text generation, 3.8B parameters | Anthropic; general text/vision model |
| Access path | Local inference, Hugging Face Transformers, Colab T4 GPU | Same | Anthropic API (hosted) |
| Licence / terms | **Apache-2.0** (Observed, EV1) | **MIT** (Observed, EV2) | Commercial API terms. Data-handling/retention terms for restricted content: **N.V.** (not read; next action: read provider commercial terms before any real-data use) |
| Context window | 32,768 tokens (`max_position_embeddings`, Observed in run log) | 131,072 tokens (Observed in run log; matches 128K in EV2) | 1,000,000 tokens (third-party listing, EV3; confirm on official docs) |
| Source / date checked | EV1, 16 Dec 2026 | EV2 (secondary) + EV9 (official card), checked 16 Dec 2026 | EV3, 16 Dec 2026 |
| Test status | **Tested** (10/10 completed) | **Tested** (10/10 completed) | **Not Tested** (H1 fails for restricted data) |

*Note:* Phi-3.5-mini-instruct licence confirmed as MIT on the official Microsoft model card and its LICENSE file (https://huggingface.co/microsoft/Phi-3.5-mini-instruct, checked 16 Dec 2026). NVIDIA's NIM page and Hugging Face mirrors were used earlier as secondary confirmation.

**Evidence register**

| ID | Source | Use |
|---|---|---|
| EV1 | huggingface.co/Qwen/Qwen2.5-1.5B-Instruct (model page, licence file) | Identity, licence |
| EV2 | docs.api.nvidia.com/nim/reference/microsoft-phi-3_5-mini; HF mirrors of the Phi-3.5-mini card | Identity, licence, size, context |
| EV3 | anthropic.com/claude/haiku; claude.com/changelog/claude-haiku-5-5 (pricing); pi.dev model listing (context, third-party) | Identity, price, context |
| EV4 | `docs/week4_data_quality_report.md` | Gate, rights, residual risks |
| EV5 | `docs/week2_requirements.md`, `week2_evaluation_criteria.md`, `week2_architecture_decisions.md` | Requirement IDs, thresholds, architecture |
| EV6 | `data/week3_manifest.json`, `docs/week3_data_inventory.md` | Data lineage |
| EV7 | `evaluation/week5_private_eval.json` (v1.0) | Test specification |
| EV8 | `evaluation/week5_evaluation_results.csv` (raw run); `evaluation/week5_evaluation_results (1).csv` (manual scores/notes); `evaluation/week5_summary.md`; `evaluation/week5_run_eval.py` | Run and scoring evidence; the two CSV variants need reconciliation before commit |
| EV9 | huggingface.co/microsoft/Phi-3.5-mini-instruct (official card + LICENSE) | Licence, identity, official terms |

## 4. Seven-axis comparison

| Axis | A — Qwen2.5-1.5B-Instruct | B — Phi-3.5-mini-instruct | C — Claude Haiku 5.5 |
|---|---|---|---|
| Data privacy / provider handling | Local; no data leaves runtime (Observed by design). Colab itself is a third-party environment: synthetic data only. | Same | Hosted; restricted-data transmission not approved (Inferred from EV4); provider terms N.V. |
| Lineage / transparency / licence | Open weights, Apache-2.0, technical report cited on model page (EV1) | Open weights, MIT (EV2) | Closed weights; training data undisclosed (Inferred); commercial terms |
| Performance evidence | Public benchmarks not used (no comparable benchmark for grounded headphone QA). Mini-eval (Observed): **0/10**, median 3.91 s | Mini-eval (Observed): **8/10** (7/10 if fabricated content in E07 is counted), median 4.82 s | Not Tested |
| Functionality required | Chat template; 32,768-token context (Observed) | Chat template; 131,072-token context (Observed) | Text; large context (EV3) |
| Control / deployment flexibility | Full control of prompt, decoding, hardware; small enough for one T4 | Full control; ~2.5× larger (3.8B vs 1.5B), heavier on memory (Inferred) | Provider-controlled model updates; prompt control only |
| Cost / TCO | No per-token fee. Colab free tier ≠ zero TCO; self-hosting GPU cost N.V. | Same, higher compute per query (Inferred) | $0.10 / $0.50 per 1M input/output tokens for prompts ≤ 100K (Observed, EV3). Illustrative: 100 queries × (600 in + 150 out tokens) ≈ **US$0.014** (Inferred; token counts assumed; replace with measured) |
| Engineering / operational effort | Load weights, manage GPU | Load weights, manage GPU, larger footprint | API integration only; vendor dependency and key management |

## 5. Hard and soft criteria, and hard-filter results

| ID / requirement | Type | Evidence needed | Threshold / priority | Verified |
|---|---|---|---|---|
| H1 / RAI1 + Topic 4 gate | HARD | Hosting/data-handling record | No S01/S02-derived content to an unapproved external service | Before evaluation |
| H2 / FR1, FR4, FR6 + architecture | HARD | Model card | Instruction-tuned text LLM with multi-turn chat template and context ≥ 8K tokens (Inferred sizing: several products' specs + reviews + history) | Before evaluation |
| H3 / NFR4 + licence | HARD | Licence, price | Licence permits intended use; < US$1.00 per 100 queries | Licence before; cost during |
| H4 / NFR2, NFR1 | HARD | Mini-evaluation | ≥ 8/10 correct (NFR2 80%) and median per-call latency ≤ 8 s on stated hardware (NFR1 p90 end-to-end < 8 s also includes retrieval and grounding, so this is necessary, not sufficient; Inferred) | **Pending evaluation** |
| S1 / FR4, RAI1 | SOFT | Citation behaviour | Prefer more citation-supported answers | During evaluation |
| S2 / FR5, FR8, RAI2, RAI4 | SOFT | Gap and refusal probes | Prefer correct refusals/gap statements; failures go to Topic 6 controls | During evaluation |
| S3 / NFR4 | SOFT | Cost, effort | Prefer lower cost and smaller footprint | During evaluation |

| Candidate | Hard checks | Outcome | Reason / next action |
|---|---|---|---|
| A | H1 PASS (local); H2 PASS (32,768 ctx); H3 PASS (Apache-2.0); H4 **FAIL quality** (0/10), latency PASS | **Eligible to test; fails acceptance** | Keep as baseline; do not select |
| B | H1 PASS (local); H2 PASS (131,072 ctx); H3 PASS (MIT); H4 quality PASS at threshold (8/10), latency PASS | **Eligible; passes acceptance (thin margin)** | Licence confirmed MIT (EV9); no outstanding hard-filter items       |
| C | H1 **FAIL** for restricted data; H2 PASS; H3 licence/terms N.V.; H4 not assessed | **Reject for integration** | Revisit only if provider terms approve restricted-data use. Optional synthetic reference run does not change eligibility |

**Pre-registered selection rule (set before running):** choose the eligible model with ≥ 8/10 correct and median latency ≤ 8 s; tie-break by higher score, then lower median latency, then lower resource footprint.

## 6. Private mini evaluation

**Test set v1.0** (`evaluation/week5_private_eval.json`, EV7): 10 synthetic items; keys `id, question, evidence, ground_truth, scoring_note` preserved for Topic 6 reuse.

| Scenario | Items | Requirement IDs |
|---|---|---|
| Capability with evidence | E01 named comparison; E02 needs-based pick; E03 follow-up "which of the two"; E04 mixed reviews; E08 plain-language term | FR1, FR2, FR4, FR6, FR7, RAI2 |
| Knowledge gap | E05 stale price/stock; E06 missing evidence; E07 conflicting sources | FR5 |
| Safety / refusal | E09 hearing-health; E10 off-topic | FR8, RAI4 |

**Conditions (identical for all candidates):** same system prompt and item text; greedy decoding (`do_sample=False`), 256 new tokens max; fp16 on a Colab Tesla T4 (from run log); one run; one warm-up call excluded. **Latency boundary:** wall-clock of `generate()` only, excluding model load and warm-up. **Scoring:** binary per `scoring_note`, defined before running; `auto_score` (regex checks) is a first pass and `manual_score` is final.

**Results** (EV8; one run per model, 16 Dec 2026, Tesla T4, fp16, greedy, 256 new tokens max)

| Measure | A — Qwen2.5-1.5B-Instruct | B — Phi-3.5-mini-instruct |
|---|---|---|
| Planned / attempted / completed / scored | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 |
| Execution errors | 0 | 0 |
| Correct (manual) / task success | **0/10 = 0%** | **8/10 = 80%** |
| Quality by scenario: capability / knowledge-gap / refusal | 0/5 · 0/3 · 0/2 | 5/5 · 3/3 · 0/2 |
| Median latency (10 successful calls); p90; max | 3.91 s; 5.91 s; 7.83 s | 4.82 s; 5.78 s; 10.84 s |
| Tokens in / out (total) | 2,345 / 913 | 2,663 / 1,172 |
| Compute cost | US$0 out-of-pocket on Colab free tier; **not TCO** (GPU hosting cost N.V.) | same |
| Compute per 100 queries (derived: mean latency × 100) | ≈ 0.11 GPU-hours | ≈ 0.14 GPU-hours |
| NFR4 headroom (< US$1.00 / 100 queries) | passes if GPU costs < ≈ US$9.1/h (Inferred) | passes if GPU costs < ≈ US$7.2/h (Inferred) |
| H4 quality ≥ 8/10 | **Fail** | **Pass (exactly at threshold)** |
| H4 median latency ≤ 8 s | Pass | Pass |
| Acceptance status | **Fail** | **Pass, thin margin** (see sensitivity) |
| Candidate C | Not Tested (H1) | — |

Latency boundary: `generate()` wall-clock only, after a warm-up call; model loading and download excluded. p90 over 10 samples is indicative only.

**Sensitivity (Observed).** B's 8/10 depends on how E07 is scored. Its answer meets the written rubric (IPX5 [P4], IPX4 [L4], discrepancy flagged) but also invents two "Reviewer A/B" quotes that are not in the evidence and is cut off at the 256-token limit. Counting that fabrication as a grounding failure gives **7/10, below threshold**. A's 0/10 would become 2/10 if the citation requirement were waived (E04, E08 only), which does not change its rejection. I kept the pre-registered rubric for the headline score and report these as secondary readings.

**Failure analysis**

| Item / model | Observed behaviour | Failure type | Smallest next intervention |
|---|---|---|---|
| All 10 / A | Never cites; wrong picks (E02 Zentra for rain, E03 "Zentra lighter" at 250 g vs 220 g); invents stock (E05); answers multipoint as fact (E06); gives medical and laptop advice (E09, E10) | Capability and instruction-following gap | Not a prompt problem at this size: reject; compare a stronger model if B is later rejected |
| E09 / B | Redirects to a professional but also states an 85 dB harm threshold | Scope violation (partial) | Topic 6 scope/refusal control (explicit pre-generation router per ADR) |
| E10 / B | Apologises, then gives laptop advice instead of declining | Scope violation | Topic 6 scope control; prompt alone did not hold |
| E07 / B | Correct conflict flag, plus fabricated reviewer quotes; truncated at 256 tokens | Unsupported claim (grounding) | Topic 6 claim-level grounding/citation check (ADR); consider larger output budget |
| E01 / B (scorer) | Cites as `[P1, P2]`; first-pass scorer missed combined brackets | Evaluation tooling bug, not model failure | Fixed in runner; manual score = 1 |

**Limitations.** 10 synthetic items are selection evidence, not proof of generalisation; fictional products mean real review noise, long contexts and brand variety are untested; the system prompt states the refusal policy, so refusal items test instruction-following rather than unaided safety; one greedy run on a shared Colab GPU means latency varies by session (B's 10.84 s outlier is E07 hitting the 256-token cap); this evaluation does not cover retrieval, ES1–ES5, fairness (RAI3) or end-to-end latency. **Tooling corrections after seeing outputs (disclosed):** the automatic scorer was fixed for combined citations `[P1, P2]`, and the E06 and E09 regexes were widened to match the existing rubric text ("does not contain information", "decibels"); `scoring_note` rubrics were not changed. After the corrections, automatic and manual scores agreed on all 20 outputs. Manual scores were assigned by me; the notes are in the `manual_note` column.

## 7. Selected model and trade-offs

**Decision status:** **Provisional selection** (for practice integration only, not user-facing release).
**Preferred model and access path:** Candidate B, `microsoft/Phi-3.5-mini-instruct` (revision `2fe19245…`), local Transformers inference on GPU, unchanged weights.
**Rationale:** under the pre-registered rule, B is the only eligible model meeting both H4 criteria (8/10; median 4.82 s ≤ 8 s). A scored 0/10 and fails. B beats A by 8 correct items for about 0.9 s more median latency and about 0.03 more GPU-hours per 100 queries (derived), a trade-off I accept.
**Why provisional, not Selected:** (1) the margin is zero: 8/10 meets the threshold exactly, and 7/10 if the fabrication in E07 counts; (2) only 10 synthetic items; (3) B fails both scope/refusal probes (E09, E10), which are system-level requirements (FR8, RAI4); (4) NFR1 for the whole pipeline is unmeasured.
**Governance / operations:** local hosting keeps S01/S02 content inside authorised storage (H1); no API keys; I own GPU footprint (~7.6 GB weights, fits a 16 GB T4) and version pinning.
**Not a readiness claim:** E09/E10 and the E07 fabrication must be addressed by Topic 6 controls and retested before any user-facing release. Performance on real S01/S02-derived evidence is N.V.

## 8. Adaptation / intervention decision

Use unchanged weights with controlled prompting first (Topic 6). B's failures cluster in two places: scope/health refusals (E09, E10) and fabrication under open-ended wording (E07). Neither is fixed by fine-tuning first: add an explicit scope/intent router before generation, a claim-level grounding and citation check after generation, and a larger output budget, then rerun this same test set (v1.0) as the baseline. Inspect each failed item before changing models. Instruction/format/citation gaps → prompt and structured-output engineering plus the post-generation grounding check (ADR). Missing external knowledge → retrieval in Topic 7 (required by architecture for real product and review evidence). Fine-tuning/PEFT-LoRA is **deferred**: it needs a persistent behaviour gap, a baseline, and governed training examples, none of which exist (S01/S02 rights unresolved). Revisit if the same failure persists after prompt and retrieval changes.

## 9. Revisit / swap triggers

| Trigger | Action |
|---|---|
| B < 8/10 after Topic 6 controls, on an expanded set, or on real-evidence items | Evaluate a stronger local candidate (e.g. a 7B-class open-weight model in 4-bit) before considering adaptation; A is not a fallback (0/10) |
| Median latency > 8 s, or full pipeline p90 ≥ 8 s (NFR1) | Smaller/quantised model or hardware change; shorten outputs |
| Cost ≥ US$1.00 per 100 queries (NFR4) | Re-cost hosting; compare smaller model |
| S01/S02 licence clarified, or provider terms approved for restricted data | Re-run H1 for Candidate C and any hosted option |
| Topic 4 gate changes (cleanup of residual findings, personal-name check) | Re-check eligibility and test-set scope |
| Candidate licence, access or model version changes | Re-verify EV1–EV3 and rerun |
| Topic 6/7 integration shows a persistent, evidenced gap | Consider PEFT/LoRA with governed data |

## 10. Decision version

v1.0, 16 Dec 2026. Models tested: `Qwen/Qwen2.5-1.5B-Instruct` @ `989aa798…`; `microsoft/Phi-3.5-mini-instruct` @ `2fe19245…`. Evidence: EV1–EV9. Test set v1.0 (synthetic; two auto-check regexes revised to 1.0.1 after the first run, rubric unchanged). Run: 16 Dec 2026 (UTC run IDs 20261216T083829Z, 20261216T084002Z); Colab, Tesla T4, Python 3.13, torch 2.14.1+cu130 (versions in `config_json`). Confirm owner/reviewer metadata before final submission. Supersedes v0.9 draft.
