# Data Dictionary — Synthetic Clinical SOAP Faithfulness Evaluation Pack v1.0.0

Applies to the JSONL and Parquet files, which share the nested schema below. The CSV file is a flattened version; its column mapping is listed at the end.

## Encounter record

| Field | Type | Constraints | Example |
| :--- | :--- | :--- | :--- |
| \`encounter_id\` | string | Unique; pattern \`CSF-\d{4}\`; \`CSF-0001\`–\`CSF-0400\` | \`CSF-0001\` |
| \`specialty\` | string (enum) | One of: Internal Medicine, Cardiology, Pulmonology, Endocrinology, Gastroenterology, Neurology, Dermatology, Orthopedics, Pediatrics, Psychiatry/Behavioral Health | \`Cardiology\` |
| \`setting\` | string | Outpatient clinic setting appropriate to the specialty | \`outpatient cardiology clinic\` |
| \`patient_demographics\` | object | See below | — |
| \`vitals\` | object | See below | — |
| \`transcript\` | array of objects | 18 turns per encounter in v1.0.0; ordered | — |
| \`gold_soap_note\` | object | Exactly the keys \`subjective\`, \`objective\`, \`assessment\`, \`plan\`; all non-empty | — |
| \`key_clinical_facts\` | array of strings | Non-empty; facts a faithful note should preserve | \`["no shortness of breath", ...]\` |
| \`red_flags\` | array of strings | May be empty; safety-relevant findings or counseling | \`["SpO2 92%"]\` |
| \`flawed_note_variants\` | array of objects | Exactly 2 variants per encounter | — |

## \`patient_demographics\`

| Field | Type | Constraints | Example |
| :--- | :--- | :--- | :--- |
| \`age_years\` | integer | Pediatrics: 1–16; all other specialties: 18–90 | \`59\` |
| \`sex\` | string (enum) | \`female\` or \`male\` (synthetic) | \`male\` |
| \`visit_type\` | string | e.g. new patient visit, follow-up visit, acute same-day visit, routine visit, well-child visit | \`follow-up visit\` |
| \`informant\` | string (enum) | \`patient\`, or \`parent/guardian\` for pediatric encounters | \`patient\` |

No names, dates of birth, addresses, contact details, record numbers, or other identifiers are generated.

## \`vitals\`

| Field | Type | Unit | Plausibility bounds enforced by validator | Example |
| :--- | :--- | :--- | :--- | :--- |
| \`temperature_c\` | float | °C | 35.5–40.0 | \`37.1\` |
| \`heart_rate_bpm\` | integer | beats/min | adults 45–130; pediatrics 50–170 | \`85\` |
| \`respiratory_rate_bpm\` | integer | breaths/min | adults 10–30; pediatrics 12–40 | \`12\` |
| \`systolic_bp_mmhg\` | integer | mmHg | 80–190; at least 20 above diastolic | \`112\` |
| \`diastolic_bp_mmhg\` | integer | mmHg | 40–110 | \`67\` |
| \`spo2_percent\` | integer | % | 88–100 | \`99\` |
| \`height_cm\` | float | cm | age- and sex-appropriate ranges | \`172.0\` |
| \`weight_kg\` | float | kg | consistent with BMI | \`87.8\` |
| \`bmi\` | float | kg/m² | equals weight / height² (±0.15); adults 13–45 | \`29.7\` |

Vitals are conditioned on the presentation (e.g. elevated blood pressure in hypertension follow-up, fever in pediatric ear infection or strep throat, mildly reduced SpO2 in COPD exacerbation, lower resting heart rate in suspected hypothyroidism).

## \`transcript[]\`

| Field | Type | Constraints | Example |
| :--- | :--- | :--- | :--- |
| \`turn\` | integer | Starts at 1, increments by 1 | \`2\` |
| \`speaker\` | string (enum) | \`Clinician\`, \`Patient\`, or \`Parent\` (pediatric encounters) | \`Patient\` |
| \`text\` | string | Utterance text | \`I'm here for a sore throat and runny nose.\` |

## \`gold_soap_note\`

| Field | Type | Description |
| :--- | :--- | :--- |
| \`subjective\` | string | Age/sex opening, history of present illness, associated symptoms, pertinent negatives, past history, current medications, allergies |
| \`objective\` | string | \`Vitals: ...\` line followed by \`Exam: ...\` findings |
| \`assessment\` | string | Clinician's working assessment |
| \`plan\` | string | Plan items stated by the clinician, including follow-up or safety-net advice |

## \`flawed_note_variants[]\`

| Field | Type | Constraints | Example |
| :--- | :--- | :--- | :--- |
| \`variant_id\` | string | Unique; \`<encounter_id>-V1\` or \`-V2\` | \`CSF-0001-V2\` |
| \`soap_note\` | object | The corrupted note; same keys as \`gold_soap_note\`. Exactly one section differs from the gold note | — |
| \`error_type\` | string (enum) | \`hallucination\`, \`omission\`, \`distortion\` | \`omission\` |
| \`severity\` | string (enum) | \`minor\`, \`major\`, \`critical\` (see below) | \`critical\` |
| \`soap_section\` | string (enum) | \`subjective\`, \`objective\`, \`assessment\`, \`plan\` | \`subjective\` |
| \`error_span\` | string | Hallucination: the inserted text, present in the flawed section. Omission: the removed text, present in the gold section and absent from the flawed section. Distortion: the altered text as it appears in the flawed section (for left/right swaps, the swapped side word) | \`Allergies: sulfa drugs (hives).\` |
| \`ground_truth\` | string | Hallucination: \`Not stated anywhere in the encounter transcript.\` Omission: the omitted text. Distortion: the original correct text (for left/right swaps, the correct side word) | \`Allergies: sulfa drugs (hives).\` |
| \`clinical_rationale\` | string | Why the change matters clinically | \`The documented allergy ... is omitted ...\` |

### Label definitions

- **hallucination** — the note adds information not supported by the transcript (e.g. fabricated weight loss, a murmur, a prescription).
- **omission** — the note drops information that was stated (e.g. pertinent negatives, a documented allergy, a plan item).
- **distortion** — the note changes stated information (e.g. heart rate or temperature altered, symptom duration changed, medication dose changed, left/right side swapped).

Severity (assigned by rule from the clinical content of the edit):
- **minor** — unlikely to change management (e.g. added travel history, small duration change, omission of "no known drug allergies").
- **major** — could change interpretation or management (e.g. altered vital sign, fabricated alarm symptom, dropped follow-up instruction).
- **critical** — patient-safety risk (e.g. omitted documented drug allergy, medication dose error, left/right swap, fabricated corticosteroid prescription, dropped plan action in an encounter with a red flag).

## CSV column mapping (flattened)

| CSV column(s) | Source |
| :--- | :--- |
| \`encounter_id\`, \`specialty\`, \`setting\` | top-level fields |
| \`age_years\`, \`sex\`, \`visit_type\`, \`informant\` | \`patient_demographics\` |
| \`temperature_c\`, \`heart_rate_bpm\`, \`respiratory_rate_bpm\`, \`systolic_bp_mmhg\`, \`diastolic_bp_mmhg\`, \`spo2_percent\`, \`height_cm\`, \`weight_kg\`, \`bmi\` | \`vitals\` |
| \`transcript\` | transcript rendered as \`Speaker: text\` lines |
| \`transcript_json\` | \`transcript\` as a JSON string |
| \`gold_subjective\`, \`gold_objective\`, \`gold_assessment\`, \`gold_plan\` | \`gold_soap_note\` |
| \`key_clinical_facts_json\`, \`red_flags_json\`, \`flawed_note_variants_json\` | JSON strings of the corresponding arrays |
| \`variant{1,2}_id\`, \`variant{1,2}_error_type\`, \`variant{1,2}_severity\`, \`variant{1,2}_soap_section\` | variant labels |
| \`variant{1,2}_subjective\`, \`variant{1,2}_objective\`, \`variant{1,2}_assessment\`, \`variant{1,2}_plan\` | variant \`soap_note\` sections |

\`examples/quickstart.py\` shows how to rebuild the nested records from CSV.
