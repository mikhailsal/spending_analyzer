# Spending Analyzer

A CLI tool to analyze bank statement CSVs, categorize expenses, and estimate "days without spending" needed to get back to goals.

## Quick start

```bash
python -m tools.spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --group-by both
```

## Installation
- Requires Python 3.9+
- No external deps for stage 1

## Project structure
- `tools/spending_analyzer/spending_analyzer/` — source package
- `tools/spending_analyzer/sample/` — sample input data
- `tools/spending_analyzer/categories.rules` — example rules

## Development
- Show help:
```bash
python -m tools.spending_analyzer --help
```

- Run tests:
```bash
pytest -q
```
