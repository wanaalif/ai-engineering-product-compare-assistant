"""Run in Colab after week3_pipeline.ipynb and the audit notebook (same session or restored files)."""
import json, re
from pathlib import Path
import pandas as pd

RAW = Path("/content/week3_project/data/raw")
OUT = Path("audit_out")

def rows(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

blank = lambda v: not isinstance(v, str) or v.strip() in ("", "None")

# 1. Why records were excluded (same rules as the Week 3 pipeline)
def why_meta(r):
    return ";".join(f"blank {k}" for k in ("parent_asin", "title") if blank(r.get(k)))

def why_review(r):
    why = []
    if blank(r.get("parent_asin")): why.append("blank parent_asin")
    if r.get("rating") is None: why.append("no rating")
    if not isinstance(r.get("text"), str) or not r["text"].strip(): why.append("blank text")
    return ";".join(why)

for name, fn in [("s01_headphones_meta.jsonl", why_meta), ("s02_headphones_reviews.jsonl", why_review)]:
    if (RAW / name).exists():
        reasons = [w for w in map(fn, rows(RAW / name)) if w]
        print(name, len(reasons), "excluded:", pd.Series(reasons).value_counts().to_dict())

# 2. Improved product-type flag (v2)
HEADPHONE = re.compile(r"head ?phones?|head ?sets?|ear ?phones?|ear ?buds?|ear ?pods|(over|on|in)[- ]ear", re.I)
ACCESSORY = re.compile(
    r"(?<!charging )(?<!carrying )\bcase (for|compatible)\b|\b(hard|leather|wallet|flip|protective|skin) case\b(?!.*\bcharging\b)|\bcase cover\b"
    r"|\breplacement (ear|usb|cable|leather)|\bear ?tips\b.*\b(compatible|replacement|stabilizer)\b"
    r"|\b(cable|wire|cord) clips?\b|\bcharging cable\b.*\bfor\b|\bcables?\b[^,]*\breplacement for\b"
    r"|\b(wireless )?charger for\b|\badapter (&|and) splitter\b", re.I)

def suspect(title):
    title = title or ""
    return bool(ACCESSORY.search(title)) or not HEADPHONE.search(title)

P = pd.DataFrame(rows(OUT / "products_clean.jsonl"))
old_ids = set(pd.read_csv(OUT / "type_check_sample.csv").parent_asin)
P["product_type_suspect"] = P.title.map(suspect)
print("v2 suspects:", int(P.product_type_suspect.sum()))
fresh = P[~P.parent_asin.isin(old_ids)]
pd.concat([g.sample(min(50, len(g)), random_state=7) for _, g in fresh.groupby("product_type_suspect")])[
    ["parent_asin", "title", "product_type_suspect"]].assign(is_headphone="").to_csv(
    OUT / "type_check_sample_v2.csv", index=False)
P.to_json(OUT / "products_clean.jsonl", orient="records", lines=True, force_ascii=False)

# 3. Build the text index input: drop chosen chunks and, if agreed, all of S03
EXCLUDE_S03 = True
DROP_IDS = set(pd.read_csv("flagged_chunks_decided.csv").query("drop == 'y'").record_id)
T = pd.DataFrame(rows(OUT / "chunks_clean.jsonl"))
keep = ~T.record_id.isin(DROP_IDS)
if EXCLUDE_S03:
    keep &= T.source_id != "S03"
T[keep].to_json(OUT / "chunks_index.jsonl", orient="records", lines=True, force_ascii=False)
print("chunks kept:", int(keep.sum()), "of", len(T))
