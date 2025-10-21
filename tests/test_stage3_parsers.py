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


@pytest.mark.parametrize(
    "s, expected",
    [
        ("01.01.2025 00:00", datetime(2025, 1, 1, 0, 0)),
        ("18.10.2025 19:43", datetime(2025, 10, 18, 19, 43)),
        (" 12.11.2025 08:09 ", datetime(2025, 11, 12, 8, 9)),
    ],
)
def test_parse_date_ok(s, expected):
    assert parse_date(s) == expected


@pytest.mark.parametrize("bad", ["", "  ", None, "2025-01-01 00:00", "32.01.2025 12:00"])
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
    ],
)
def test_parse_amount_ok(s, expected):
    assert parse_amount(s) == expected


@pytest.mark.parametrize("bad", ["", "  ", None, "abc", "1 23a,45"])
def test_parse_amount_bad(bad):
    with pytest.raises(Exception):
        parse_amount(bad)  # type: ignore[arg-type]


