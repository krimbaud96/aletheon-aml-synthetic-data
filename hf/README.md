---
license: cc-by-4.0
pretty_name: {{short_title}}
language:
  - en
task_categories:
  - tabular-classification
  - graph-ml
tags:
  - finance
  - anti-money-laundering
  - fraud-detection
  - synthetic
  - tabular
size_categories:
  - {{size_category}}
configs:
  - config_name: fintech_transactions
    data_files: fintech/data/transactions.csv
    default: true
  - config_name: fintech_accounts
    data_files: fintech/data/accounts.csv
  - config_name: fintech_customers
    data_files: fintech/data/customers.csv
  - config_name: fintech_counterparties
    data_files: fintech/data/counterparties.csv
  - config_name: fintech_relationships
    data_files: fintech/data/relationships.csv
  - config_name: fintech_transaction_labels
    data_files: fintech/answer_key/transaction_labels.csv
  - config_name: fintech_account_labels
    data_files: fintech/answer_key/account_labels.csv
  - config_name: fintech_customer_labels
    data_files: fintech/answer_key/customer_labels.csv
  - config_name: fintech_expected_alerts
    data_files: fintech/answer_key/expected_alerts.csv
  - config_name: fintech_cases
    data_files: fintech/answer_key/cases.csv
  - config_name: fintech_case_subjects
    data_files: fintech/answer_key/case_subjects.csv
  - config_name: credit_union_transactions
    data_files: credit_union/data/transactions.csv
  - config_name: credit_union_accounts
    data_files: credit_union/data/accounts.csv
  - config_name: credit_union_customers
    data_files: credit_union/data/customers.csv
  - config_name: credit_union_counterparties
    data_files: credit_union/data/counterparties.csv
  - config_name: credit_union_relationships
    data_files: credit_union/data/relationships.csv
  - config_name: credit_union_transaction_labels
    data_files: credit_union/answer_key/transaction_labels.csv
  - config_name: credit_union_account_labels
    data_files: credit_union/answer_key/account_labels.csv
  - config_name: credit_union_customer_labels
    data_files: credit_union/answer_key/customer_labels.csv
  - config_name: credit_union_expected_alerts
    data_files: credit_union/answer_key/expected_alerts.csv
  - config_name: credit_union_cases
    data_files: credit_union/answer_key/cases.csv
  - config_name: credit_union_case_subjects
    data_files: credit_union/answer_key/case_subjects.csv
---

# {{title}}

> **{{label}}**

{{description}}

Version {{version}} · {{doi_line}} · Source and issues: [GitHub](https://github.com/{{github_repo}})

## What is inside

| Sector | Folder | Customers | Accounts | Transactions | Illicit share | Investigation cases |
|---|---|---|---|---|---|---|
{{stats_table}}

Each sector folder holds `data/` (what a monitoring system sees) and `answer_key/` (labels, expected alerts and investigation cases), plus a data dictionary, scenario descriptions, reference rules, a realism report and a limitations note. Pick a table from the subset menu above to browse it.

## Load it

```python
from datasets import load_dataset

tx = load_dataset("{{huggingface_repo}}", "fintech_transactions", split="train")
labels = load_dataset("{{huggingface_repo}}", "fintech_transaction_labels", split="train")
```

Or with pandas:

```python
import pandas as pd

tx = pd.read_csv("hf://datasets/{{huggingface_repo}}/fintech/data/transactions.csv")
```

## Score your alerts

Download a sector folder, run your rules or model on `data/`, save the alerts with an `account_id` column, then:

```bash
python fintech/score_alerts.py my_alerts.csv --package fintech
```

The starter notebook `aletheon_aml_starter.ipynb` does this end to end with a simple rule.

## Intended use and limitations

For testing transaction monitoring, benchmarking detection models, teaching and research. The data is synthetic and no outside AML expert has reviewed the scenario parameters, so results are not evidence that a system meets any regulatory requirement. See `LIMITATIONS.md` in each sector folder.

## Licence and citation

Data: CC BY 4.0. Credit it as "{{credit}}" and link to this page. The two `.py` scripts: MIT.

Cite with the DOI above, or use the citation file in the [GitHub repository](https://github.com/{{github_repo}}).
