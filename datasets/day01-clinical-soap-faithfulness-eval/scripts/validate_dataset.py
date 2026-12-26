#!/usr/bin/env python3
"""Validation checks for the Synthetic Clinical SOAP Faithfulness Evaluation Pack.

Checks schema completeness, row counts, uniqueness, format round-trips
(JSONL / CSV / Parquet), physiological plausibility, variant annotation
integrity, stratified sampling, and absence of identifier-like strings.
Exit code 0 = all checks passed.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
BASE = "clinical_soap_faithfulness_eval"
SPECIALTIES = ["Internal Medicine", "Cardiology", "Pulmonology", "Endocrinology", "Gastroenterology",
               "Neurology", "Dermatology", "Orthopedics", "Pediatrics", "Psychiatry/Behavioral Health"]
TOP_FIELDS = ["encounter_id", "specialty", "setting", "patient_demographics", "vitals", "transcript",
              "gold_soap_note", "key_clinical_facts", "red_flags", "flawed_note_variants"]
SECTIONS = ["subjective", "objective", "assessment", "plan"]
VARIANT_FIELDS = ["variant_id", "soap_note", "error_type", "severity", "soap_section", "error_span",
                  "ground_truth", "clinical_rationale"]
ERROR_TYPES = {"hallucination", "omission", "distortion"}
SEVERITIES = {"minor", "major", "critical"}
VITAL_KEYS = ["temperature_c", "heart_rate_bpm", "respiratory_rate_bpm", "systolic_bp_mmhg",
              "diastolic_bp_mmhg", "spo2_percent", "height_cm", "weight_kg", "bmi"]

SAMPLE_ONLY = False
errors: list[str] = []
checks: list[str] = []

def check(cond, msg):
    (checks if cond else errors).append(("PASS " if cond else "FAIL ") + msg)

def load_jsonl(p):
    rows = []
    with open(p, encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            rows.append(json.loads(line))
    return rows

def vitals_ok(r):
    v = r["vitals"]
    age = r["patient_demographics"]["age_years"]
    peds = r["specialty"] == "Pediatrics"
    if peds and not (1 <= age <= 16):
        return False, "pediatric age"
    if not peds and not (18 <= age <= 90):
        return False, "adult age"
    if not (35.5 <= v["temperature_c"] <= 40.0):
        return False, "temp"
    hr_lo, hr_hi = (50, 170) if peds else (45, 130)
    if not (hr_lo <= v["heart_rate_bpm"] <= hr_hi):
        return False, "hr"
    rr_lo, rr_hi = (12, 40) if peds else (10, 30)
    if not (rr_lo <= v["respiratory_rate_bpm"] <= rr_hi):
        return False, "rr"
    if not (80 <= v["systolic_bp_mmhg"] <= 190 and 40 <= v["diastolic_bp_mmhg"] <= 110):
        return False, "bp"
    if v["systolic_bp_mmhg"] - v["diastolic_bp_mmhg"] < 20:
        return False, "pulse pressure"
    if not (88 <= v["spo2_percent"] <= 100):
        return False, "spo2"
    bmi = v["weight_kg"] / (v["height_cm"] / 100) ** 2
    if abs(bmi - v["bmi"]) > 0.15:
        return False, "bmi"
    if peds:
        if not (8 <= v["weight_kg"] <= 90 and 70 <= v["height_cm"] <= 190):
            return False, "peds size"
    else:
        if not (13 <= v["bmi"] <= 45):
            return False, "adult bmi"
    return True, ""

def main():
    full_dir, sample_dir = ROOT / "full", ROOT / "sample"
    sample = load_jsonl(sample_dir / f"{BASE}_sample.jsonl")
    if not (full_dir / f"{BASE}_full.jsonl").exists():
        # Free-sample bundle: validate the sample as the dataset under test.
        print("NOTE full/ not present (free-sample bundle); validating sample/ only.")
        full = sample
        globals()["SAMPLE_ONLY"] = True
    else:
        full = sample if False else load_jsonl(full_dir / f"{BASE}_full.jsonl")

    if not SAMPLE_ONLY:
        check(len(full) == 400, f"full JSONL has 400 encounters (found {len(full)})")
    check(len(sample) == 40, f"sample JSONL has 40 encounters (found {len(sample)})")

    # schema
    schema_bad = 0
    for r in full:
        if any(k not in r for k in TOP_FIELDS):
            schema_bad += 1; continue
        if set(r["patient_demographics"]) < {"age_years", "sex", "visit_type"}:
            schema_bad += 1
        if any(k not in r["vitals"] for k in VITAL_KEYS):
            schema_bad += 1
        if set(r["gold_soap_note"]) != set(SECTIONS) or any(not r["gold_soap_note"][s].strip() for s in SECTIONS):
            schema_bad += 1
        if len(r["transcript"]) < 6 or any(set(t) != {"turn", "speaker", "text"} for t in r["transcript"]):
            schema_bad += 1
        if not isinstance(r["key_clinical_facts"], list) or not r["key_clinical_facts"]:
            schema_bad += 1
        if not isinstance(r["red_flags"], list):
            schema_bad += 1
        if len(r["flawed_note_variants"]) != 2:
            schema_bad += 1; continue
        for v in r["flawed_note_variants"]:
            if any(k not in v for k in VARIANT_FIELDS):
                schema_bad += 1
            elif set(v["soap_note"]) != set(SECTIONS):
                schema_bad += 1
    check(schema_bad == 0, f"schema completeness for all records ({schema_bad} problems)")

    variants = [v for r in full for v in r["flawed_note_variants"]]
    if not SAMPLE_ONLY:
        check(len(variants) == 800, f"800 flawed note variants (found {len(variants)})")
    else:
        check(len(variants) == 80, f"80 flawed note variants in sample (found {len(variants)})")
    check(all(v["error_type"] in ERROR_TYPES for v in variants), "error_type values within allowed set")
    check(all(v["severity"] in SEVERITIES for v in variants), "severity values within allowed set")
    check(all(v["soap_section"] in SECTIONS for v in variants), "soap_section values within allowed set")

    ids = [r["encounter_id"] for r in full]
    check(len(set(ids)) == len(ids), "encounter_id unique")
    vids = [v["variant_id"] for v in variants]
    check(len(set(vids)) == len(vids), "variant_id unique")
    tr = [json.dumps(r["transcript"], sort_keys=True) for r in full]
    check(len(set(tr)) == len(tr), f"0 duplicate transcripts ({len(tr) - len(set(tr))} duplicates)")
    gold = [json.dumps(r["gold_soap_note"], sort_keys=True) for r in full]
    check(len(set(gold)) == len(gold), f"0 duplicate gold SOAP notes ({len(gold) - len(set(gold))} duplicates)")
    whole = [json.dumps(r, sort_keys=True) for r in full]
    check(len(set(whole)) == len(whole), "0 duplicate records")

    spec = Counter(r["specialty"] for r in full)
    if not SAMPLE_ONLY:
      check(sorted(spec) == sorted(SPECIALTIES) and all(n == 40 for n in spec.values()),
            f"10 specialties x 40 encounters ({dict(spec)})")
    sspec = Counter(r["specialty"] for r in sample)
    check(sorted(sspec) == sorted(SPECIALTIES) and all(n == 4 for n in sspec.values()),
          f"sample stratified: 4 encounters per specialty ({dict(sspec)})")
    full_ids = set(ids)
    if not SAMPLE_ONLY:
        check(all(r["encounter_id"] in full_ids for r in sample), "sample encounters are a subset of the full pack")
        fmap = {r["encounter_id"]: r for r in full}
        check(all(fmap[r["encounter_id"]] == r for r in sample), "sample records identical to their full-pack counterparts")

    # vitals
    bad_v = [(r["encounter_id"], vitals_ok(r)[1]) for r in full if not vitals_ok(r)[0]]
    check(not bad_v, f"vitals and demographics physiologically plausible ({len(bad_v)} issues) {bad_v[:5]}")

    # variant integrity
    vb = Counter()
    for r in full:
        g = r["gold_soap_note"]
        types = []
        for v in r["flawed_note_variants"]:
            n = v["soap_note"]; s = v["soap_section"]
            types.append(v["error_type"])
            if [k for k in SECTIONS if g[k] != n[k]] != [s]:
                vb["changed section mismatch"] += 1
            if v["error_type"] == "hallucination":
                if v["error_span"] not in n[s] or v["error_span"] in json.dumps(r["transcript"]):
                    vb["hallucination span"] += 1
            elif v["error_type"] == "omission":
                if v["error_span"] not in g[s] or v["error_span"] in n[s]:
                    vb["omission span"] += 1
            else:
                if v["ground_truth"] not in g[s] or v["error_span"] == v["ground_truth"]:
                    vb["distortion truth"] += 1
        if types[0] == types[1]:
            vb["same error type twice"] += 1
    check(not vb, f"variant annotations consistent with gold/flawed notes ({dict(vb)})")

    # allergy vs plan conflicts
    conf = 0
    for r in full:
        subj = r["gold_soap_note"]["subjective"].lower(); plan = r["gold_soap_note"]["plan"].lower()
        if "ibuprofen" in subj.split("allergies:")[-1] and any(x in plan for x in ("ibuprofen", "naproxen", "nsaid")):
            conf += 1
        if "penicillin" in subj.split("allergies:")[-1] and any(x in plan for x in ("amoxicillin", "cephalexin")):
            conf += 1
    check(conf == 0, f"no allergy-plan conflicts in gold notes ({conf})")

    # formats
    for d, tag, n in ([(sample_dir, "sample", 40)] if SAMPLE_ONLY else [(full_dir, "full", 400), (sample_dir, "sample", 40)]):
        with open(d / f"{BASE}_{tag}.csv", encoding="utf-8", newline="") as fh:
            crows = list(csv.DictReader(fh))
        check(len(crows) == n, f"{tag} CSV has {n} rows (found {len(crows)})")
        ok = all(json.loads(c["flawed_note_variants_json"]) and json.loads(c["transcript_json"]) for c in crows)
        check(ok, f"{tag} CSV nested JSON columns parse")
        t = pq.read_table(d / f"{BASE}_{tag}.parquet")
        check(t.num_rows == n, f"{tag} Parquet has {n} rows (found {t.num_rows})")
        prows = t.to_pylist()
        src = full if tag == "full" else sample
        check([p["encounter_id"] for p in prows] == [s["encounter_id"] for s in src], f"{tag} Parquet encounter order matches JSONL")
        check(all(len(p["flawed_note_variants"]) == 2 for p in prows), f"{tag} Parquet keeps nested variants")
        check([c["encounter_id"] for c in crows] == [s["encounter_id"] for s in src], f"{tag} CSV encounter order matches JSONL")

    # identifier-like strings (emails, phone numbers, URLs, SSN-like)
    blob = json.dumps(full)
    pats = {"email": r"[\w.+-]+@[\w-]+\.[\w.]+", "phone": r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b",
            "ssn": r"\b\d{3}-\d{2}-\d{4}\b", "url": r"https?://"}
    hits = {k: len(re.findall(p, blob)) for k, p in pats.items()}
    check(not any(hits.values()), f"no identifier-like strings (email/phone/SSN/URL) ({hits})")

    et = Counter(v["error_type"] for v in variants)
    sv = Counter(v["severity"] for v in variants)
    sec = Counter(v["soap_section"] for v in variants)
    cross = Counter(f"{v['error_type']}/{v['severity']}" for v in variants)
    stats = {
        "full_encounters": len(full), "sample_encounters": len(sample), "flawed_variants": len(variants),
        "specialties": dict(spec), "sample_specialties": dict(sspec),
        "error_type": dict(et), "severity": dict(sv), "soap_section": dict(sec), "error_type_by_severity": dict(sorted(cross.items())),
        "encounters_with_red_flags": sum(1 for r in full if r["red_flags"]),
        "mean_transcript_turns": round(sum(len(r["transcript"]) for r in full) / len(full), 2),
        "checks_passed": len(checks), "checks_failed": len(errors),
    }
    for line in checks + errors:
        print(line)
    print(json.dumps(stats, indent=2))
    (ROOT / "validation_report.json").write_text(json.dumps({"checks": checks + errors, "stats": stats}, indent=2) + "\n")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
