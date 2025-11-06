"""Integration tests for Stage 8: CLI with report generation."""

import os
import sys
import json
import subprocess
from pathlib import Path

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


def run_cli(*args) -> subprocess.CompletedProcess:
    """Run the CLI and return the result."""
    cmd = [
        sys.executable,
        "-m",
        "tools.spending_analyzer"
    ] + list(args)
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(_PROJECT_ROOT)
    )
    return result


def test_cli_table_output_with_config():
    """Test CLI generates table report when config is provided."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Check for key report elements
    assert "EXPENSE ANALYSIS REPORT" in output
    assert "EXPENSES BY CATEGORY" in output
    assert "SUMMARY" in output
    assert "Total expenses:" in output
    assert "₽" in output  # Currency symbol
    assert "Продукты" in output or "Такси" in output or "Транспорт" in output


def test_cli_json_output():
    """Test CLI generates valid JSON output."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--output", "json",
        "--quiet"
    )
    
    assert result.returncode == 0
    
    # Parse JSON
    data = json.loads(result.stdout)
    
    # Verify structure
    assert "period" in data
    assert "currency" in data
    assert "summary" in data
    assert "by_category" in data
    assert data["currency"] == "RUB"
    assert isinstance(data["summary"]["total_sum"], (int, float))
    assert data["summary"]["total_count"] > 0


def test_cli_csv_output():
    """Test CLI generates CSV output."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--output", "csv",
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Check CSV structure
    lines = output.strip().split('\n')
    assert len(lines) > 1  # At least header + one row
    
    # Check header
    header = lines[0]
    assert "Category" in header
    assert "Sum" in header
    assert "Goal per day" in header


def test_cli_group_by_both():
    """Test CLI with group-by both shows categories and dates."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--group-by", "both",
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Should have both sections
    assert "EXPENSES BY CATEGORY" in output
    assert "EXPENSES BY DATE" in output


def test_cli_date_filtering_in_report():
    """Test CLI with date filtering generates correct period info."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--date-from", "2025-10-12",
        "--date-to", "2025-10-16",
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Check period is shown correctly
    assert "Period: 12.10.2025 to 16.10.2025 (5 days)" in output


def test_cli_unassigned_purposes_shown():
    """Test CLI shows unassigned purposes in table report."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Should have unassigned section
    assert "UNASSIGNED PURPOSES" in output


def test_cli_verbose_mode():
    """Test CLI verbose mode shows additional logging."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--verbose"
    )
    
    # Verbose mode should show loading messages in stderr
    assert "Loaded" in result.stderr and "category rules" in result.stderr


def test_cli_without_config_generates_report():
    """Test CLI without config still generates basic report (everything in 'Other')."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    
    result = run_cli(
        "--input", sample_csv,
        "--output", "json",
        "--quiet"
    )
    
    assert result.returncode == 0
    
    # Should still generate JSON
    data = json.loads(result.stdout)
    assert "by_category" in data
    # Without config, everything should be in "Other" category
    assert "Other" in data["by_category"]


def test_cli_decimal_separator_dot():
    """Test CLI with --decimal-separator dot."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--decimal-separator", "dot",
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Check for dot in numbers (but since table has ₽, check for . in amounts)
    assert "." in output and "₽" in output


def test_cli_multiple_outputs():
    """Test CLI with multiple --output flags."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--output", "table",
        "--output", "json",
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Check for both report types in output
    assert "EXPENSE ANALYSIS REPORT" in output
    assert "{" in output


def test_cli_unassigned_top_n():
    """Test CLI with --unassigned-top-n."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--unassigned-top-n", "3",
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Find unassigned section
    lines = output.split('\n')
    unassigned_start = next((i for i, line in enumerate(lines) if 'UNASSIGNED PURPOSES' in line), None)
    if unassigned_start is not None:
        unassigned_count = sum(1 for line in lines[unassigned_start+3:] if line.strip() and not line.startswith('—') and not line.startswith('...') and len(line.split()) > 1)
        assert unassigned_count <= 3


def test_cli_locale_en_us():
    """Test CLI with --locale en_US."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")
    
    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--locale", "en_US",
        "--date-from", "2025-10-12",
        "--date-to", "2025-10-16",
        "--quiet"
    )
    
    assert result.returncode == 0
    output = result.stdout
    
    # Check period shown
    assert "Period:" in output


def test_cli_shows_actual_period_dates_when_no_limits():
    """Test that CLI shows actual dates from transactions when date limits are not specified."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")

    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--quiet"
    )

    assert result.returncode == 0
    output = result.stdout

    # Should show actual dates from transactions, not "N/A to N/A"
    assert "Period:" in output
    assert "N/A to N/A" not in output

    # Should contain date pattern like dd.mm.yyyy to dd.mm.yyyy
    import re
    date_pattern = r'\d{2}\.\d{2}\.\d{4} to \d{2}\.\d{2}\.\d{4}'
    assert re.search(date_pattern, output), "Should contain actual date range in format dd.mm.yyyy to dd.mm.yyyy"


def test_cli_shows_explicit_period_dates_when_limits_specified():
    """Test that CLI shows explicit dates when date limits are specified."""
    sample_csv = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "sample" / "Выписка.csv")
    config_file = str(_PROJECT_ROOT / "tools" / "spending_analyzer" / "categories.rules")

    result = run_cli(
        "--input", sample_csv,
        "--config", config_file,
        "--date-from", "2025-10-12",
        "--date-to", "2025-10-16",
        "--quiet"
    )

    assert result.returncode == 0
    output = result.stdout

    # Should show the explicit dates
    assert "12.10.2025 to 16.10.2025" in output


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])

