import argparse
from datetime import datetime
from decimal import Decimal
from . import __version__
from .csv_reader import head, read_csv
from .models import Transaction
from .categorizer import load_rules, categorize_transaction, get_uncategorized_purposes
from .filters import filter_by_date, filter_by_purpose, filter_by_currency
from .aggregates import aggregate_by_category, aggregate_by_date, calculate_period_days
from .reporters import format_table_report, format_json_report, format_csv_report, collect_unassigned_purposes
import sys
import locale


def build_parser() -> argparse.ArgumentParser:
    epilog_text = """
EXAMPLES:
  # Basic report with categories
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules

  # Filter by date range
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules \\
    --date-from 2025-10-01 --date-to 2025-10-31

  # Show only grocery expenses
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules \\
    --purpose-include "re:Вкусвилл|Магнит|Дикси"

  # JSON output for integrations
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules \\
    --output json

  # Group by both categories and dates, export to CSV
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules \\
    --group-by both --output csv --csv-mode both > report.csv

  # Debug mode: show raw transactions after filtering
  python -m tools.spending_analyzer --input "Выписка.csv" --debug --count \\
    --date-from 2025-10-01

  # Find top uncategorized expenses
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules \\
    --uncategorized-top 10

  # Verbose logging for troubleshooting
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules \\
    --verbose

  # Show detailed transactions in each category
  python -m tools.spending_analyzer --input "Выписка.csv" --config categories.rules \\
    --show-transactions

  # Minimal: just provide --input to get a default table report (category summary)
  python -m tools.spending_analyzer --input "Выписка.csv"

For more information, see README.md in the spending_analyzer directory.
"""
    
    parser = argparse.ArgumentParser(
        prog="spending-analyzer",
        description=(
            "Analyze bank statement CSVs, categorize expenses, and compute summary reports."
        ),
        epilog=epilog_text,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--input",
        dest="input",
        required=False,
        help="Path to CSV file (stage 1: optional, used later stages)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print first 5 transactions for debugging (requires --input)",
    )
    parser.add_argument(
        "--exclude-pending",
        action="store_true",
        help="Exclude operations that are not yet completed by bank (e.g., 'В обработке')",
    )
    parser.add_argument(
        "--amount-source",
        choices=["operation", "account"],
        default="operation",
        help=(
            "Which amount columns to use: 'operation' (Сумма в валюте операции) or 'account' (Сумма в валюте счета)."
        ),
    )
    parser.add_argument(
        "--date-from",
        dest="date_from",
        help="Start date for filtering (format: YYYY-MM-DD, inclusive)",
    )
    parser.add_argument(
        "--date-to",
        dest="date_to",
        help="End date for filtering (format: YYYY-MM-DD, inclusive)",
    )
    parser.add_argument(
        "--purpose-include",
        dest="purpose_include",
        help="Include only transactions matching this pattern (supports 're:' prefix for regex)",
    )
    parser.add_argument(
        "--purpose-exclude",
        dest="purpose_exclude",
        help="Exclude transactions matching this pattern (supports 're:' prefix for regex)",
    )
    parser.add_argument(
        "--currency",
        dest="currency",
        help="Filter by currency code (e.g., 'RUB')",
    )
    parser.add_argument(
        "--count",
        action="store_true",
        help="Show count of transactions before and after filtering",
    )
    parser.add_argument(
        "--config",
        dest="config",
        help="Path to categories.rules for categorization features",
    )
    parser.add_argument(
        "--uncategorized-top",
        dest="uncategorized_top",
        type=int,
        default=0,
        help="Show top-N uncategorized purposes with totals (requires --input; optional --config)",
    )
    parser.add_argument(
        "--categories-ci",
        action="store_true",
        help="Use case-insensitive matching for category rules",
    )
    parser.add_argument(
        "--group-by",
        dest="group_by",
        choices=["category", "date", "both"],
        default="category",
        help="Group expenses by category, date, or both",
    )
    parser.add_argument(
        "--output",
        dest="output_formats",
        choices=["table", "json", "csv"],
        action="append",
        default=[],  # Changed from ["table"]
        help="Output format(s) - can be specified multiple times (default: table)",
    )
    parser.add_argument(
        "--csv-mode",
        dest="csv_mode",
        choices=["category", "date", "both"],
        default="category",
        help="CSV output mode: category, date, or both (only for --output csv)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress informational messages",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"spending-analyzer {__version__}",
    )
    parser.add_argument(
        "--decimal-separator",
        choices=["comma", "dot"],
        default="comma",
        help="Decimal separator for formatted numbers (default: comma)",
    )
    parser.add_argument(
        "--unassigned-top-n",
        type=int,
        default=10,
        help="Number of top unassigned purposes to show (default: 10, 0 for all)",
    )
    parser.add_argument(
        "--show-transactions",
        action="store_true",
        help="Show detailed transactions for each category",
    )
    parser.add_argument(
        "--locale",
        default="ru_RU",
        help="Locale for date and number formatting (default: ru_RU)",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    
    # Set locale
    try:
        locale.setlocale(locale.LC_ALL, args.locale)
    except locale.Error:
        print(f"Warning: Locale '{args.locale}' not available. Using default.", file=sys.stderr)
    
    # Set up logging (quiet takes precedence over verbose)
    import logging
    if args.quiet:
        logging.basicConfig(level=logging.ERROR, format='%(levelname)s: %(message)s')
    elif args.verbose:
        logging.basicConfig(level=logging.DEBUG, format='%(levelname)s: %(message)s')
    else:
        logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    # Check if this is a reporting request (new in Stage 8)
    # Consider it a report request if:
    # 1. User explicitly changed output format OR
    # 2. User explicitly changed grouping OR
    # 3. User provided a config file (implying they want categorized report)
    is_report_request = (
        (len(args.output_formats) > 0 and
         (len(args.output_formats) > 1 or any(f != "table" for f in args.output_formats))) or
        args.group_by != "category" or
        args.config is not None
    )

    # New behavior: if only --input is provided (no other analysis/report flags),
    # produce the default table report.
    input_alone = (
        (args.input is not None)
        and not args.debug
        and not args.count
        and not args.uncategorized_top
        and len(args.output_formats) == 0
        and args.group_by == "category"
        and args.config is None
    )
    is_report_request = is_report_request or input_alone
    
    if args.debug or args.count or args.uncategorized_top or is_report_request:
        if not args.input:
            print("Error: --input is required for analysis operations", file=sys.stderr)
            return 1
        
        # Check if input file exists
        from pathlib import Path
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"Error: Input file not found: {args.input}", file=sys.stderr)
            return 1
        
        if not input_path.is_file():
            print(f"Error: Input path is not a file: {args.input}", file=sys.stderr)
            return 1
        
        try:
            # Load all transactions
            transactions = read_csv(args.input, include_pending=not args.exclude_pending)
            count_before = len(transactions)
            
            # Parse date filters
            date_from = None
            date_to = None
            if args.date_from:
                try:
                    date_from = datetime.strptime(args.date_from, "%Y-%m-%d")
                except ValueError:
                    print(f"Error: Invalid date format for --date-from: {args.date_from}", file=sys.stderr)
                    return 1
            
            if args.date_to:
                try:
                    date_to = datetime.strptime(args.date_to, "%Y-%m-%d")
                except ValueError:
                    print(f"Error: Invalid date format for --date-to: {args.date_to}", file=sys.stderr)
                    return 1
            
            # Validate date range
            if date_from and date_to and date_from > date_to:
                print(f"Error: --date-from ({args.date_from}) cannot be after --date-to ({args.date_to})", file=sys.stderr)
                return 1
            
            # Apply filters
            transactions = filter_by_date(transactions, date_from, date_to)
            transactions = filter_by_purpose(transactions, args.purpose_include, args.purpose_exclude)
            transactions = filter_by_currency(transactions, args.currency, args.amount_source)
            
            count_after = len(transactions)
            
            # Warn if no transactions after filtering
            if count_after == 0 and count_before > 0:
                import logging
                logging.warning(f"No transactions remaining after filtering (started with {count_before})")
            
            if args.count:
                print(f"Transactions before filtering: {count_before}")
                print(f"Transactions after filtering: {count_after}")
                if count_before > 0:
                    print(f"Filtered out: {count_before - count_after} ({100 * (count_before - count_after) / count_before:.1f}%)")
            
            if args.debug:
                # Show first 5 transactions after filtering
                display_transactions = transactions[:5]
                print(f"\nFirst {len(display_transactions)} transactions after filtering (using {args.amount_source} amounts):")
                for i, trans in enumerate(display_transactions, 1):
                    if args.amount_source == "operation":
                        expense = trans.expense_amount_operation
                        income = trans.income_amount_operation
                        currency = trans.operation_currency
                    else:  # account
                        expense = trans.expense_amount_account
                        income = trans.income_amount_account
                        currency = trans.account_currency
                    amount_str = f"Expense: {expense}" if expense else f"Income: {income}" if income else "No amount"
                    print(f"{i}. {trans.operation_date}: {trans.purpose} - {amount_str} ({currency})")

            if args.uncategorized_top:
                # Load rules if provided; otherwise no rules (everything uncategorized)
                rules = []
                if args.config:
                    try:
                        rules = load_rules(args.config)
                    except Exception as e:
                        print(f"Warning: Failed to load rules from {args.config}: {e}. Proceeding without rules.", file=sys.stderr)
                        rules = []

                results = get_uncategorized_purposes(
                    transactions,
                    rules,
                    top_n=max(0, int(args.uncategorized_top)),
                    amount_source=args.amount_source,
                    case_insensitive=args.categories_ci,
                )
                if results:
                    print("\nTop uncategorized purposes:")
                    for purpose, total in results:
                        print(f"- {purpose}: {total}")
                else:
                    print("\nNo uncategorized expenses found.")
            
            # Stage 8: Generate reports
            if is_report_request:
                # Load rules if provided
                rules = []
                if args.config:
                    # Check if config file exists
                    config_path = Path(args.config)
                    if not config_path.exists():
                        print(f"Error: Config file not found: {args.config}", file=sys.stderr)
                        return 1
                    
                    try:
                        rules = load_rules(args.config)
                        if not args.quiet:
                            print(f"Loaded {len(rules)} category rules from {args.config}", file=sys.stderr)
                    except ValueError as e:
                        # ValueError indicates invalid config format (e.g., negative goal)
                        print(f"Error: Invalid config file {args.config}: {e}", file=sys.stderr)
                        return 1
                    except Exception as e:
                        print(f"Error: Failed to load rules from {args.config}: {e}", file=sys.stderr)
                        return 1
                
                # Categorize transactions
                for txn in transactions:
                    txn.category = categorize_transaction(
                        txn,
                        rules,
                        case_insensitive=args.categories_ci
                    )

                # Collect transactions by category for detailed output
                transactions_by_category = {}
                for txn in transactions:
                    category = txn.category
                    if category not in transactions_by_category:
                        transactions_by_category[category] = []
                    transactions_by_category[category].append(txn)

                # Parse date filters for period calculation
                date_from_obj = None
                date_to_obj = None
                if date_from:
                    date_from_obj = date_from.date()
                if date_to:
                    date_to_obj = date_to.date()
                
                # Calculate period days
                period_days = calculate_period_days(transactions, date_from_obj, date_to_obj)
                
                # Build aggregates based on group_by
                aggregates = {}
                
                if args.group_by in ('category', 'both'):
                    by_category = aggregate_by_category(
                        transactions,
                        rules,
                        period_days,
                        amount_source=args.amount_source,
                        date_from=date_from_obj,
                        date_to=date_to_obj
                    )
                    aggregates['by_category'] = by_category
                
                if args.group_by in ('date', 'both'):
                    by_date = aggregate_by_date(
                        transactions,
                        amount_source=args.amount_source
                    )
                    aggregates['by_date'] = by_date
                
                # Calculate totals
                total_sum = Decimal(0)
                total_count = 0
                
                from .aggregates import get_expense_amount
                for txn in transactions:
                    expense = get_expense_amount(txn, args.amount_source)
                    if expense is not None:
                        total_sum += expense
                    total_count += 1
                
                aggregates['total_sum'] = total_sum
                aggregates['total_count'] = total_count
                
                # Collect unassigned purposes
                unassigned = collect_unassigned_purposes(
                    transactions,
                    amount_source=args.amount_source,
                    top_n=args.unassigned_top_n
                )
                aggregates['unassigned_purposes'] = unassigned
                
                # Build period info
                # Extract actual dates from transactions if not specified by user
                if date_from_obj is None or date_to_obj is None:
                    # Extract dates from transactions
                    dates = []
                    for txn in transactions:
                        if txn.operation_date is not None:
                            dates.append(txn.operation_date.date())

                    if dates:
                        actual_date_from = min(dates) if date_from_obj is None else date_from_obj
                        actual_date_to = max(dates) if date_to_obj is None else date_to_obj
                    else:
                        actual_date_from = date_from_obj
                        actual_date_to = date_to_obj
                else:
                    actual_date_from = date_from_obj
                    actual_date_to = date_to_obj

                date_from_str = actual_date_from.strftime('%d.%m.%Y') if actual_date_from else 'N/A'
                date_to_str = actual_date_to.strftime('%d.%m.%Y') if actual_date_to else 'N/A'
                period_info = {
                    'date_from': date_from_str,
                    'date_to': date_to_str,
                    'period_days': period_days,
                    'filters': {
                        'purpose_include': args.purpose_include,
                        'purpose_exclude': args.purpose_exclude,
                        'currency': args.currency,
                    }
                }
                
                # Determine currency (from first transaction or default to RUB)
                currency = "RUB"
                if transactions:
                    if args.amount_source == "operation":
                        currency = transactions[0].operation_currency
                    else:
                        currency = transactions[0].account_currency
                
                # Format and output report
                decimal_sep = ',' if args.decimal_separator == 'comma' else '.'
                
                # Show detailed transactions by category if requested
                if args.show_transactions and transactions_by_category:
                    print("\n" + "=" * 80)
                    print("DETAILED TRANSACTIONS BY CATEGORY")
                    print("=" * 80)

                    # Sort categories by total amount
                    from .aggregates import get_expense_amount
                    category_totals = {}
                    for category, txns in transactions_by_category.items():
                        total = sum(get_expense_amount(txn, args.amount_source) for txn in txns)
                        category_totals[category] = total

                    sorted_categories = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)

                    for category, total in sorted_categories:
                        txns = transactions_by_category[category]
                        print(f"\n{category}: {len(txns)} транзакций, Итого: {total:.2f} {currency}")
                        print("-" * 60)

                        # Sort transactions by date ascending (oldest first)
                        sorted_txns = sorted(txns, key=lambda t: t.operation_date)

                        for txn in sorted_txns:
                            expense = get_expense_amount(txn, args.amount_source)
                            date_str = txn.operation_date.strftime("%d.%m.%Y %H:%M") if txn.operation_date else "N/A"
                            print(f"  {date_str} | {expense:>8.2f} {currency} | {txn.purpose}")

                    print("\n" + "=" * 80)

                # Default to table if no output format specified
                output_formats = args.output_formats if args.output_formats else ["table"]

                for output_format in output_formats:
                    if output_format == "table":
                        report = format_table_report(aggregates, period_info, currency, decimal_separator=decimal_sep)
                        print(report)
                    elif output_format == "json":
                        report = format_json_report(aggregates, period_info, currency, decimal_separator=decimal_sep)
                        print(report)
                    elif output_format == "csv":
                        report = format_csv_report(aggregates, period_info, currency, args.csv_mode, decimal_separator=decimal_sep)
                        print(report)
                    
        except FileNotFoundError as e:
            print(f"Error: File not found: {e}", file=sys.stderr)
            return 1
        except PermissionError as e:
            print(f"Error: Permission denied: {e}", file=sys.stderr)
            return 1
        except ValueError as e:
            print(f"Error: Invalid data format: {e}", file=sys.stderr)
            import traceback
            if args.verbose:
                traceback.print_exc()
            return 1
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            import traceback
            if args.verbose:
                traceback.print_exc()
            return 1
    
    # Stage 8: reports implemented
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
