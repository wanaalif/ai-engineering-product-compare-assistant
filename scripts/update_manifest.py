"""Update week3_manifest.json after the Week 4 audit and add the knowledge base as source S06.
Usage (from the repo root):
  python update_manifest.py --manifest data/week3_manifest.json --audit-dir audit_out \
      --kb-index data/processed/kb_v1_index.jsonl --kb-draft "Headphone Technical Knowledge Base v1 (Grounded Draft).md"
A backup (.bak) is made first. Running it twice gives the same result."""
import argparse, hashlib, json, shutil
from datetime import date
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", default="data/week3_manifest.json")
ap.add_argument("--audit-dir", default="audit_out")
ap.add_argument("--kb-index", default="data/processed/kb_v1_index.jsonl")
ap.add_argument("--kb-draft", required=True)
a = ap.parse_args()
TODAY = date.today().isoformat()

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

mp = Path(a.manifest)
if not Path(str(mp) + ".bak").exists(): shutil.copy(mp, str(mp) + ".bak")
m = json.loads(mp.read_text(encoding="utf-8"))
ad = Path(a.audit_dir)

# 1. Counts and hashes from the real files
outs, missing = [], []
def add(path, note):
    p = Path(path)
    if not p.exists(): missing.append(str(p)); return None
    r = rows(p) if p.suffix == ".jsonl" else None
    outs.append({"file": str(p).replace("\\", "/"), "sha256": sha(p), "rows": len(r) if r is not None else None, "note": note})
    return r
P = add(ad / "products_clean.jsonl", "S01 after cleaning; product_type_suspect and review_count added. Suspect products stay in the file but are not indexed.")
R = add(ad / "reviews_clean.jsonl", "S02 after orphan/duplicate processing and pattern-based email/phone redaction; repeated-text, phone-like, and residual HTML-tag findings still need review.")
T = add(ad / "chunks_index.jsonl", "S04 and S05 text chunks used for the index. All S03 chunks and 4 flagged S04 chunks are removed.")
K = add(a.kb_index, "Knowledge base index (S06).")
add(ad / "audit_report.json", "Full-file audit results.")
suspect = sum(bool(r.get("product_type_suspect")) for r in P) if P else None

# 2. Source statuses
status = "Prepared; Week 4 audit done (15/12/2026)"
for r in m["records"]:
    if r["source_id"] != "S06":
        r["status"] = status
by = {r["source_id"]: r for r in m["records"]}
by["S01"]["provenance_limitations"] = ("Licence not stated; 2023 snapshot; description present for about 57% of products; price for about 22%. "
    "About 83% of products have no review in the extract. A title rule flags roughly 15% of products as possible non-headphones; "
    "a fresh 100-item sample suggests about 8% of unflagged products are still not headphones.")
if "Samples removed" not in by["S01"]["access_rights"]:
    by["S01"]["access_rights"] = by["S01"]["access_rights"].rstrip(".") + ". Samples removed from the public repository on 15/12/2026."
if "Samples removed" not in by["S02"]["access_rights"]:
    by["S02"]["access_rights"] = by["S02"]["access_rights"].rstrip(".") + ". Samples removed from the public repository on 15/12/2026."
by["S03"]["status"] = "Prepared; excluded from the retrieval index (little product-comparison content; FR8)"
by["S04"]["access_rights"] = "Open access, CC BY 4.0 (MDPI article page, checked 15/12/2026). Reuse with credit."
by["S05"]["access_rights"] = "Open access, CC BY 4.0 (licence statement printed in the PDF, checked 15/12/2026). Reuse with credit."

# 3. Knowledge base as S06
s06 = {
    "source_id": "S06", "source_filename": Path(a.kb_draft).name,
    "source_sha256": sha(a.kb_draft) if Path(a.kb_draft).exists() else None,
    "prepared_output": a.kb_index.replace("\\", "/"),
    "prepared_sha256": sha(a.kb_index) if Path(a.kb_index).exists() else None,
    "processing_note": ("build_kb_index.py; 80 draft entries, " + (str(len(K)) if K else "77") + " indexed; HKB-061, HKB-062 and HKB-065 excluded "
        "(hearing-health content, FR8); entries scoring below 0.50 would be excluded; grade set from the score by the rubric; "
        "source tags and 'n/g' removed from the text; source URLs kept in source_urls"),
    "source_version": "Headphone Technical Knowledge Base v1 (Grounded Draft), 20 Nov 2026, with later edits",
    "access_rights": "Written by the project author as paraphrases of public web pages; no source text is meant to be reproduced. Source page licences were not checked.",
    "provenance_limitations": "Many claims rest on vendor or retail blogs and are graded B or C. Claim-by-claim checking against the sources is not complete. Not a pipeline input of the Week 3 run.",
    "status": "Indexed; claim check pending",
}
m["records"] = [r for r in m["records"] if r["source_id"] != "S06"] + [s06]

# 4. Week 4 block
m["updated_at_utc"] = TODAY
m["week4_audit"] = {
    "note": "Week 3 hashes above are unchanged. The Week 4 outputs below are derived from them.",
    "quality_gate": "GO WITH CONDITIONS (private coursework use; do not publish S01 or S02 content)",
    "excluded_records": {"S01": "5 records with blank title", "S02": "13 reviews with blank text"},
    "suspect_products": suspect,
    "outputs": outs,
}
mp.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("manifest updated:", mp, "| backup:", str(mp) + ".bak")
if missing: print("files not found (skipped):", missing)
