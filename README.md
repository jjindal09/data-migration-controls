# Data migration controls

An original educational SQLite experiment demonstrating why aggregate reconciliation alone is insufficient. Six synthetic records across EUR and GBP include clean, duplicate/missing-key and offsetting-value targets. Independent comparison checks expose both defective targets even when counts and amounts match.

## Reproduce

Python 3.10+ and the standard library only.

```bash
python migration_controls.py --test
python migration_controls.py > results.json
```

Five offline tests passed in the published experiment. Results are illustrative synthetic outcomes, not claims about enterprise migration performance. No client data, real financial records or production systems are used.

Source, design and limitations: [Equal totals are not proof of a correct migration](https://jayantjindal.com/articles/deep-migration-acceptance).

This portfolio reference implementation is provided for viewing and evaluation; no additional reuse license is granted here.
