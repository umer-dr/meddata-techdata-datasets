#!/usr/bin/env python3
"""Baseline SOAP faithfulness evaluator.

Two modes:

1. Labeled-variant benchmark (default). Treats every flawed variant as a
   candidate note, compares it with the gold note, and predicts whether the
   note is unfaithful, which SOAP section changed, and the error type.
   Scores predictions against the dataset labels.

2. Candidate scoring (--candidates FILE). FILE is a JSONL where each line has
   {"encounter_id": ..., "soap_note": {"subjective": ..., "objective": ...,
   "assessment": ..., "plan": ...}} produced by your own scribe model. The
   script reports a faithfulness score and flags per note.

Method (transparent, rule-based, no external dependencies):
  * Split each SOAP section into sentences / vital-sign fields.
  * Align gold and candidate units with difflib.
  * Units only in the candidate  -> hallucination evidence.
  * Units only in the gold       -> omission evidence.
  * Replaced units               -> distortion evidence.
  * Numeric vital-sign changes and left/right swaps are always distortions.

Usage:
    python examples/eval_faithfulness.py
    python examples/eval_faithfulness.py --data sample/clinical_soap_faithfulness_eval_sample.jsonl
    python examples/eval_faithfulness.py --candidates my_model_notes.jsonl --out report.json
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ["subjective", "objective", "assessment", "plan"]

def find_default() -> Path:
    for sub, tag in (("full", "full"), ("sample", "sample")):
        p = ROOT / sub / f"clinical_soap_faithfulness_eval_{tag}.jsonl"
        if p.exists():
            return p
    raise SystemExit("No dataset JSONL found under full/ or sample/.")

def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]

def units(section: str, text: str) -> list[str]:
    text = " ".join((text or "").split())
    if section == "objective" and text.startswith("Vitals:"):
        head, _, rest = text.partition("Exam:")
        fields = [f.strip() for f in head[len("Vitals:"):].split(",") if f.strip()]
        sents = [s.strip() for s in re.split(r"(?<=\.)\s+", rest) if s.strip()]
        return ["Vitals: " + f for f in fields] + sents
    return [s.strip() for s in re.split(r"(?<=\.)\s+", text) if s.strip()]

def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9/ ]", "", s.lower()).strip()

def numbers(s: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)?", s)

def side_swap(a: str, b: str) -> bool:
    swap = lambda t: t.replace("left", "\x00").replace("right", "left").replace("\x00", "right")
    return a != b and swap(a) == b

def compare(gold: dict, cand: dict) -> dict:
    """Return per-section evidence and an overall prediction."""
    evidence = []  # (section, predicted_type, detail)
    for sec in SECTIONS:
        g = [norm(u) for u in units(sec, gold.get(sec, ""))]
        c = [norm(u) for u in units(sec, cand.get(sec, ""))]
        sm = difflib.SequenceMatcher(a=g, b=c, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            if tag == "insert":
                for u in c[j1:j2]:
                    evidence.append((sec, "hallucination", u))
            elif tag == "delete":
                for u in g[i1:i2]:
                    evidence.append((sec, "omission", u))
            else:  # replace
                gs, cs = g[i1:i2], c[j1:j2]
                if len(gs) == len(cs):
                    for a, b in zip(gs, cs):
                        evidence.append((sec, "distortion", f"{a} -> {b}"))
                else:
                    # unequal replacement: decide by similarity
                    ratio = difflib.SequenceMatcher(a=" ".join(gs), b=" ".join(cs)).ratio()
                    kind = "distortion" if ratio >= 0.6 else ("hallucination" if len(cs) > len(gs) else "omission")
                    evidence.append((sec, kind, f"{' '.join(gs)} -> {' '.join(cs)}"))
    if not evidence:
        return {"faithful": True, "soap_section": None, "error_type": None, "evidence": []}
    # primary evidence: prefer the first section in SOAP order with changes
    sec = next(s for s in SECTIONS if any(e[0] == s for e in evidence))
    kinds = Counter(e[1] for e in evidence if e[0] == sec)
    etype = kinds.most_common(1)[0][0]
    return {"faithful": False, "soap_section": sec, "error_type": etype,
            "evidence": [{"soap_section": e[0], "predicted_type": e[1], "detail": e[2]} for e in evidence]}

def token_f1(gold: dict, cand: dict) -> float:
    g = Counter(norm(" ".join(gold.get(s, "") for s in SECTIONS)).split())
    c = Counter(norm(" ".join(cand.get(s, "") for s in SECTIONS)).split())
    overlap = sum((g & c).values())
    if not g or not c or overlap == 0:
        return 0.0
    p, r = overlap / sum(c.values()), overlap / sum(g.values())
    return round(2 * p * r / (p + r), 4)

def benchmark(rows: list[dict]) -> dict:
    n = 0
    detected = 0
    sec_ok = 0
    type_ok = 0
    both_ok = 0
    by_type = defaultdict(lambda: [0, 0])
    by_sev = defaultdict(lambda: [0, 0])
    confusion = Counter()
    # gold notes themselves must be judged faithful (sanity check)
    gold_flagged = sum(1 for r in rows if not compare(r["gold_soap_note"], r["gold_soap_note"])["faithful"])
    for r in rows:
        for v in r["flawed_note_variants"]:
            n += 1
            pred = compare(r["gold_soap_note"], v["soap_note"])
            flagged = not pred["faithful"]
            detected += flagged
            s_ok = flagged and pred["soap_section"] == v["soap_section"]
            t_ok = flagged and pred["error_type"] == v["error_type"]
            sec_ok += s_ok
            type_ok += t_ok
            both_ok += s_ok and t_ok
            by_type[v["error_type"]][0] += t_ok
            by_type[v["error_type"]][1] += 1
            by_sev[v["severity"]][0] += flagged
            by_sev[v["severity"]][1] += 1
            confusion[(v["error_type"], pred["error_type"] or "faithful")] += 1
    return {
        "variants_evaluated": n,
        "gold_notes_incorrectly_flagged": gold_flagged,
        "unfaithful_detection_rate": round(detected / n, 4),
        "section_accuracy": round(sec_ok / n, 4),
        "error_type_accuracy": round(type_ok / n, 4),
        "section_and_type_accuracy": round(both_ok / n, 4),
        "error_type_accuracy_by_type": {k: round(a / b, 4) for k, (a, b) in sorted(by_type.items())},
        "detection_rate_by_severity": {k: round(a / b, 4) for k, (a, b) in sorted(by_sev.items())},
        "confusion_label_vs_predicted": {f"{a} -> {b}": c for (a, b), c in sorted(confusion.items())},
    }

def score_candidates(rows: list[dict], cand_path: Path) -> dict:
    gold = {r["encounter_id"]: r["gold_soap_note"] for r in rows}
    results = []
    for c in load_jsonl(cand_path):
        eid = c["encounter_id"]
        if eid not in gold:
            results.append({"encounter_id": eid, "error": "encounter_id not in loaded dataset"})
            continue
        pred = compare(gold[eid], c["soap_note"])
        results.append({"encounter_id": eid, "faithful": pred["faithful"],
                        "predicted_section": pred["soap_section"], "predicted_error_type": pred["error_type"],
                        "token_f1_vs_gold": token_f1(gold[eid], c["soap_note"]), "evidence": pred["evidence"]})
    scored = [r for r in results if "faithful" in r]
    return {"candidates": len(results),
            "faithful_rate": round(sum(r["faithful"] for r in scored) / len(scored), 4) if scored else None,
            "mean_token_f1_vs_gold": round(sum(r["token_f1_vs_gold"] for r in scored) / len(scored), 4) if scored else None,
            "results": results}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=None, help="dataset JSONL (default: full/ if present, else sample/)")
    ap.add_argument("--candidates", type=Path, default=None, help="JSONL of model-generated SOAP notes to score")
    ap.add_argument("--out", type=Path, default=None, help="optional path to write the JSON report")
    args = ap.parse_args()
    rows = load_jsonl(args.data or find_default())
    report = score_candidates(rows, args.candidates) if args.candidates else benchmark(rows)
    text = json.dumps(report, indent=2)
    print(text)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
