import io
import os
import sys
from pathlib import Path
import pytest

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.csv_reader import read_csv, REQUIRED_COLUMNS


def _write_temp_csv(tmp_path: Path, content: str, with_bom: bool = False) -> Path:
    p = tmp_path / "tmp.csv"
    data = content.encode("utf-8")
    if with_bom:
        data = b"\xef\xbb\xbf" + data
    p.write_bytes(data)
    return p


def test_read_csv_reads_rows_and_validates_header(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = (
        '"18.10.2025 19:43";"В обработке <sup>2</sup>";"ZR1";"";"14,32";"RUB";"";"14,32";"RUB";" Дикси";"*0000"\n'
        '"14.10.2025 20:49";"14.10.2025";"";"40 000,00";"";"RUB";"40 000,00";"";"RUB";" Михаил";""\n'
    )
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body)

    rows = read_csv(str(csv_path))
    assert len(rows) == 2
    # Keys include required columns
    assert set(REQUIRED_COLUMNS).issubset(set(rows[0].keys()))
    # Values are stripped of outer whitespace
    assert rows[0]["Детали операции (назначение платежа)"] == "Дикси"


def test_read_csv_handles_bom(tmp_path: Path):
    header = ";".join(REQUIRED_COLUMNS)
    body = (
        '"12.10.2025 08:10";"13.10.2025";"DOC";"";"299,00";"RUB";"";"299,00";"RUB";" Подписка";""\n'
    )
    csv_path = _write_temp_csv(tmp_path, header + "\n" + body, with_bom=True)

    rows = read_csv(str(csv_path))
    assert len(rows) == 1
    assert rows[0]["Номер документа"] == "DOC"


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

    rows = read_csv(str(csv_path))
    assert len(rows) == 1
    assert rows[0]["Номер документа"] == "ABC"
