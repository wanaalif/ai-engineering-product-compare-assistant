"""Turn the knowledge base draft into index records and print consistency warnings.
Usage: python build_kb_index.py "<draft>.md" kb_v1_index.jsonl   (the draft is not changed)"""
import json, re, sys
from pathlib import Path

SRC = Path(sys.argv[1]); OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "kb_v1_index.jsonl")

EXCLUDE = {"HKB-061", "HKB-062", "HKB-065"}   # hearing-health content (conflicts with FR8)
MIN_SCORE = 0.50                              # grade D entries are not indexed
EDITS = {                                     # None removes the field; a string replaces it
    "HKB-040": {"Definition": "A mix of open and closed designs, for example closed at the front with an open rear, or the reverse."},
    "HKB-063": {"Consumer Meaning": None},
}
DROP_SENTENCES = ["This is derived from", "looks off, so recompute", "appears garbled", "Verify against a primary source",
                  "Not defined by a primary source", "were not retrieved", "Treat as partial", "Treat as D",
                  "One source wrongly", "SIG sources contradict"]
RUBRIC = [("A", .85, .95), ("B", .70, .84), ("C", .50, .69), ("D", 0, .49)]
grade_of = lambda s: next(g for g, lo, hi in RUBRIC if s >= lo)

t = SRC.read_text(encoding="utf-8").replace("\\[", "[").replace("\\]", "]").replace("\\_", "_")
urls = dict(re.findall(r"^- (S\d+)[ ,].*?(https?://\S+)", t, re.M))
sid = lambda s: int(s[1:])
records, warnings, category = [], [], None

for block in re.split(r"^(?=#{2,4} )", t, flags=re.M):
    head = block.split("\n", 1)[0]
    if head.startswith("### "):
        category = re.sub(r" \(Pass 2\)", "", head[4:]).strip()
    m = re.match(r"#### (HKB-\d{3}) (.+)", head)
    if not m:
        continue
    rid, term = m[1], m[2].strip()
    c = re.search(r"\*\*Confidence:\*\* ([A-D][+-]?) \(([\d.]+)\)", block)
    sl = re.search(r"\*\*Sources:\*\* ([^|\n]*)", block)
    if not c or not sl:
        warnings.append(f"{rid}: cannot read Sources or Confidence"); continue
    label, score = c[1], float(c[2])
    listed = set(re.findall(r"S\d+", sl[1]))
    body = block[:sl.start()]
    cited = set(re.findall(r"\[(S\d+)\]", body))
    allsrc = sorted(listed | cited, key=sid)
    # checks
    if cited - listed: warnings.append(f"{rid}: cited in text but missing from Sources line: {sorted(cited - listed, key=sid)}")
    if listed - cited: warnings.append(f"{rid}: in Sources line but never cited: {sorted(listed - cited, key=sid)}")
    if [s for s in allsrc if s not in urls]: warnings.append(f"{rid}: not in source register: {[s for s in allsrc if s not in urls]}")
    if label != grade_of(score): warnings.append(f"{rid}: grade {label} does not fit score {score} (rubric says {grade_of(score)})")
    if label.startswith("A") and len(allsrc) < 2: warnings.append(f"{rid}: grade A with one source")
    if rid in EXCLUDE or score < MIN_SCORE:
        continue
    fields = dict(re.findall(r"^- \*\*(.+?):\*\* (.*)$", body, re.M))
    lines = [term]
    for name, value in fields.items():
        value = EDITS.get(rid, {}).get(name, value)
        if value is None: continue
        value = re.sub(r"\s*\[S\d+\]", "", value)
        value = " ".join(s for s in re.split(r"(?<=[.?!])\s+", value) if not any(d in s for d in DROP_SENTENCES))
        value = value.replace(" n/g for specifics.", "").replace(" n/g beyond role names.", "").strip()
        if value and not value.startswith("n/g"):
            lines.append(f"{name}: {value}")
    text = "\n".join(lines)
    if re.search(r"\bS\d{2,3}\b|n/g", text): warnings.append(f"{rid}: leftover source ID or 'n/g' in index text")
    records.append({"record_id": rid, "source_id": "KB", "term": term, "category": category, "text": text,
                    "grade": grade_of(score), "confidence_score": score, "source_urls": [urls[s] for s in allsrc if s in urls]})

OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
print(len(records), "records written to", OUT)
print("duplicate IDs:", len(records) - len({r["record_id"] for r in records}))
print(f"\n{len(warnings)} warnings:"); [print(" -", w) for w in warnings]
