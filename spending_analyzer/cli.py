import argparse
from . import __version__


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
        "--version",
        action="version",
        version=f"spending-analyzer {__version__}",
    )
    return parser


def main() -> int:
    parser = build_parser()
    parser.parse_args()
    # Stage 1: no business logic yet. Parsing args is enough.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
