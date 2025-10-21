## Plan for implementing the expense analyzer for bank statements

### Goal and success criteria
- **Goal**: utility on Python that analyzes CSV statements in the format like `Выписка по счету_19_10_2025.csv`, with filters, categorization, expense goals, and calculation of the number of «days without spending» to return to the goal.
- **Success criteria**:
  - [ ] Parses dates in the format `dd.mm.yyyy hh:mm` and amounts in the format `1 234,56` (RUB).
  - [ ] Supports filters: by date (from/to), by payment purpose (substring/regex).
  - [ ] Categorizes expenses according to rules from the configuration (`mask:category:goal_in_day`).
  - [ ] Builds aggregates: by categories and by date (day/week/month — at least day).
  - [ ] Calculates the average daily expense by category and total.
  - [ ] For exceeded categories, calculates the number of «zero» days needed to return to the goal.
  - [ ] Outputs the report in tabular format to the console; optionally JSON/CSV.

### Input data format (expectations)
- CSV separator: `;`
- Expected key columns:
  - `Дата операции`
  - `Выполнено банком` (date or statuses like `В обработке <sup>2</sup>`)
  - `Сумма в валюте операции (расходы)`
  - `Сумма в валюте операции (поступления)`
  - `Валюта операции`
  - `Детали операции (назначение платежа)`
- Numeric format: spaces as thousand separators, comma as decimal separator (example: `24 900,00`).
- Encoding: UTF-8 (process BOM). File paths and names can be in Cyrillic.
- Status handling: by default, only consider operations where `Выполнено банком` is a date (i.e., successfully completed). Option to include incomplete operations — CLI flag.

### Category configuration format
- File: `categories.rules` (default in the application folder; can be overridden via `--config`).
- Each line: `mask:category:goal_in_day`
  - `mask`: substring, glob (`*`/`?`) or regex (if the string starts with `re:`), applied to the `Детали операции (назначение платежа)` field.
  - `category`: arbitrary name (example: `Продукты`).
  - `goal_in_day`: number in rubles with a dot or comma as a decimal separator (example: `200` or `200,00`).
- Rule priority: top to bottom; first match wins.
- Lines starting with `#` are ignored.
- Examples:
  - `Вкусвилл|Магнит|Дикси:Продукты:200`
  - `Яндекс Go:Такси:150`
  - `Московский транспорт:Транспорт:100`
  - `re:^SP_.*USLUGI$:Ритуальные услуги:0`

### Calculations and metrics
- Analysis period: from `date_from` to `date_to` inclusive; by default, all data from the file.
- We only consider expenses (take the "expenses" column in the currency of the operation or account — by default "in the currency of the operation"; make an option to choose the source).
- Aggregations:
  - By categories: total expenses for the period; average daily expense = `sum / number_of_days_in_period`.
  - By dates: total expenses for the date (for trend analysis).
- Goals and «days without spending»:
  - Let's denote: `S` — total expenses for the category for the period; `G` — goal in day for the category; `D` — number of calendar days in the analyzed period (minimum 1).
  - Required number of «zero» days `N` to return to the goal:
    - Formula: `[ N = max(0, ceil(S / G - D) ) ]`.
    - Logic: we want `(S) / (D + N) <= G` ⇒ `N >= S/G - D`.
  - If `G = 0` and `S > 0`, the goal is violated; `N` count as «∞» or output «unreachable without complete abstention from spending»; behavior set by flag.

### Output report (CLI, console)
- Header: analysis period, active filters, currency.
- Summary of all expenses: `Total`, `Days`, `Average/day`.
- Table by categories:
  - Columns: `Category | Sum | Goal/day | Average/day | Δ to goal | Days without spending (estimate)`
- Table by dates (optional): `Date | Sum | Top purposes (N)`.
- Output of unassigned payment rules (category `Other`) with examples of purposes (top-N by sum).
- Optional formats: `--output json|csv` for integrations.

### CLI interface (suggestion)
- `python -m tools.spending_analyzer --input "/path/to/Выписка.csv" [options]`
- Options:
  - `--config /path/to/categories.rules`
  - `--date-from YYYY-MM-DD` / `--date-to YYYY-MM-DD`
  - `--purpose-include TEXT_OR_REGEX` (supports `re:`)
  - `--purpose-exclude TEXT_OR_REGEX`
  - `--include-pending` (include «В обработке»)
  - `--amount-source operation|account` (which sum to read)
  - `--group-by category|date|both`
  - `--output table|json|csv` (default table)
  - `--locale ru_RU` (future; parser for sums/dates is already fixed for file format)

