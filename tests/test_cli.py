import sys
import subprocess
from pathlib import Path


def test_help_runs_and_mentions_program_name():
    project_root = Path(__file__).resolve().parents[3]
    cmd = [sys.executable, "-m", "tools.spending_analyzer", "--help"]
    proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert "spending-analyzer" in proc.stdout
