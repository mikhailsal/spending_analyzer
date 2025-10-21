import sys
from pathlib import Path
import pytest

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer import cli


def _write_temp_csv(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "tmp_amount_source.csv"
    p.write_text(content, encoding="utf-8")
    return p


def test_cli_debug_amount_source_account(tmp_path: Path, capsys):
    from tools.spending_analyzer.spending_analyzer.csv_reader import REQUIRED_COLUMNS

    header = ";".join(REQUIRED_COLUMNS)
    # One row with distinct operation vs account amounts and currencies
    line = (
        '"01.01.2025 00:00";"01.01.2025";"DOC1";"";"1 234,56";"RUB";"";"2 345,67";"USD";" Тестовая покупка";"*0000"'
    )
    csv_path = _write_temp_csv(tmp_path, header + "\n" + line + "\n")

    # operation source (default)
    sys.argv = [
        "spending-analyzer",
        "--debug",
        "--input",
        str(csv_path),
    ]
    exit_code = cli.main()
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "First 1 transactions after filtering (using operation amounts):" in out
    # Should show RUB and the operation expense value 1234.56
    assert "RUB" in out
    assert "1234.56" in out
    # Should not show the account currency here
    assert "USD" not in out

    # account source
    sys.argv = [
        "spending-analyzer",
        "--debug",
        "--input",
        str(csv_path),
        "--amount-source",
        "account",
    ]
    exit_code = cli.main()
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "First 1 transactions after filtering (using account amounts):" in out
    # Should show USD and the account expense value 2345.67
    assert "USD" in out
    assert "2345.67" in out
    # Should not show the operation currency here
    assert "RUB" not in out
