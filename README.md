# Spending Analyzer

A CLI tool to analyze bank statement CSVs, categorize expenses, and estimate "days without spending" needed to get back to goals.

## Quick start

```bash
python -m tools.spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --group-by both
```

## Installation
- Requires Python 3.10+
- No external dependencies for stage 1
- Standard library only (csv, decimal, datetime, argparse)

## Input CSV Format
The tool expects Russian bank statement CSVs with the following structure:
- **Separator**: semicolon (`;`)
- **Encoding**: UTF-8 with BOM support
- **Columns** (11 required):
  - Дата операции (quoted, format: "dd.mm.yyyy hh:mm")
  - Выполнено банком (date or status like "В обработке <sup>2</sup>")
  - Номер документа
  - Сумма в валюте операции (поступления)
  - Сумма в валюте операции (расходы)
  - Валюта операции
  - Сумма в валюте счета (поступления)
  - Сумма в валюте счета (расходы)
  - Валюта счета
  - Детали операции (назначение платежа)
  - Номер карты

See `sample/Выписка.csv` for a realistic example (11 transactions: 9 completed + 2 pending).

By default, pending operations (e.g., rows with `Выполнено банком` like `В обработке <sup>2</sup>`) are excluded from analysis. Use `--include-pending` to include them.

## Category Configuration
Edit `categories.rules` to define spending categories and daily goals:
```
# Format: mask:category:goal_in_day
# Substring match (case-sensitive by default):
Вкусвилл:Продукты:200
Яндекс Go:Такси:150
Московский транспорт:Транспорт:100

# Regex OR example (use re: prefix):
re:Вкусвилл|Магнит|Дикси:Продукты:200

# Glob example (wildcards * and ?):
*транспорт*:Транспорт:100
```

You can enable case-insensitive matching from the CLI with `--categories-ci` when using features that categorize (e.g., uncategorized top purposes).

## Project structure
- `tools/spending_analyzer/spending_analyzer/` — source package
  - `cli.py` — CLI entry point
  - `models.py` — Transaction and CategoryRule data classes
  - `csv_reader.py`, `parsers.py`, `filters.py` — (Stage 2+)
  - `categorizer.py`, `aggregates.py`, `reporters.py` — (Stage 3+)
- `tools/spending_analyzer/sample/` — sample CSV (production format)
- `tools/spending_analyzer/tests/` — pytest test suite
- `tools/spending_analyzer/categories.rules` — example categorization rules

## Development

### Show help
```bash
python -m tools.spending_analyzer --help
```

### Run tests
```bash
# All tests
pytest tools/spending_analyzer/tests/ -v

# Specific test file
pytest tools/spending_analyzer/tests/test_stage1_basic.py -v
```
