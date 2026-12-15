"""Draft ES1 (60 supported queries), fill ES2 product placeholders, and list ES4 candidates.
Run from the folder that holds audit_out/. Output goes to es_out/ (do not commit: it contains S01/S02 text).
  python build_es1.py [--audit-dir audit_out] [--es2 es2_queries.csv] [--seed 42]"""
import argparse, csv, json, random, re
from pathlib import Path
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--audit-dir", default="audit_out"); ap.add_argument("--es2", default="es2_queries.csv")
ap.add_argument("--seed", type=int, default=42); a = ap.parse_args()
rnd = random.Random(a.seed); OUT = Path("es_out"); OUT.mkdir(exist_ok=True)
load = lambda p: pd.DataFrame([json.loads(l) for l in open(p, encoding="utf-8") if l.strip()])
P, R = load(Path(a.audit_dir) / "products_clean.jsonl"), load(Path(a.audit_dir) / "reviews_clean.jsonl")
need = {"parent_asin", "title", "store", "review_count"}
assert need <= set(P.columns), f"products missing {need - set(P.columns)}"

txt = lambda v: " ".join(map(str, v)) if isinstance(v, list) else (v if isinstance(v, str) else "")
P["ftext"] = (P.get("features", "").map(txt) + " " + P.get("description", "").map(txt)).str.lower()
short = lambda t: re.split(r"[,|(]| - ", t)[0].strip()[:70]
P["name"] = P.title.map(short)
def form(t):
    t = t.lower()
    for k, v in [("over-ear", "over-ear"), ("over ear", "over-ear"), ("on-ear", "on-ear"), ("on ear", "on-ear"),
                 ("earbud", "earbuds"), ("in-ear", "in-ear"), ("earphone", "in-ear"), ("headset", "headset"), ("headphone", "headphones")]:
        if k in t: return v
    return "other"
P["form"] = P.title.map(form)

pool = P[(P.review_count >= 5) & ~P.get("product_type_suspect", False).astype(bool) & (P.ftext.str.len() > 40)
         & P.store.notna() & P.name.str.len().between(8, 70)].copy()
pool = pool.sample(frac=1, random_state=a.seed).groupby("store").head(2)
print("candidate pool:", len(pool), "products,", pool.store.nunique(), "stores")

rev = R.groupby("parent_asin")["text"].apply(lambda s: " ".join(s.fillna("")).lower())
rows = []
def add(kind, fr, query, ids, ans="", note=""):
    rows.append({"id": f"ES1-{len(rows)+1:02d}", "type": kind, "fr": fr, "query": query,
                 "gold_ids": ";".join(ids), "gold_answer_auto": ans, "status": "TO_VERIFY", "notes": note})

# A. comparisons (20): same form factor, different stores
sh = pool.sample(frac=1, random_state=a.seed); used = set(); n = 0
for _, x in sh.iterrows():
    if n == 20: break
    if x.parent_asin in used or x.form == "other": continue
    m = sh[(sh.form == x.form) & (sh.store != x.store) & ~sh.parent_asin.isin(used | {x.parent_asin})]
    if m.empty: continue
    y = m.iloc[0]; used |= {x.parent_asin, y.parent_asin}; n += 1
    add("comparison", "FR1;FR3;FR4", f"Compare {x['name']} and {y['name']}. Which is better for everyday use?", [x.parent_asin, y.parent_asin],
        note=f"form={x.form}; reviews {x.review_count} vs {y.review_count}")

# B. reviewer-summary (5)
ASPECT = {"comfort": r"comfort|fit|ear.?ache|sore", "battery": r"battery|charge", "sound quality": r"sound|bass|treble",
          "microphone": r"\bmic\b|microphone|call"}
n = 0
for _, x in sh.iterrows():
    if n == 5: break
    if x.parent_asin in used: continue
    txtr = rev.get(x.parent_asin, "")
    best = max(ASPECT, key=lambda k: len(re.findall(ASPECT[k], txtr)))
    if len(re.findall(ASPECT[best], txtr)) < 3: continue
    used.add(x.parent_asin); n += 1
    add("review_summary", "FR3;FR4;RAI2", f"What do buyers say about the {best} of {x['name']}?", [x.parent_asin],
        note=f"aspect={best}; mentions={len(re.findall(ASPECT[best], txtr))}; check both positive and negative views")

# C. needs-based (15)
NEEDS = [("I need earbuds for the gym that handle sweat.", r"sweat|waterproof|ipx|water.?resist"),
 ("Which headphones are good for long gaming sessions?", r"gaming|game"), ("I want noise-cancelling headphones for flights.", r"noise.?cancel|anc"),
 ("I need a headset with a good microphone for calls.", r"microphone|\bmic\b"), ("I want headphones with long battery life.", r"battery"),
 ("I want comfortable over-ear headphones for long use.", r"comfort"), ("I need wireless earbuds that connect to two devices.", r"multipoint|two devices|dual"),
 ("I want bass-heavy headphones.", r"bass"), ("I need foldable headphones for travel.", r"fold"),
 ("I want headphones with a detachable cable.", r"detachable|removable"), ("I need earbuds that stay in while running.", r"running|secure fit|ear.?hook|stay"),
 ("I want headphones that work with my TV.", r"\btv\b|television"), ("I want kids-sized headphones.", r"kids|children"),
 ("I want lightweight on-ear headphones.", r"lightweight|light weight"), ("I want a wired headset for office video meetings.", r"wired|usb")]
