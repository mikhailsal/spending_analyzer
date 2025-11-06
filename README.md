# Spending Analyzer

A CLI tool to analyze bank statement CSVs, categorize expenses, and estimate "days without spending" needed to get back to goals.

## Quick start

```bash
# First, navigate to the spending analyzer directory
cd tools/spending_analyzer

# Generate a table report with categories
python -m spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --config categories.rules

# Generate JSON output
python -m spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --config categories.rules --output json

# Generate CSV with categories and dates
python -m spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --config categories.rules --group-by both --output csv

# Show detailed transactions within each category
python -m spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --config categories.rules --show-transactions
```

### Minimal usage

If you provide only `--input`, the tool now generates a default table report (grouped by category) using the operation currency amounts:

```bash
python -m spending_analyzer --input "./Выписка по счету_19_10_2025.csv"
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

#### Minimal example

```bash
python -m spending_analyzer --input "./Выписка по счету_19_10_2025.csv"
```

## Output Formats

The tool supports three output formats:

### Table (default)
Beautiful console table with Russian-style formatting:
- Thousand separators: spaces (e.g., "1 234,56")
- Decimal separator: comma
- Currency symbols: ₽ for RUB, $ for USD, € for EUR, £ for GBP
- Categories sorted by total expense
- Shows unassigned purposes (transactions not matching any category rule)

```bash
python -m spending_analyzer --input "Выписка.csv" --config categories.rules
```

### JSON
Structured JSON output for integrations:
```bash
python -m spending_analyzer --input "Выписка.csv" --config categories.rules --output json
```

Output structure:
```json
{
  "period": {"date_from": "...", "date_to": "...", "period_days": 10},
  "currency": "RUB",
  "summary": {"total_sum": 1234.56, "total_count": 10, "average_per_day": 123.46},
  "by_category": {...},
  "by_date": {...},
  "unassigned_purposes": [...]
}
```

### CSV
CSV output with semicolon separator for Excel compatibility:
```bash
python -m spending_analyzer --input "Выписка.csv" --config categories.rules --output csv
```

Use `--csv-mode` to control what to export:
- `category` (default): category aggregates only
- `date`: daily totals only
- `both`: both category and date tables

## CLI Options

### Report Generation
- `--config PATH`: Path to categories.rules file (enables categorized reports)
- `--output {table,json,csv}`: Output format (default: table)
- `--group-by {category,date,both}`: Group by category, date, or both (default: category)
- `--csv-mode {category,date,both}`: CSV output mode (default: category)
- `--show-transactions`: Show detailed list of all transactions within each category

### Filtering
- `--date-from YYYY-MM-DD`: Start date (inclusive)
- `--date-to YYYY-MM-DD`: End date (inclusive)
- `--purpose-include TEXT`: Include only matching transactions (supports `re:` prefix for regex)
- `--purpose-exclude TEXT`: Exclude matching transactions (supports `re:` prefix for regex)
- `--currency CODE`: Filter by currency (e.g., RUB, USD)
- `--amount-source {operation,account}`: Which amount columns to use (default: operation)

### Other Options
- `--verbose`: Enable debug logging
- `--quiet`: Suppress informational messages (takes precedence over `--verbose`)
- `--categories-ci`: Case-insensitive category matching
- `--include-pending`: Include pending operations (not yet completed by bank)
- `--debug`: Show first 5 transactions
- `--count`: Show transaction counts before/after filtering
- `--uncategorized-top N`: Show top-N uncategorized purposes

## Examples

### Basic usage
```bash
# Generate table report for all transactions
python -m spending_analyzer --input "Выписка.csv" --config categories.rules

# Filter by date range
python -m spending_analyzer --input "Выписка.csv" --config categories.rules \
  --date-from 2025-10-01 --date-to 2025-10-31

# Filter by purpose (show only grocery stores)
python -m spending_analyzer --input "Выписка.csv" --config categories.rules \
  --purpose-include "re:Вкусвилл|Магнит|Дикси"

# Generate JSON for a specific week
python -m spending_analyzer --input "Выписка.csv" --config categories.rules \
  --date-from 2025-10-12 --date-to 2025-10-19 --output json
```

### Advanced usage
```bash
# Show categories and daily breakdown in table
python -m spending_analyzer --input "Выписка.csv" --config categories.rules \
  --group-by both

# Show detailed transactions within each category
python -m spending_analyzer --input "Выписка.csv" --config categories.rules \
  --show-transactions

# Export to CSV with both categories and dates
python -m spending_analyzer --input "Выписка.csv" --config categories.rules \
  --output csv --csv-mode both > report.csv

# Debug mode: see raw transactions after filtering
python -m spending_analyzer --input "Выписка.csv" --debug --count \
  --date-from 2025-10-01 --purpose-exclude "В обработке"
```

## FAQ

1. **How do I include pending operations?**
   - Use the `--include-pending` flag. This will include transactions marked as "В обработке" or similar statuses.

2. **How does the "days without spending" formula work?**
   - We use the formula: N = max(0, ceil(S/G - D)), where S is the total expenses for the period, G is the category goal per day, and D is the number of days in the analyzed period. If S ≤ G × D, then N = 0.

3. **What happens if my goal is 0?**
   - If G = 0 and S > 0, the goal is considered unreachable without complete abstention from spending; the output format is configurable (∞, —, or text). If S ≤ 0, then N = 0.

4. **How do I see detailed transactions within each category?**
   - Use the `--show-transactions` flag. This will display all individual transactions grouped by category, showing date, amount, and purpose for each transaction.

5. **How are numbers formatted in the output?**
   - Thousand separators are spaces (e.g., "1 234,56"), decimal separator is a comma. Currency symbols are ₽ for RUB, $ for USD, € for EUR, £ for GBP.

6. **Are categories case-sensitive?**
   - By default, categories are case-sensitive. You can enable case-insensitive matching with `--categories-ci`.

7. **How does the tool handle multi-currency statements?**
   - The tool is designed to work with Russian bank statements (RUB) by default. If you need to handle other currencies, you would need to adjust the `categories.rules` file to include currency-specific rules and ensure the `--currency` option is used correctly.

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
python -m spending_analyzer --help
```

### Run tests
```bash
# All tests
pytest tools/spending_analyzer/tests/ -v

# Specific test file
pytest tools/spending_analyzer/tests/test_stage1_basic.py -v
```
