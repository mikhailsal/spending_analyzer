"""Tests for Stage 4: CLI filter options."""

import os
import sys
import subprocess
from pathlib import Path
import pytest

# Ensure project root is on sys.path for 'spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


def run_cli(*args):
    """Helper to run CLI and capture output."""
    cmd = [
        sys.executable,
        "-m",
        "spending_analyzer",
    ] + list(args)
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(_PROJECT_ROOT),
    )
    return result


def test_cli_help_shows_filter_options():
    """CLI --help should show filter options."""
    result = run_cli("--help")
    assert result.returncode == 0
    output = result.stdout
    
    # Check that filter options are documented
    assert "--date-from" in output
    assert "--date-to" in output
    assert "--purpose-include" in output
    assert "--purpose-exclude" in output
    assert "--currency" in output
    assert "--count" in output


def test_cli_count_with_sample():
    """CLI --count should show transaction counts."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli("--input", str(sample_path), "--count")
    assert result.returncode == 0
    output = result.stdout
    
    # Should show counts
    assert "Transactions before filtering:" in output
    assert "Transactions after filtering:" in output
    # By default, should have 11 total transactions (including pending)
    assert "11" in output


def test_cli_count_with_date_filter():
    """CLI --count with date filter should show filtered counts."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--date-from", "2025-10-15",
        "--date-to", "2025-10-16"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should show counts before and after filtering
    assert "Transactions before filtering: 11" in output
    assert "Transactions after filtering:" in output
    # Should filter to fewer transactions
    assert "Filtered out:" in output


def test_cli_count_with_purpose_filter():
    """CLI --count with purpose filter should show filtered counts."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--purpose-include", "Вкусвилл"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should show counts
    assert "Transactions before filtering: 11" in output
    assert "Transactions after filtering:" in output


def test_cli_count_with_exclude_filter():
    """CLI --count with purpose exclude should show filtered counts."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--purpose-exclude", "Возврат"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should exclude 2 refund transactions
    assert "Transactions before filtering: 11" in output
    assert "Transactions after filtering: 9" in output
    assert "Filtered out: 2" in output


def test_cli_debug_with_filters():
    """CLI --debug should show filtered transactions."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--debug",
        "--purpose-include", "Вкусвилл"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should show filtered transactions with Вкусвилл in name
    assert "Вкусвилл" in output
    assert "transactions after filtering" in output


def test_cli_count_and_debug_together():
    """CLI --count and --debug should work together."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--debug",
        "--date-from", "2025-10-15"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should show both counts and debug info
    assert "Transactions before filtering:" in output
    assert "transactions after filtering" in output


def test_cli_invalid_date_format():
    """CLI should reject invalid date formats."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--date-from", "2025/10/15"  # Wrong format
    )
    assert result.returncode == 1
    assert "Invalid date format" in result.stderr


def test_cli_currency_filter():
    """CLI should support currency filtering."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--currency", "RUB"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # All sample transactions are in RUB, so should have same count
    assert "Transactions after filtering: 11" in output


def test_cli_exclude_pending_with_filters():
    """CLI --exclude-pending should work with other filters."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")

    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--exclude-pending",
        "--purpose-include", "Вкусвилл"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should exclude pending transactions (9 completed total)
    assert "Transactions before filtering: 9" in output


def test_cli_regex_purpose_filter():
    """CLI should support regex in purpose filters."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--purpose-include", "re:(Вкусвилл|Магнит)"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should filter to transactions matching regex
    assert "Transactions after filtering:" in output


def test_cli_combined_filters():
    """CLI should support combining multiple filters."""
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    result = run_cli(
        "--input", str(sample_path),
        "--count",
        "--date-from", "2025-10-10",
        "--date-to", "2025-10-16",
        "--purpose-exclude", "Возврат",
        "--currency", "RUB"
    )
    assert result.returncode == 0
    output = result.stdout
    
    # Should apply all filters
    assert "Transactions before filtering: 11" in output
    assert "Transactions after filtering:" in output


def test_cli_no_input_with_count_fails():
    """CLI --count without --input should fail."""
    result = run_cli("--count")
    assert result.returncode == 1
    assert "--input is required for analysis operations" in result.stderr


def test_cli_no_input_with_filters_succeeds():
    """CLI with filters but no --input/--count should succeed (no-op)."""
    result = run_cli("--date-from", "2025-10-10")
    assert result.returncode == 0

