# Changelog

## v1.0.0 — 2026-12-26

- Initial release of the Synthetic Clinical Workflow & Ambient-Scribe SOAP Faithfulness Evaluation Pack.
- 400 unique synthetic outpatient encounters across 10 specialties (40 each).
- 800 labeled flawed SOAP note variants (2 per encounter): hallucination 267, omission 267, distortion 266.
- Severity labels: major 440, minor 251, critical 109.
- Exports in JSONL, CSV (flattened), and Parquet for the full pack and the stratified 40-encounter free sample.
- Added dataset card, data dictionary, methodology and limitations, sample license (CC BY 4.0), commercial license terms.
- Added examples/quickstart.py and examples/eval_faithfulness.py, plus generator and validator scripts.