for q, rx in NEEDS:
    ok = pool[pool.ftext.str.contains(rx) & pool.parent_asin.map(lambda i: bool(re.search(rx, rev.get(i, ""))))]
    if len(ok) < 2: print("skipped (too few matches):", q); continue
    ids = ok.sort_values("review_count", ascending=False).parent_asin.head(5).tolist()
    add("needs_based", "FR2;FR3;FR4", q, ids, note=f"{len(ok)} matching products in pool; gold = top 5 by review count, widen if needed")

# D. spec lookups (10) from details
def details(r):
    d = r.get("details"); return d if isinstance(d, dict) else {}
if "details" in P:
    cnt = {}
    for _, r in pool.iterrows():
        for k in details(r): cnt[k] = cnt.get(k, 0) + 1
    keys = [k for k, c in sorted(cnt.items(), key=lambda kc: -kc[1]) if c >= max(3, len(pool) * .15)
            and k.lower() not in ("manufacturer", "date first available", "item model number", "asin", "customer reviews", "best sellers rank")][:6]
    per = {k: 0 for k in keys}
    for _, r in sh.iterrows():
        if sum(per.values()) >= 10: break
        for k in keys:
            v = details(r).get(k)
            if v and per[k] < 2 and r.parent_asin not in used:
                used.add(r.parent_asin); per[k] += 1
                add("spec_lookup", "FR1;FR4", f"What is the {k.lower()} of {r['name']}?", [r.parent_asin], ans=str(v)); break

# E. terminology (10), gold = knowledge base entries
TERMS = [("What does impedance mean, and should I worry about it if I only use my phone?", "HKB-003", "Opposition to the signal in ohms | low impedance suits phones and laptops | around 100 ohms and above often benefits from an amplifier | higher ohms does not mean better sound"),
 ("Does higher sensitivity mean better sound?", "HKB-002", "Sensitivity is loudness for a given input in dB per mW | higher is louder at the same input | lower is harder to drive, not worse | not a quality score"),
 ("What is the difference between feedforward, feedback and hybrid noise cancelling?", "HKB-021;HKB-022;HKB-023", "Feedforward mics outside the cup, good for mids, sensitive to wind | feedback mics inside, good at low frequencies, needs careful tuning | hybrid combines both for the widest coverage but is not an automatic guarantee"),
 ("What is LDAC and is it worth looking for?", "HKB-017;HKB-019;HKB-076", "Sony codec up to 990 kbps | modes 330/660/990 | only the top mode meets hi-res criteria | real quality depends on the active mode | Bluetooth cannot pass hi-res audio unaltered"),
 ("What is multipoint, and how is it different from dual audio?", "HKB-030;HKB-077", "Multipoint: one headphone connected to two source devices | does not play both at once | dual audio: one source sends to two receivers"),
 ("What is the difference between IPX4 and IPX7?", "HKB-031", "IPX4 splash resistant | IPX7 submersion up to 1 m for 30 minutes | X means not tested | check case and earbuds separately"),
 ("Are planar magnetic headphones better than dynamic ones?", "HKB-004;HKB-006", "Not necessarily | planar often larger, heavier, pricier and may need more amplification | dynamic is mature and quality depends on implementation"),
 ("What are LE Audio and Auracast?", "HKB-025;HKB-026", "LE Audio is Bluetooth LE based audio with LC3 | Auracast broadcasts to unlimited receivers | needs Core 5.2 or later and LC3 | product support may lag"),
 ("Is transparency mode the same as noise cancelling?", "HKB-043;HKB-020", "Transparency lets outside sound in using the outer mics | depends on ANC hardware | ANC cancels noise with anti-noise | transparency is not hearing protection"),
 ("Does Bluetooth 5.4 sound better than 5.3?", "HKB-029;HKB-028", "No guarantee | 5.4 adds periodic advertising with responses and encrypted advertising data | aimed at IoT and retail | audio quality depends on codec and profiles")]
for q, ids, pts in TERMS: add("terminology", "FR7;FR4", q, ids.split(";"), ans=pts)

pd.DataFrame(rows).to_csv(OUT / "es1_candidates.csv", index=False, quoting=csv.QUOTE_ALL)
print(pd.Series([r["type"] for r in rows]).value_counts().to_string(), "\ntotal:", len(rows), "(target 60)")
if len(rows) < 60: print("Fewer than 60 rows: add the missing rows by hand or relax the pool filters.")

# F. fill ES2 placeholders with products that have no review in the data
if Path(a.es2).exists():
    noev = P[(P.review_count == 0) & ~P.get("product_type_suspect", False).astype(bool) & (P.ftext.str.len() > 40) & P.name.str.len().between(8, 70)]
    pick = noev.sample(3, random_state=a.seed).name.tolist() if len(noev) >= 3 else []
    e2 = pd.read_csv(a.es2)
    for i, nme in enumerate(pick, 1): e2["query"] = e2["query"].str.replace("{P_NO_REVIEW_%d}" % i, nme, regex=False)
    e2.to_csv(OUT / "es2_queries_filled.csv", index=False)

# G. ES4 candidates: mixed reviews
rr = R.assign(r=pd.to_numeric(R.rating, errors="coerce")).groupby("parent_asin").r.agg(n="size", low=lambda s: (s <= 2).sum(), high=lambda s: (s >= 4).sum())
mix = rr[(rr.n >= 6) & (rr.low >= 2) & (rr.high >= 2)].join(P.set_index("parent_asin")[["name", "store", "form", "product_type_suspect"]])
mix[~mix.product_type_suspect.fillna(False).astype(bool)].sort_values("n", ascending=False).to_csv(OUT / "es4_candidates.csv")
print("ES4 candidates:", int((~mix.product_type_suspect.fillna(False).astype(bool)).sum()))
