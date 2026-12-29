# Changelog

## v1.0.1 — 2026-12-28 (QC revision, local; not yet republished)

- Fixed 4 contradicted hallucination labels (CSF-0030-V1, CSF-0040-V2, CSF-0061-V1, CSF-0147-V2): a hallucination is now replaced when the inserted finding, or a synonymous finding, is already present in the transcript or gold note. Hallucination selection otherwise follows the v1.0.0 seeded draws, so encounter IDs and sample membership are unchanged.
- Reworded loose hallucination rationales (weight loss asked about and denied; examination documented no murmur; inhaled corticosteroid in the plan).
- Fixed the pediatric grammar error "Follow up in as needed if needed." (6 viral-exanthem encounters) to "Follow up as needed."
- Added pediatric age bounds: ear pulling only for ages 1-5; ages 1-2 use "with crying or feeding" and "pauses during feeding" instead of "with running" and "difficulty speaking".
- Severity consistency: temperature distortions are major, or critical when the written temperature is 40.0 C or higher; omissions of denied red-flag symptoms are major.
- Added 7 QC checks to the validator (39 checks total).
- Free sample license aligned to CC0 1.0 across channels; documentation cleanup (stray caret, escaped backticks, product-link placeholders, generator references in free-bundle docs).
- Updated label statistics: severity major 451, minor 239, critical 110; SOAP section subjective 388, objective 209, plan 177, assessment 26.


## v1.0.0 — 2026-12-26

- Initial release of the Synthetic Clinical Workflow & Ambient-Scribe SOAP Faithfulness Evaluation Pack.
- 400 unique synthetic outpatient encounters across 10 specialties (40 each).
- 800 labeled flawed SOAP note variants (2 per encounter): hallucination 267, omission 267, distortion 266.
- Severity labels: major 440, minor 251, critical 109.
- Exports in JSONL, CSV (flattened), and Parquet for the full pack and the stratified 40-encounter free sample.
- Added dataset card, data dictionary, methodology and limitations, sample license (CC BY 4.0), commercial license terms.
- Added examples/quickstart.py and examples/eval_faithfulness.py, plus generator and validator scripts.
