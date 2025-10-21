import argparse
from . import __version__
from .csv_reader import head
from .models import Transaction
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
        "--version",
        action="version",
        version=f"spending-analyzer {__version__}",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.debug:
        if not args.input:
            print("--debug requires --input", file=sys.stderr)
            return 1
        try:
            transactions = head(args.input, 5, include_pending=args.include_pending)
            print(f"First {len(transactions)} transactions (using {args.amount_source} amounts):")
            for i, trans in enumerate(transactions, 1):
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
        except Exception as e:
            print(f"Error reading CSV: {e}", file=sys.stderr)
            return 1
    # Stage 1: no business logic yet. Parsing args is enough.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
