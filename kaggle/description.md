**{{label}}**

{{description}}

Version {{version}} · {{doi_line}} · Source and issues: https://github.com/{{github_repo}}

## What is inside

| Sector | Folder | Customers | Accounts | Transactions | Illicit share | Investigation cases |
|---|---|---|---|---|---|---|
{{stats_table}}

- `data/`: what a monitoring system sees. Build your rules or model on these tables only.
- `answer_key/`: transaction, account and customer labels, expected alerts and investigation cases with dispositions.
- `DATA_DICTIONARY.md`, `SCENARIOS.md`, `REFERENCE_RULES.md`, `REALISM_REPORT.md`, `LIMITATIONS.md`.
- `score_alerts.py`: scores alerts (a CSV with an `account_id` column) against the answer key.

## Ideas

- Beat the reference rules: higher recall at the same precision.
- Train a transaction or account classifier and see which typologies it misses.
- Build a graph of transfers and find the money mule rings.
- Compare how the same schemes look at a fintech and at a credit union.

## Licence

Data: CC BY 4.0. Credit it as "{{credit}}". The two `.py` scripts: MIT. Synthetic data, not evidence of regulatory compliance; see `LIMITATIONS.md`.
