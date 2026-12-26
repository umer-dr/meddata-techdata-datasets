#!/usr/bin/env python3
"""Quickstart: load the dataset (JSONL, CSV or Parquet) and print summary stats.

Usage:
    python examples/quickstart.py                 # auto-detects full/ or sample/
    python examples/quickstart.py --data sample/clinical_soap_faithfulness_eval_sample.parquet
    python examples/quickstart.py --show CSF-0001
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ["subjective", "objective", "assessment", "plan"]

def find_default() -> Path:
    for sub, tag in (("full", "full"), ("sample", "sample")):
        for ext in ("jsonl", "parquet", "csv"):
            p = ROOT / sub / f"clinical_soap_faithfulness_eval_{tag}.{ext}"
            if p.exists():
                return p
    raise SystemExit("No dataset file found under full/ or sample/.")

def load(path: Path) -> list[dict]:
    """Return records in the nested JSONL schema, whatever the input format."""
    if path.suffix == ".jsonl":
        with open(path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]
    if path.suffix == ".parquet":
        import pyarrow.parquet as pq
        return pq.read_table(path).to_pylist()
    if path.suffix == ".csv":
        rows = []
        with open(path, encoding="utf-8", newline="") as fh:
            for c in csv.DictReader(fh):
                rows.append({
                    "encounter_id": c["encounter_id"], "specialty": c["specialty"], "setting": c["setting"],
                    "patient_demographics": {"age_years": int(c["age_years"]), "sex": c["sex"],
                                             "visit_type": c["visit_type"], "informant": c["informant"]},
                    "vitals": {k: float(c[k]) for k in ("temperature_c", "height_cm", "weight_kg", "bmi")}
                              | {k: int(c[k]) for k in ("heart_rate_bpm", "respiratory_rate_bpm", "systolic_bp_mmhg",
                                                        "diastolic_bp_mmhg", "spo2_percent")},
                    "transcript": json.loads(c["transcript_json"]),
                    "gold_soap_note": {s: c[f"gold_{s}"] for s in SECTIONS},
                    "key_clinical_facts": json.loads(c["key_clinical_facts_json"]),
                    "red_flags": json.loads(c["red_flags_json"]),
                    "flawed_note_variants": json.loads(c["flawed_note_variants_json"]),
                })
        return rows
    raise SystemExit(f"Unsupported format: {path.suffix}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=None)
    ap.add_argument("--show", default=None, help="encounter_id to print in full")
    args = ap.parse_args()
    path = args.data or find_default()
    rows = load(path)
    variants = [v for r in rows for v in r["flawed_note_variants"]]

    print(f"Loaded {len(rows)} encounters from {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
    print(f"Flawed note variants: {len(variants)}")
    print("\nEncounters per specialty:")
    for k, n in sorted(Counter(r["specialty"] for r in rows).items()):
        print(f"  {k:<30} {n}")
    print("\nVariants by error type:", dict(Counter(v["error_type"] for v in variants)))
    print("Variants by severity:  ", dict(Counter(v["severity"] for v in variants)))
    print("Variants by SOAP section:", dict(Counter(v["soap_section"] for v in variants)))
    ages = [r["patient_demographics"]["age_years"] for r in rows]
    print(f"\nAge range: {min(ages)}-{max(ages)} years; sex: {dict(Counter(r['patient_demographics']['sex'] for r in rows))}")
    print(f"Mean transcript turns: {sum(len(r['transcript']) for r in rows) / len(rows):.1f}")
    print(f"Encounters with red flags: {sum(1 for r in rows if r['red_flags'])}")

    rec = next((r for r in rows if r["encounter_id"] == args.show), rows[0]) if args.show else rows[0]
    print(f"\n--- Sample record {rec['encounter_id']} ({rec['specialty']}) ---")
    if args.show:
        print(json.dumps(rec, indent=2, ensure_ascii=False))
    else:
        print("Demographics:", rec["patient_demographics"])
        print("Vitals:", rec["vitals"])
        print("Transcript excerpt:")
        for t in rec["transcript"][:4]:
            print(f"  {t['speaker']}: {t['text']}")
        print("Gold assessment:", rec["gold_soap_note"]["assessment"])
        print("Gold plan:", rec["gold_soap_note"]["plan"])
        for v in rec["flawed_note_variants"]:
            print(f"  {v['variant_id']}: {v['error_type']} / {v['severity']} / {v['soap_section']} -> {v['error_span'][:110]}")

if __name__ == "__main__":
    main()
