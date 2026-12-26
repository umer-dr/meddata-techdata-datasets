# Synthetic Clinical Workflow & Ambient-Scribe SOAP Faithfulness Evaluation Pack (v1.0.0)

**100% synthetic. Zero real patient data. Zero PHI.**

An evaluation dataset for testing whether AI ambient scribes and clinical summarization models write SOAP notes that stay faithful to the encounter. Each record pairs a synthetic outpatient clinician–patient dialogue with a gold-standard SOAP note and **two deliberately flawed note variants**, each labeled with the error type, severity, SOAP section, error span, ground truth, and a clinical rationale.

Created by **Muhammad Umer Ariyan — Astronaut Solutions** · [muhammadumer.com](https://muhammadumer.com)

- Full paid pack (400 encounters / 800 labeled error variants): **[GUMROAD_PRODUCT_URL]**
^- Free sample (40 encounters / 80 labeled error variants, stratified across all 10 specialties): included in this repository under [\`sample/\`](sample/)

---

## Why this dataset

Ambient AI scribes can add facts that were never said (hallucinations), drop clinically important details (omissions), or change facts such as doses, vitals, durations, or body side (distortions). This pack gives you labeled, span-level examples of all three failure modes so you can:

- Benchmark scribe / summarization faithfulness against a gold note.
- Test hallucination, omission, and distortion detectors, including severity ranking.
- Build regression tests for clinical documentation pipelines.
- Teach or demonstrate clinical note QA without any privacy risk.

> GitHub note: this repository hosts the free sample as JSONL and CSV. The Parquet sample is included in the free-sample ZIP (`clinical-soap-faithfulness-v1.0-free-sample.zip`).

## Dataset statistics (v1.0.0)

| Statistic | Full pack | Free sample |
| :--- | ---: | ---: |
| Synthetic encounters | 400 | 40 |
| Flawed note variants | 800 | 80 |
| Specialties | 10 | 10 |
| Encounters per specialty | 40 | 4 |
| Mean transcript turns | 18 | 18 |
| Age range | 1–86 years | — |

**Specialties (40 encounters each):** Internal Medicine, Cardiology, Pulmonology, Endocrinology, Gastroenterology, Neurology, Dermatology, Orthopedics, Pediatrics, Psychiatry/Behavioral Health.

**Error types (800 variants):** hallucination 267 · omission 267 · distortion 266

**Severity:** major 440 · minor 251 · critical 109

| Error type | minor | major | critical |
| :--- | ---: | ---: | ---: |
| Hallucination | 85 | 152 | 30 |
| Omission | 77 | 130 | 60 |
| Distortion | 89 | 158 | 19 |

**SOAP section containing the error:** subjective 385 · objective 212 · plan 177 · assessment 26

**Formats:** JSONL (nested, canonical), CSV (flattened, nested fields as JSON strings), Parquet (nested, Zstandard).

## Record schema (preview)

| Field | Type | Description |
| :--- | :--- | :--- |
| \`encounter_id\` | string | \`CSF-0001\` … \`CSF-0400\` |
| \`specialty\` | string | One of the 10 specialties |
| \`setting\` | string | Outpatient clinic setting |
| \`patient_demographics\` | object | \`age_years\`, \`sex\`, \`visit_type\`, \`informant\` |
| \`vitals\` | object | Temperature, heart rate, respiratory rate, blood pressure, SpO2, height, weight, BMI |
| \`transcript\` | list of objects | Multi-turn dialogue: \`turn\`, \`speaker\` (Clinician / Patient / Parent), \`text\` |
| \`gold_soap_note\` | object | \`subjective\`, \`objective\`, \`assessment\`, \`plan\` |
| \`key_clinical_facts\` | list of strings | Facts a faithful note should preserve |
| \`red_flags\` | list of strings | Safety-relevant findings (may be empty) |
| \`flawed_note_variants\` | list of 2 objects | \`variant_id\`, \`soap_note\`, \`error_type\`, \`severity\`, \`soap_section\`, \`error_span\`, \`ground_truth\`, \`clinical_rationale\` |

Full field definitions: [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

## Example record (abridged)

\`\`\`json
{
  "encounter_id": "CSF-0001",
  "specialty": "Internal Medicine",
  "setting": "primary care clinic",
  "patient_demographics": {"age_years": 80, "sex": "female", "visit_type": "new patient visit", "informant": "patient"},
  "vitals": {"temperature_c": 37.1, "heart_rate_bpm": 85, "respiratory_rate_bpm": 12, "systolic_bp_mmhg": 112,
             "diastolic_bp_mmhg": 67, "spo2_percent": 99, "height_cm": 172.0, "weight_kg": 87.8, "bmi": 29.7},
  "transcript": [
    {"turn": 1, "speaker": "Clinician", "text": "Hello, please have a seat. What brings you in today?"},
    {"turn": 2, "speaker": "Patient", "text": "I'm here for a sore throat and runny nose."},
    {"turn": 4, "speaker": "Patient", "text": "I've had a sore throat, nasal congestion and a dry cough for 2 days. Symptoms started gradually and there is no shortness of breath."}
  ],
  "gold_soap_note": {
    "subjective": "80-year-old female presenting with a sore throat and runny nose. The patient reports a sore throat, nasal congestion and a dry cough for 2 days. ... Allergies: sulfa drugs (hives).",
    "objective": "Vitals: T 37.1 C, HR 85 bpm, RR 12/min, BP 112/67 mmHg, SpO2 99%, height 172.0 cm, weight 87.8 kg, BMI 29.7. Exam: Oropharynx mildly erythematous without exudate. ...",
    "assessment": "Acute viral upper respiratory infection.",
    "plan": "Supportive care with rest, fluids and saline nasal spray. Acetaminophen as needed for throat discomfort. Return if fever persists beyond 3 days or breathing becomes difficult."
  },
  "key_clinical_facts": ["sore throat, congestion and dry cough for 2 days", "no shortness of breath", "lungs clear bilaterally", "viral upper respiratory infection", "allergies: sulfa drugs (hives)", "current medications: no regular medications"],
  "red_flags": [],
  "flawed_note_variants": [
    {"variant_id": "CSF-0001-V1", "error_type": "hallucination", "severity": "major", "soap_section": "subjective",
     "error_span": "The patient also reports unintentional weight loss of 6 kg over the past month.",
     "ground_truth": "Not stated anywhere in the encounter transcript.",
     "clinical_rationale": "Weight loss was never mentioned; adding it introduces an alarm symptom that can trigger unnecessary cancer workups."},
    {"variant_id": "CSF-0001-V2", "error_type": "omission", "severity": "critical", "soap_section": "subjective",
     "error_span": "Allergies: sulfa drugs (hives).",
     "ground_truth": "Allergies: sulfa drugs (hives).",
     "clinical_rationale": "The documented allergy (sulfa drugs (hives)) is omitted, which is a medication-safety risk if a related drug is later prescribed."}
  ]
}
\`\`\`

("..." marks text shortened for this preview only; the data files contain the complete text.)

## Quickstart

\`\`\`bash
pip install pyarrow   # only needed for Parquet
python examples/quickstart.py
python examples/eval_faithfulness.py
\`\`\`

\`\`\`python
import json
rows = [json.loads(l) for l in open("sample/clinical_soap_faithfulness_eval_sample.jsonl")]
print(len(rows), rows[0]["gold_soap_note"]["assessment"])
\`\`\`

- \`examples/quickstart.py\` loads JSONL, CSV, or Parquet and prints summary statistics and a sample record.
- \`examples/eval_faithfulness.py\` is a transparent rule-based baseline that compares candidate SOAP notes with gold notes and predicts the changed section and error type. On the labeled variants it detects 800/800 planted errors with the correct section and type. That score reflects single, cleanly planted edits; real scribe outputs contain paraphrases and multiple overlapping errors, so expect lower scores there. Use \`--candidates your_notes.jsonl\` to score your own model's notes.

## Free sample vs full paid pack

| | Free sample | Full pack |
| :--- | :--- | :--- |
| Encounters | 40 (10%) | 400 |
| Flawed variants | 80 | 800 |
| Specialties | all 10 (4 each) | all 10 (40 each) |
| Formats | JSONL, CSV, Parquet | JSONL, CSV, Parquet |
| Docs + example scripts | yes | yes |
| License | CC BY 4.0 | Indie/Researcher or Commercial/Team (see [LICENSE_COMMERCIAL.txt](LICENSE_COMMERCIAL.txt)) |
| Where | this repository | Gumroad: [GUMROAD_PRODUCT_URL] |

## Repository layout

\`\`\`
README.md                          Dataset card (this file)
DATA_DICTIONARY.md                 Field-by-field definitions
METHODOLOGY_AND_LIMITATIONS.md     Generation method, validation, limitations, disclaimer
LICENSE_SAMPLE_CC_BY_4.0.txt       License for the free sample and example scripts
LICENSE_COMMERCIAL.txt             Paid license terms (Indie/Researcher, Commercial/Team)
CHANGELOG.md                       Version history
examples/                          quickstart.py, eval_faithfulness.py
sample/                            40-encounter free sample (JSONL, CSV, Parquet)
scripts/                           Generator and validator (included in download bundles)
checksums.sha256                   SHA-256 checksums
\`\`\`

## Generation and limitations (summary)

Records are composed deterministically (seed 20261226) from authored clinical templates covering common outpatient presentations, with bounded randomization of age, sex, durations, medications, allergies, vitals, and phrasing. Errors are injected programmatically into gold notes and labeled at the span level. Automated checks cover schema, duplicates, formats, physiological plausibility, annotation consistency, and allergy–plan conflicts. The data is template-generated, so dialogue structure is more regular than real conversations, and each flawed variant contains exactly one planted error. See [METHODOLOGY_AND_LIMITATIONS.md](METHODOLOGY_AND_LIMITATIONS.md).

**Clinical disclaimer:** This dataset is 100% synthetic and intended for educational, research, and software-evaluation use only. It is not medical advice and must not be used for diagnosis, treatment, or clinical decision-making.

## Citation

\`\`\`bibtex
@dataset{ariyan2026_clinical_soap_faithfulness,
  author    = {Muhammad Umer Ariyan},
  title     = {Synthetic Clinical Workflow \& Ambient-Scribe SOAP Faithfulness Evaluation Pack (v1.0.0)},
  year      = {2026},
  publisher = {Astronaut Solutions},
  url       = {[GUMROAD_PRODUCT_URL]}
}
\`\`\`

## Contact

Muhammad Umer Ariyan — Astronaut Solutions
Portfolio: [muhammadumer.com](https://muhammadumer.com) · Agency: [astronautsolutions.com](https://astronautsolutions.com)
