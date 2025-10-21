import sys
from pathlib import Path
import pytest
from decimal import Decimal
from datetime import datetime

_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.parsers import parse_date, parse_amount
from tools.spending_analyzer.spending_analyzer.models import Transaction


@pytest.mark.parametrize(
    "s, expected",
    [
        ("01.01.2025 00:00", datetime(2025, 1, 1, 0, 0)),
        ("18.10.2025 19:43", datetime(2025, 10, 18, 19, 43)),
        (" 12.11.2025 08:09 ", datetime(2025, 11, 12, 8, 9)),
        ("29.02.2024 23:59", datetime(2024, 2, 29, 23, 59)),  # Leap year
        ("01.03.2025 00:01", datetime(2025, 3, 1, 0, 1)),  # Post-leap
        ("31.12.2025 23:59", datetime(2025, 12, 31, 23, 59)),  # Year end
    ],
)
def test_parse_date_ok(s, expected):
    assert parse_date(s) == expected


@pytest.mark.parametrize("bad", ["", "  ", None, "2025-01-01 00:00", "32.01.2025 12:00", "01.01.2025 00:00:00", "29.02.2023 12:00", "00.01.2025 00:00", "01.00.2025 00:00", "01.01.2025 24:00"])
def test_parse_date_bad(bad):
    with pytest.raises(Exception):
        parse_date(bad)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "s, expected",
    [
        ("0,00", Decimal("0.00")),
        ("14,32", Decimal("14.32")),
        ("1 234,56", Decimal("1234.56")),
        ("-299,00", Decimal("-299.00")),
        ("  2 000,5 ", Decimal("2000.5")),
        ("999 999 999,99", Decimal("999999999.99")),  # Large number
        ("-1 000 000 000,12345", Decimal("-1000000000.12345")),  # Large negative with decimals
        ("0,000001", Decimal("0.000001")),  # Many decimals
    ],
)
def test_parse_amount_ok(s, expected):
    assert parse_amount(s) == expected


@pytest.mark.parametrize("bad", ["", "  ", None, "abc", "1 23a,45", "1,234.56", "-1a,00"])
def test_parse_amount_bad(bad):
    with pytest.raises(Exception):
        parse_amount(bad)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "row, source, expected_expense",
    [
        ({"Сумма в валюте операции (расходы)": "1 234,56"}, "operation", Decimal("1234.56")),
        ({"Сумма в валюте счета (расходы)": "2 345,67"}, "account", Decimal("2345.67")),
        ({"Сумма в валюте операции (расходы)": "invalid"}, "operation", None),
    ]
)
def test_transaction_parsing_with_source(row, source, expected_expense):
    # Minimal row for testing
    row["Дата операции"] = "01.01.2025 00:00"
    row["Валюта операции"] = "RUB"
    trans = Transaction.from_dict(row)
    if source == "operation":
        assert trans.expense_amount_operation == expected_expense
    else:
        assert trans.expense_amount_account == expected_expense


