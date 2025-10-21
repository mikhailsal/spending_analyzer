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
    p = tmp_path / "tmp.csv"
    p.write_text(content, encoding="utf-8")
    return p


def test_cli_debug_respects_include_pending_flag(tmp_path: Path, capsys):
    from tools.spending_analyzer.spending_analyzer.csv_reader import REQUIRED_COLUMNS

    header = ";".join(REQUIRED_COLUMNS)
    # First row pending, second completed
    lines = [
        '"18.10.2025 19:43";"В обработке <sup>2</sup>";"P1";"";"14,32";"RUB";"";"14,32";"RUB";" Дикси";"*0000"',
        '"18.10.2025 19:43";"14.10.2025";"C1";"";"14,32";"RUB";"";"14,32";"RUB";" Магнит";"*0000"',
    ]
    csv_path = _write_temp_csv(tmp_path, header + "\n" + "\n".join(lines) + "\n")

    # Default: pending excluded
    sys.argv = [
        "spending-analyzer",
        "--debug",
        "--input",
        str(csv_path),
    ]
    exit_code = cli.main()
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "First 1 transactions after filtering (using operation amounts):" in captured.out
    assert "Магнит" in captured.out  # Only the completed one shows
    assert "Дикси" not in captured.out  # Pending excluded

    # With --include-pending
    sys.argv = [
        "spending-analyzer",
        "--debug",
        "--input",
        str(csv_path),
        "--include-pending",
    ]
    exit_code = cli.main()
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "First 2 transactions after filtering (using operation amounts):" in captured.out
    assert "Дикси" in captured.out  # Both show now
    assert "Магнит" in captured.out


