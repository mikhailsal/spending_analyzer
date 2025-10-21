import argparse
from datetime import datetime
from . import __version__
from .csv_reader import head, read_csv
from .models import Transaction
from .categorizer import load_rules, get_uncategorized_purposes
from .filters import filter_by_date, filter_by_purpose, filter_by_currency
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="spending-analyzer",
        description=(
            "Analyze bank statement CSVs, categorize expenses, and compute summary reports."
        ),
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
        "--include-pending",
        action="store_true",
        help="Include operations that are not yet completed by bank (e.g., 'В обработке')",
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
        "--version",
        action="version",
        version=f"spending-analyzer {__version__}",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    
    if args.debug or args.count or args.uncategorized_top:
        if not args.input:
            print("--debug, --count and --uncategorized-top require --input", file=sys.stderr)
            return 1
        
        try:
            # Load all transactions
            transactions = read_csv(args.input, include_pending=args.include_pending)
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
            
            # Apply filters
            transactions = filter_by_date(transactions, date_from, date_to)
            transactions = filter_by_purpose(transactions, args.purpose_include, args.purpose_exclude)
            transactions = filter_by_currency(transactions, args.currency, args.amount_source)
            
            count_after = len(transactions)
            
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
                    
        except Exception as e:
            print(f"Error reading CSV: {e}", file=sys.stderr)
            return 1
    
    # Stage 4: filters implemented
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
