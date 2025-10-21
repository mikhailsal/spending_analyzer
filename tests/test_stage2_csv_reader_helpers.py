import sys
from pathlib import Path
import pytest
from decimal import Decimal

# Ensure project root on path for package import
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.csv_reader import (
    head,
    is_negative_amount,
    is_refund_expense,
    REQUIRED_COLUMNS,
)
from tools.spending_analyzer.spending_analyzer.models import Transaction  # For integration


def _write_temp_csv(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "tmp.csv"
    p.write_text(content, encoding="utf-8")
    return p


def test_head_returns_first_n_rows(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    lines = [
        '"18.10.2025 19:43";"14.10.2025";"A";"";"14,32";"RUB";"";"14,32";"RUB";" Дикси";"*0000"',
        '"18.10.2025 15:29";"14.10.2025";"B";"";"204,12";"RUB";"";"204,12";"RUB";" Магнит";"*0000"',
        '"16.10.2025 21:57";"18.10.2025";"C";"";"405,90";"RUB";"";"405,90";"RUB";" Вкусвилл";"*0000"',
    ]
    content = header + "\n" + "\n".join(lines) + "\n"
    csv_path = _write_temp_csv(tmp_path, content)

    transactions = head(str(csv_path), 2)
    assert len(transactions) == 2
    assert transactions[0].document_number == "A"
    assert transactions[1].document_number == "B"


# Update is_negative_amount test for Decimal (but keep str version if needed; assume updated to Decimal)
def test_is_negative_amount():
    assert is_negative_amount(Decimal("-14.32")) is True
    assert is_negative_amount(Decimal("14.32")) is False
    assert is_negative_amount(None) is False


def test_is_refund_expense(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    # Negative expense amount indicates refund
    refund_line = '"10.10.2025 12:10";"13.10.2025";"R1";"";"-1 293,30";"RUB";"";"-1 293,30";"RUB";" Вкусвилл";"*0000"'
    content = header + "\n" + refund_line + "\n"
    csv_path = _write_temp_csv(tmp_path, content)

    rows = head(str(csv_path), 1)
    assert len(rows) == 1
    assert is_refund_expense(rows[0]) is True


def test_head_include_pending_flag(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    lines = [
        '"18.10.2025 19:43";"В обработке <sup>2</sup>";"P1";"";"14,32";"RUB";"";"14,32";"RUB";" Дикси";"*0000"',
        '"18.10.2025 19:43";"14.10.2025";"C1";"";"14,32";"RUB";"";"14,32";"RUB";" Дикси";"*0000"',
    ]
    content = header + "\n" + "\n".join(lines) + "\n"
    csv_path = _write_temp_csv(tmp_path, content)

    # Default excludes pending -> only completed row returned
    rows_default = head(str(csv_path), 5)
    assert len(rows_default) == 1
    assert rows_default[0].document_number == "C1"

    # Include pending -> both rows
    rows_all = head(str(csv_path), 5, include_pending=True)
    assert len(rows_all) == 2

# New tests for subtleties
def test_parse_decimal_handles_whitespace_and_comma():
    # Test parsing with minimal required fields for Transaction
    from tools.spending_analyzer.spending_analyzer.models import Transaction
    row = {
        "Дата операции": "18.10.2025 19:43",
        "Выполнено банком": "14.10.2025",
        "Номер документа": "TEST",
        "Сумма в валюте операции (поступления)": "",
        "Сумма в валюте операции (расходы)": "1 234,56",
        "Валюта операции": "RUB",
        "Сумма в валюте счета (поступления)": "",
        "Сумма в валюте счета (расходы)": "1 234,56",
        "Валюта счета": "RUB",
        "Детали операции (назначение платежа)": "Test",
        "Номер карты": "",
    }
    trans = Transaction.from_dict(row)
    assert trans.expense_amount_operation == Decimal("1234.56")

def test_parse_decimal_skips_invalid():
    from tools.spending_analyzer.spending_analyzer.models import Transaction
    row = {
        "Дата операции": "18.10.2025 19:43",
        "Выполнено банком": "14.10.2025",
        "Номер документа": "TEST",
        "Сумма в валюте операции (поступления)": "",
        "Сумма в валюте операции (расходы)": "abc",
        "Валюта операции": "RUB",
        "Сумма в валюте счета (поступления)": "",
        "Сумма в валюте счета (расходы)": "abc",
        "Валюта счета": "RUB",
        "Детали операции (назначение платежа)": "Test",
        "Номер карты": "",
    }
    trans = Transaction.from_dict(row)
    assert trans.expense_amount_operation is None
