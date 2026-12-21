# {{title}}

{{doi_badge}}
[![Data licence: CC BY 4.0](https://img.shields.io/badge/data%20licence-CC%20BY%204.0-blue.svg)](LICENSE-DATA)
[![Code licence: MIT](https://img.shields.io/badge/code%20licence-MIT-green.svg)](LICENSE)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-dataset-yellow.svg)](https://huggingface.co/datasets/{{huggingface_repo}})
[![Kaggle](https://img.shields.io/badge/Kaggle-dataset-20BEFF.svg)](https://www.kaggle.com/datasets/{{kaggle_dataset}})

> **{{label}}**

{{description}}

Version {{version}} · {{doi_line}}

## Download

| Where | What you get |
|---|---|
| [GitHub Releases](https://github.com/{{github_repo}}/releases/latest) | One zip per sector, with checksums |
| [Hugging Face](https://huggingface.co/datasets/{{huggingface_repo}}) | Unzipped CSVs, browsable in the dataset viewer, loadable with `datasets` or pandas |
| [Kaggle](https://www.kaggle.com/datasets/{{kaggle_dataset}}) | The same files, with a starter notebook |
{{zenodo_row}}

## What is inside

| Sector | Folder | Customers | Accounts | Transactions | Illicit share | Investigation cases |
|---|---|---|---|---|---|---|
{{stats_table}}

Each sector folder has:

- `data/`: what a monitoring system would see (customers, accounts, counterparties, relationships, transactions).
- `answer_key/`: ground truth (transaction, account and customer labels, expected alerts, investigation cases). Keep it out of your system until you score.
- `DATA_DICTIONARY.md`, `SCENARIOS.md`, `REFERENCE_RULES.md`, `REALISM_REPORT.md`, `LIMITATIONS.md`.
- `score_alerts.py` (score your alerts) and `check_dataset.py` (check the tables against the schema). Both need only Python 3.10+.

## Quick start

```bash
# 1. Download and unzip a sector package from the latest release, e.g. into fintech/
# 2. Run your rules or model on fintech/data/ and save alerts with an account_id column
# 3. Score them against the answer key
python fintech/score_alerts.py my_alerts.csv --package fintech
```

The starter notebook (`notebooks/aletheon_aml_starter.ipynb`) loads the data, runs a simple rule and scores it.

## Limitations

This data is synthetic. It is meant for testing, benchmarking, teaching and research, not as evidence that a monitoring system meets any regulatory requirement. Read `LIMITATIONS.md` in each sector folder before relying on the results.

## Licence

- Data (everything in the sector packages except the two `.py` scripts): [CC BY 4.0](LICENSE-DATA). You may share and adapt it, including commercially, if you give credit: "{{credit}}", with a link to this repository.
- Code (`score_alerts.py`, `check_dataset.py`, `scripts/`, notebooks): [MIT](LICENSE).
- Each package also carries the same terms in its own `LICENSE.txt`.

## Cite

Use the "Cite this repository" button on GitHub, or the DOI above.

## Feedback

Open an issue on this repository for errors, questions or requests.