### Project structure
- Application folder: `tools/spending_analyzer/`
  - `PLAN.md` — this plan.
  - `README.md` — brief description, examples of running.
  - `categories.rules` — example category config with goals.
  - `sample/Выписка.csv` — small anonymized example for tests.
  - `spending_analyzer/` — source code package:
    - `__init__.py`
    - `cli.py` — CLI entry point.
    - `csv_reader.py` — CSV reading and validation.
    - `parsers.py` — date/sum parsing.
    - `filters.py` — date/purpose/status filters.
    - `categorizer.py` — applying rules to operations.
    - `aggregates.py` — groupings and metrics.
    - `reporters.py` — output formatting (table/json/csv).
    - `models.py` — data structures (Transaction, CategoryRule, Aggregates).

### Implementation stages (checklist)
1) Skeleton and examples
   - [x] Create folder/file structure as above (without business logic).
   - [x] Add `sample/Выписка.csv` (5–10 rows) for local checks (copied from real Выписка по счету_19_10_2025.csv).
   - [x] Add minimal `README.md` with an example of running.
   - [x] Check: files in place, script `cli.py` outputs help `--help`.
   - [x] Verification: All modules importable, sample CSV matches production format (quoted dates, HTML in status, all 11 columns).
   - [x] Updated Transaction model to match real CSV structure (11 columns including card number, document number, account/operation amounts).
   - [x] Added comprehensive tests: 6 tests passing (CLI help, module imports, CSV structure validation).

2) CSV parsing and transaction model
   - [x] Implement CSV reading with `;`, UTF-8, BOM support, Cyrillic column names.
   - [x] Normalize columns (check for presence of required ones, report missing ones).
   - [x] Model `Transaction`: operation date, status/completion date, purpose, amount (expense/income), currency.
   - [x] Handle negative amounts as refunds, subtracting from expense totals. (detection helper)
   - Check: output first N transactions in debug mode; unit test with sample including negatives. — [x] (via head() and tests)

3) Date and sum parsing
   - [x] Date: `dd.mm.yyyy hh:mm` → `datetime` (local timezone, naive).
   - [x] Sum: strings like `1 234,56` → `Decimal` (remove spaces, comma → dot).
   - [x] Handle non-numeric or malformed sums (e.g., raise error or skip).
   - [x] Choice of sum source: «in the currency of the operation»/«in the account currency» (CLI flag).
   - Check: unit tests for parsing 10–15 examples, including edges like '0,00', negatives, and invalid formats. — [x]
4) Filters
   - [x] Date filter (`--date-from/--date-to`).
   - [x] Purpose filter: include/exclude (substring and `re:`).
   - [x] Filter by currency if multi-currency is present.
   - [x] Flag `--include-pending` to include «В обработке» operations.
   - [x] Check: count transactions before/after filtering; integration test with filtered subsets matching expected counts.

5) Category configuration and categorization
   - [x] Parser `categories.rules` (skip empty/comment lines, order — priority).
   - [x] Support `glob` and `regex` (with `re:` prefix) for masks.
   - [x] Assign category to the first matching mask, otherwise `Other`.
   - [x] Validate config: check for duplicates, invalid goals, and log warnings.
   - [x] Check: report top-N purposes without category and correctness of examples; unit tests for glob/regex matching on 10+ purpose strings.

6) Aggregations and metrics
   - [x] By categories: sum, average daily expense, comparison with goal (handle negatives reducing sums).
   - [x] By dates: sum for the date (for `--group-by date|both`).
   - [x] Period `D`: number of calendar days between `date_from` and `date_to` (inclusive); handle D=0 as 1 for averages.
   - [x] Check: comparison with manual counting on `sample/Выписка.csv`; unit tests for aggregation formulas with edge inputs.
   - [x] **ENHANCED**: Period calculation now accepts explicit date_from/date_to parameters (critical fix for correct averages when filter range ≠ transaction range).
   - [x] **ENHANCED**: Added 64 comprehensive tests including 7 explicit date range tests, 13+ edge cases (multi-currency, negative daily totals, leap years, year boundaries, etc.).
   - [x] **ENHANCED**: Integration test now includes exact manual verification with precise assertions (total 5116.84 RUB, per-category breakdowns).
   - [x] **GAP-FILLED**: Added error handling for invalid date ranges (date_from > date_to) - raises ValueError with clear message.
   - [x] **GAP-FILLED**: Added multi-currency warning logging - warns when aggregating transactions in different currencies without conversion.
   - [x] **GAP-FILLED**: Added 14 new tests covering: invalid date ranges (3 tests), filtered transactions with explicit range (2 tests), goal=0 with negative sums (2 tests), performance tests for 10k transactions (2 tests), non-leap year February edge cases (3 tests), multi-currency warning verification (2 tests).
   - [x] **GAP-FILLED**: Removed calculate_days_without_spending stub from aggregates.py (will be in Stage 7).

