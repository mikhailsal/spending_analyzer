import io
import os
import sys
from pathlib import Path
import pytest
from datetime import datetime
from decimal import Decimal

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.csv_reader import read_csv, head, is_refund_expense, REQUIRED_COLUMNS
from tools.spending_analyzer.spending_analyzer.models import Transaction


def _write_temp_csv(tmp_path: Path, content: str, with_bom: bool = False) -> Path:
    p = tmp_path / "tmp.csv"
    data = content.encode("utf-8")
    if with_bom:
        data = b"\xef\xbb\xbf" + data
    p.write_bytes(data)
    return p


def test_read_csv_reads_rows_and_validates_header_includes_only_completed_by_default(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = (
        '"18.10.2025 19:43";"В обработке <sup>2</sup>";"ZR1";"";"14,32";"RUB";"";"14,32";"RUB";" Дикси";"*0000"\n'
        '"14.10.2025 20:49";"14.10.2025";"";"40 000,00";"";"RUB";"40 000,00";"";"RUB";" Михаил";""\n'
    )
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body)

    # By default, only the completed one should be included
    transactions = read_csv(str(csv_path))
    assert len(transactions) == 1
    assert transactions[0].document_number == ""
    # With include_pending=True, both rows are included
    transactions_all = read_csv(str(csv_path), include_pending=True)
    assert len(transactions_all) == 2
    # Check Transaction objects have correct fields (completed row kept)
    assert transactions[0].operation_date is not None
    assert transactions[0].purpose == "Михаил"
    # Pending row has expense 14.32; with include_pending, both rows are present
    assert any(t.expense_amount_operation == Decimal("14.32") for t in transactions_all)


def test_read_csv_handles_bom(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = (
        '"12.10.2025 08:10";"13.10.2025";"DOC";"";"299,00";"RUB";"";"299,00";"RUB";" Подписка";""\n'
    )
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body, with_bom=True)

    transactions = read_csv(str(csv_path))
    assert len(transactions) == 1
    assert transactions[0].document_number == "DOC"


def test_read_csv_raises_on_missing_required_columns(tmp_path: Path):
    # Remove one required column
    bad_columns = REQUIRED_COLUMNS[:-1]
    header = ";".join(bad_columns)
    body = (
        '"12.10.2025 08:10";"13.10.2025";"DOC";"";"299,00";"RUB";"";"299,00";"RUB";" Подписка"\n'
    )
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body)

    with pytest.raises(ValueError):
        read_csv(str(csv_path))


def test_read_csv_skips_empty_lines(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = (
        '\n'  # empty line
        '"10.10.2025 12:10";"13.10.2025";"ABC";"";"1 293,30";"RUB";"";"1 293,30";"RUB";" Вкусвилл";"*0000"\n'
        '\n'  # empty line
    )
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body)

    transactions = read_csv(str(csv_path))
    assert len(transactions) == 1
    assert transactions[0].document_number == "ABC"


def test_read_csv_parses_dates_and_amounts(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = '"18.10.2025 19:43";"14.10.2025";"ZR1";"";"1 234,56";"RUB";"";"1 234,56";"RUB";" Дикси";"*0000"'
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body)
    
    trans = read_csv(str(csv_path))
    assert len(trans) == 1
    assert trans[0].operation_date == datetime(2025, 10, 18, 19, 43)
    assert trans[0].expense_amount_operation == Decimal("1234.56")

def test_read_csv_skips_invalid_date(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = '"invalid_date";"14.10.2025";"ZR1";"";"14,32";"RUB";"";"14,32";"RUB";" Дикси";"*0000"'
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body)
    
    trans = read_csv(str(csv_path))
    assert len(trans) == 0  # Skipped due to None operation_date

def test_read_csv_handles_malformed_amount(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = '"18.10.2025 19:43";"14.10.2025";"ZR1";"";"abc";"RUB";"";"abc";"RUB";" Дикси";"*0000"'
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body)
    
    trans = read_csv(str(csv_path))
    assert len(trans) == 1
    assert trans[0].expense_amount_operation is None

def test_is_refund_expense_with_decimal():
    trans = Transaction(
        operation_date=datetime.now(),
        completed_date="",
        document_number="",
        income_amount_operation=None,
        expense_amount_operation=Decimal("-123.45"),
        operation_currency="RUB",
        income_amount_account=None,
        expense_amount_account=None,
        account_currency="RUB",
        purpose="",
        card_number="",
    )
    assert is_refund_expense(trans) is True

def test_transaction_validation_raises():
    with pytest.raises(ValueError):
        Transaction(
            operation_date=None,  # Invalid
            completed_date="",
            document_number="",
            income_amount_operation=None,
            expense_amount_operation=None,
            operation_currency="",  # Invalid
            income_amount_account=None,
            expense_amount_account=None,
            account_currency="",
            purpose="",
            card_number="",
        )

def test_integration_read_sample_csv_respects_pending_default():
    from pathlib import Path
    # Path from tests/ to sample/Выписка.csv
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    assert sample_path.exists(), f"Sample file not found: {sample_path}"
    
    # Default: pending excluded; in sample, first two rows are pending
    transactions = read_csv(str(sample_path))
    assert len(transactions) == 9
    
    # With include_pending, all 11 rows
    transactions_all = read_csv(str(sample_path), include_pending=True)
    assert len(transactions_all) == 11  # 9 completed + 2 pending
    
    # Verify a known positive from original sample
    positives = [t for t in transactions if t.expense_amount_operation and t.expense_amount_operation > 0]
    assert len(positives) > 0
    # The 14.32 expense exists among pending; when including pending, it should be present
    assert any(t.expense_amount_operation == Decimal("14.32") for t in transactions_all)
    
    # Verify refunds (negative expenses)
    refunds = [t for t in transactions_all if is_refund_expense(t)]
    assert len(refunds) == 2
    assert any(t.purpose == "Возврат Вкусвилл (отмена покупки)" for t in refunds)
    assert any(abs(t.expense_amount_operation) == Decimal("299.00") for t in refunds)

def test_sample_negative_parsing():
    from pathlib import Path
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    transactions = read_csv(str(sample_path))
    
    # Find the refund rows
    refunds = [t for t in transactions if t.expense_amount_operation and t.expense_amount_operation < 0]
    assert len(refunds) == 2
    
    # Verify parsing: -299,00 -> Decimal('-299.00')
    amounts = [t.expense_amount_operation for t in refunds]
    assert Decimal('-299.00') in amounts
    assert Decimal('-150.00') in amounts
