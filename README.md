# Aletheon Synthetic AML Transactions (Fintech and Credit Union)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25469066.svg)](https://doi.org/10.5281/zenodo.25469066)
[![Data licence: CC BY 4.0](https://img.shields.io/badge/data%20licence-CC%20BY%204.0-blue.svg)](LICENSE-DATA)
[![Code licence: MIT](https://img.shields.io/badge/code%20licence-MIT-green.svg)](LICENSE)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-dataset-yellow.svg)](https://huggingface.co/datasets/aletheon/aml-synthetic-transactions)
[![Kaggle](https://img.shields.io/badge/Kaggle-dataset-20BEFF.svg)](https://www.kaggle.com/datasets/bonghalee/aml-synthetic-transactions)

> **Free public release, not independently reviewed. Scenario parameters are drawn from cited public typology sources (FinCEN, FBI IC3, FATF, published research) and, where no source gives a figure, from Aletheon's recorded judgment. No outside AML expert has reviewed them. Synthetic data: no real customers.**

Two synthetic banking datasets (a US fintech and a US credit union) with customers, accounts, counterparties, relationships and transactions, plus a separate answer key: transaction, account and customer labels, expected alerts and graded investigation cases. Money laundering and sanctions typologies are hidden among ordinary activity, including legitimate look-alikes that cause realistic false positives. Each package includes reference rules, a scorer and a dataset checker.

Version 1.0 · DOI: [10.5281/zenodo.25469066](https://doi.org/10.5281/zenodo.25469066)

## Download

| Where | What you get |
|---|---|
| [GitHub Releases](https://github.com/krimbaud96/aletheon-aml-synthetic-data/releases/latest) | One zip per sector, with checksums |
| [Hugging Face](https://huggingface.co/datasets/aletheon/aml-synthetic-transactions) | Unzipped CSVs, browsable in the dataset viewer, loadable with `datasets` or pandas |
| [Kaggle](https://www.kaggle.com/datasets/bonghalee/aml-synthetic-transactions) | The same files, with a starter notebook |
| [Zenodo](https://doi.org/10.5281/zenodo.25469066) | Permanent archive with a DOI, for citation |

## What is inside

| Sector | Folder | Customers | Accounts | Transactions | Illicit share | Investigation cases |
|---|---|---|---|---|---|---|
| US fintech | `fintech/` | 3,070 | 3,964 | 404,681 | 0.39% | 141 |
| US credit union | `credit_union/` | 2,545 | 3,712 | 298,889 | 0.22% | 208 |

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

- Data (everything in the sector packages except the two `.py` scripts): [CC BY 4.0](LICENSE-DATA). You may share and adapt it, including commercially, if you give credit: "Synthetic data by Bongha Lee, licensed under CC BY 4.0", with a link to this repository.
- Code (`score_alerts.py`, `check_dataset.py`, `scripts/`, notebooks): [MIT](LICENSE).
- Each package also carries the same terms in its own `LICENSE.txt`.

## Cite

Use the "Cite this repository" button on GitHub, or the DOI above.

## Feedback

Open an issue on this repository for errors, questions or requests.
