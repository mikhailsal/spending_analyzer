import sys
import subprocess
from pathlib import Path


def test_help_runs_and_mentions_program_name():
    project_root = Path(__file__).resolve().parents[3]
    cmd = [sys.executable, "-m", "tools.spending_analyzer", "--help"]
    proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert "spending-analyzer" in proc.stdout


def test_help_mentions_amount_source():
    project_root = Path(__file__).resolve().parents[3]
    cmd = [sys.executable, "-m", "tools.spending_analyzer", "--help"]
    proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert "--amount-source" in proc.stdout
    assert "operation" in proc.stdout and "account" in proc.stdout


def test_help_mentions_show_transactions():
    """Test that --help mentions show-transactions option."""
    project_root = Path(__file__).resolve().parents[3]
    cmd = [sys.executable, "-m", "tools.spending_analyzer", "--help"]
    proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert "--show-transactions" in proc.stdout
    assert "detailed transactions" in proc.stdout