7) Goals and «days without spending»
   - [x] Implementation of the formula `N = max(0, ceil(S/G - D))`; handling edges (G=0, S=0, S<0, floating-point precision with Decimal).
   - [x] Output `∞/—` when the goal cannot be achieved without complete abstention from spending (configurable).
   - [x] Check: 4–5 scenarios (below goal, exactly goal, slightly above, strongly above, G=0); add unit tests for 10+ input combinations including negatives.
   - [x] **COMPLETE**: Added `UnreachableGoalFormat` config class with 3 formats (inf/dash/text).
   - [x] **COMPLETE**: Added validation for negative goals (raises ValueError with clear message).
   - [x] **COMPLETE**: Added logging/warnings for unreachable goals (G=0 with S>0).
   - [x] **COMPLETE**: Integrated `calculate_days_without_spending` into `aggregate_by_category` result dict.
   - [x] **COMPLETE**: Added 17 new comprehensive tests (total 47 tests):
     - 4 tests for configurable unreachable formats (inf/dash/text/invalid)
     - 3 tests for negative goal validation
     - 6 tests for integration with aggregate_by_category (multi-category, refunds, formats, no goal)
     - 2 tests for logging verification (unreachable goal warning, invalid goal error)
     - 3 tests for performance/edge cases (large numbers, zero period protection, precise decimals)
   - [x] **COMPLETE**: All tests passing (47/47), Stage 7 fully implemented per plan with all subtleties addressed.

8) Reports
   - [x] Table output to console (alignment, thousand separators, `,`/`.` configurable).
   - [x] Handle large numbers and internationalization (e.g., RUB symbols).
   - [x] `--output json|csv` (coexists peacefully with table).
   - [x] «Unassigned purposes» block (top-N by sum with examples of purposes).
   - [x] Check: visual and machine check of JSON/CSV structure; integration tests comparing output to golden files.
   - [x] **COMPLETE**: Implemented all three output formats (table/json/csv) with proper formatting.
   - [x] **COMPLETE**: Russian-style number formatting (space as thousand separator, comma as decimal).
   - [x] **COMPLETE**: Currency symbol support (₽ for RUB, $ for USD, € for EUR, £ for GBP).
   - [x] **COMPLETE**: Unassigned purposes reporting with top-N by expense amount (now configurable via --unassigned-top-n).
   - [x] **COMPLETE**: Added CLI flags: --output (multiple), --group-by, --csv-mode, --verbose, --quiet, --decimal-separator, --unassigned-top-n, --locale.
   - [x] **COMPLETE**: Added formatted fields in JSON/CSV for consistency.
   - [x] **COMPLETE**: Allowed multiple simultaneous outputs.
   - [x] **COMPLETE**: Added 28+ comprehensive tests for reporters (all passing), including new features.
   - [x] **COMPLETE**: Manual testing confirmed: table output beautiful, JSON valid with formatted, CSV parseable with formatted numbers.
   - [x] **COMPLETE**: Integration with categorization, aggregation, and "days without spending" from previous stages.
   - [x] **COMPLETE**: Added golden file comparisons and more edge tests.

9) CLI and UX
   - [ ] Full `--help` with examples.
   - [ ] Non-zero exit code on critical input errors/config errors.
   - [ ] Logging levels `--verbose`/`--quiet`.
   - Check: scenarios of running, errors, messages are understandable; test CLI with invalid inputs for proper error codes.

10) Documentation and readiness for use
   - [ ] Update `README.md`: examples of configuration, typical requests, FAQ.
   - [ ] Add a minimal set of rules to `categories.rules` (Products/Taxi/Transport).
   - [ ] Final check on a real statement (without publishing private data).
   - [ ] Create diverse sample CSVs: one with refunds, one with multi-currency, one empty, and one with pending ops.

### Example runs (expected scenarios)
```bash
# Summary report for the entire file period
python -m tools.spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --config tools/spending_analyzer/categories.rules --group-by both

# For a week by products, show only completed operations
python -m tools.spending_analyzer --input "./Выписка по счету_19_10_2025.csv" \
  --date-from 2025-10-12 --date-to 2025-10-19 \
  --purpose-include "Вкусвилл|Магнит|Дикси" --group-by category

# JSON output for integrations
python -m tools.spending_analyzer --input "./Выписка по счету_19_10_2025.csv" --output json
```

### Testing Strategy
To ensure each stage is independently verifiable, we'll use a combination of unit tests (via pytest), integration tests, and manual checks. Tests will cover normal cases, edge cases, and subtleties like invalid data or calculations.

- **Unit Tests**: For isolated functions (e.g., parsers.py tested with 20+ examples including invalid dates, negative amounts, and non-numeric goals).
- **Integration Tests**: End-to-end flows (e.g., full CSV to report with sample data).
- **Edge Case Coverage**: Include tests for empty files, pending operations, refunds (negative expenses), multi-currency, G=0 with S>0, D=0, and regex/glob mask failures.
- **Automation**: Run `pytest` after each stage; aim for 100% coverage on new code.
- **Manual Verification**: Compare outputs against expected results from sample CSVs.

### Unresolved issues (options for next iterations)
- Support for multiple currencies and automatic conversion.
- Accounting for returns/corrections (beyond basic negatives).
- Export to Markdown/HTML with diagrams.



