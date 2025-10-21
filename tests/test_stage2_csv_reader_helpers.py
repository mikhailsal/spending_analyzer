import sys
from pathlib import Path
import pytest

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

    rows = head(str(csv_path), 2)
    assert len(rows) == 2
    assert rows[0]["Номер документа"] == "A"
    assert rows[1]["Номер документа"] == "B"


def test_is_negative_amount():
    assert is_negative_amount("-14,32") is True
    assert is_negative_amount(" -1 293,30 ") is True
    assert is_negative_amount("14,32") is False
    assert is_negative_amount("") is False
    assert is_negative_amount(None) is False  # type: ignore[arg-type]


def test_is_refund_expense(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    # Negative expense amount indicates refund
    refund_line = '"10.10.2025 12:10";"13.10.2025";"R1";"";"-1 293,30";"RUB";"";"-1 293,30";"RUB";" Вкусвилл";"*0000"'
    content = header + "\n" + refund_line + "\n"
    csv_path = _write_temp_csv(tmp_path, content)

    rows = head(str(csv_path), 1)
    assert len(rows) == 1
    assert is_refund_expense(rows[0]) is True
