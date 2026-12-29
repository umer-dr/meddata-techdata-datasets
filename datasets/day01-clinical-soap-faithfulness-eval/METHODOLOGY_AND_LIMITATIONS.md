# Methodology and Limitations — Synthetic Clinical SOAP Faithfulness Evaluation Pack v1.0.1

## Clinical disclaimer

This dataset is **100% synthetic** and is provided for **educational, research, and software-evaluation purposes only**. It contains no real patient data and no protected health information (PHI). It is **not medical advice** and must not be used for diagnosis, treatment, triage, or any clinical decision-making. Clinical content is simplified for evaluation use and has not been validated as a clinical reference.

## Data provenance

- No real patient records, transcripts, clinical notes, or de-identified clinical corpora were used, read, or transformed.
- All dialogue, notes, demographics, and vitals were composed by a deterministic Python generator from clinical templates written for this product. The generator script is included only in the full pack.
- Demographics are limited to synthetic age, sex, visit type, and informant. No names, dates, locations, contact details, or record numbers are generated.

## Generation method

1. **Template library.** 60 authored outpatient scenarios (6 per specialty across 10 specialties: Internal Medicine, Cardiology, Pulmonology, Endocrinology, Gastroenterology, Neurology, Dermatology, Orthopedics, Pediatrics, Psychiatry/Behavioral Health). Each scenario defines a chief complaint, history, associated symptoms, pertinent negatives, past history, examination findings, assessment, plan, plausible medications, red flags, a vitals profile, and scenario-appropriate duration ranges (e.g. days for acute infections, months to years for chronic conditions).
2. **Seeded variation.** A fixed seed (20261226) drives bounded randomization of age, sex, symptom duration, body side (for lateralized conditions), current medication, allergy, visit type, clinic setting, greeting and closing phrasing, and vital signs.
3. **Demographics and vitals.** Pediatric encounters use ages 1–16 with age-banded heart rate, respiratory rate, blood pressure, height, and weight ranges; other specialties use adults aged 18+. Adult height is sampled by sex. BMI is computed from height and weight. Vitals profiles shift values for presentations such as hypertension, fever, tachycardia, bradycardia, or mild hypoxia.
4. **Transcript.** Each encounter is rendered as an 18-turn clinician–patient (or clinician–parent) dialogue covering the opening complaint, history, associated symptoms, pertinent negatives, history and medications, allergies, vitals, examination, assessment, plan, and closing.
5. **Gold SOAP note.** Built from the same underlying facts as the transcript, so the gold note is faithful to the dialogue by construction.
6. **Flawed variants.** Two variants per encounter are produced by applying exactly one edit to a copy of the gold note:
   - *Hallucination:* inserting an unsupported statement (e.g. unreported weight loss, fabricated murmur, fabricated prescription or referral).
   - *Omission:* deleting stated content (e.g. pertinent negatives, allergy statement, plan or follow-up item).
   - *Distortion:* altering stated content (e.g. heart rate +40 bpm, temperature +1.8 °C, duration changed, medication dose changed by a factor of ten, left/right side swapped).
   A hallucination candidate is not used when the inserted finding, or a synonymous finding (for example edema vs reported leg swelling), is already present in the transcript or gold note; it is replaced by the first valid hallucination candidate. Error types are assigned so the three types are nearly balanced (267 / 267 / 266). The two variants of an encounter always have different error types.
7. **Severity labels.** Assigned by rule from the clinical content of each edit (minor / major / critical), as defined in `DATA_DICTIONARY.md`.
8. **Deduplication and consistency.** Candidate encounters whose transcript duplicates an earlier one in the same specialty are discarded. Encounters where a documented allergy conflicts with a drug in the plan (e.g. penicillin allergy with amoxicillin) are discarded.
9. **Export.** JSONL (canonical nested format), CSV (flattened), and Parquet (nested). The 10% free sample takes 4 evenly spaced encounters from each specialty (40 total).

## Automated validation

`scripts/validate_dataset.py` checks and reports:
- Exact row counts: 400 full encounters, 40 sample encounters, 800 variants.
- Schema completeness for every field, including nested objects and both variants.
- Allowed values for `error_type`, `severity`, and `soap_section`.
- Uniqueness of encounter IDs, variant IDs, transcripts, gold notes, and full records.
- 10 specialties × 40 encounters; sample stratified at 4 per specialty and identical to the matching full-pack records.
- Physiological plausibility of age, vitals, blood-pressure relationship, and BMI consistency.
- Annotation integrity: exactly one SOAP section differs per variant; hallucination spans appear only in the flawed note and not in the transcript; omission spans appear in the gold note and not in the flawed note; distortion ground truth appears in the gold note.
- No allergy–plan conflicts in gold notes.
- JSONL, CSV, and Parquet parse correctly with matching row counts and encounter order.
- No identifier-like strings (email addresses, phone numbers, SSN-like patterns, URLs).

- QC checks added in v1.0.1: no hallucination inserts a finding already present (or synonymous) in the transcript or gold note; hallucination rationales do not claim a concept was never mentioned when it was asked about and denied; no follow-up grammar errors ("in as needed", "as needed if needed"); pediatric wording is age-appropriate; severity labels are consistent for temperature distortions and omitted red-flag denials; the free sample passes the same checks.

Result for v1.0.1: 39 of 39 checks passed (see `validation_report.json` in the download bundles).

## Known limitations

- **Template regularity.** Dialogues follow a consistent structure and phrasing. Real clinical conversations are more varied, include interruptions, small talk, and incomplete sentences.
- **Single planted error per variant.** Each flawed variant contains exactly one labeled error. Real scribe errors may be multiple, overlapping, or subtle paraphrases.
- **Lexical detectability.** Because edits are clean insertions, deletions, or replacements, simple text-diff baselines can score very highly on the labeled variants. Treat baseline scores as a sanity check, not as evidence of clinical reasoning ability.
- **Scope.** Outpatient encounters only; no inpatient, emergency, procedural, or inpatient-handoff documentation. English language only.
- **Simplified medicine.** Assessments and plans are educational simplifications of common outpatient presentations, not guideline-complete care pathways. Drug choices and doses are illustrative.
- **Laterality swaps.** A left/right distortion swaps the side within one SOAP section only, so the flawed note can mention both "left" and "right" and be internally inconsistent. That inconsistency is part of the planted error.
- **Severity labels are rule-based.** Severity reflects authored rules about the edit type and context, not independent multi-rater clinical adjudication.
- **Section distribution.** Errors are concentrated in Subjective, Objective, and Plan; Assessment contains fewer planted errors.
- **Red flags.** Only a minority of encounters (33 of 400) carry explicit red-flag annotations.
- **Not a privacy guarantee for downstream use.** The dataset itself is synthetic, but users remain responsible for how they combine it with other data.

## Suggested uses

- Evaluating faithfulness of ambient-scribe and summarization systems.
- Developing and testing error detectors for hallucinations, omissions, and distortions.
- Regression testing and teaching clinical documentation QA.

## Out-of-scope uses

- Clinical decision support, diagnosis, treatment, or patient care.
- Claiming clinical validity or regulatory performance of a medical device.
- Representing the dataset as real clinical data.
