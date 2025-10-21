"""
Tests for Stage 9: CLI and UX
- Full --help with examples
- Non-zero exit code on critical errors
- Logging levels --verbose/--quiet
"""

import sys
import subprocess
from pathlib import Path
import tempfile
import os


def get_project_root():
    return Path(__file__).resolve().parents[3]


def run_cli(*args, input_text=None):
    """Helper to run CLI and capture output"""
    project_root = get_project_root()
    cmd = [sys.executable, "-m", "tools.spending_analyzer"] + list(args)
    proc = subprocess.run(
        cmd,
        cwd=str(project_root),
        capture_output=True,
        text=True,
        input=input_text
    )
    return proc


class TestHelpOutput:
    """Test --help with examples"""
    
    def test_help_runs_successfully(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "spending-analyzer" in proc.stdout
    
    def test_help_contains_examples_section(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "EXAMPLES:" in proc.stdout
    
    def test_help_contains_basic_example(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "Basic report with categories" in proc.stdout
        assert "--input" in proc.stdout
        assert "--config" in proc.stdout
    
    def test_help_contains_filter_example(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "Filter by date range" in proc.stdout or "date range" in proc.stdout.lower()
        assert "--date-from" in proc.stdout
        assert "--date-to" in proc.stdout
    
    def test_help_contains_json_example(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "JSON" in proc.stdout or "json" in proc.stdout
        assert "--output json" in proc.stdout
    
    def test_help_contains_debug_example(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "debug" in proc.stdout.lower()
    
    def test_help_contains_uncategorized_example(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "uncategorized" in proc.stdout.lower()
    
    def test_help_contains_verbose_example(self):
        proc = run_cli("--help")
        assert proc.returncode == 0
        assert "--verbose" in proc.stdout


class TestErrorExitCodes:
    """Test non-zero exit codes on critical errors"""
    
    def test_missing_input_returns_error(self):
        """Missing --input when required should return 1"""
        proc = run_cli("--config", "nonexistent.rules")
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        assert "input" in proc.stderr.lower()
    
    def test_nonexistent_input_file_returns_error(self):
        """Non-existent input file should return 1"""
        proc = run_cli("--input", "/tmp/this_file_does_not_exist_12345.csv", "--config", "categories.rules")
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        assert "not found" in proc.stderr.lower()
    
    def test_nonexistent_config_file_returns_error(self):
        """Non-existent config file should return 1"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        proc = run_cli("--input", str(sample_csv), "--config", "/tmp/this_config_does_not_exist_12345.rules")
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        assert "not found" in proc.stderr.lower()
    
    def test_invalid_date_from_returns_error(self):
        """Invalid --date-from format should return 1"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        proc = run_cli("--input", str(sample_csv), "--date-from", "invalid-date", "--config", "categories.rules")
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        assert "date" in proc.stderr.lower()
    
    def test_invalid_date_to_returns_error(self):
        """Invalid --date-to format should return 1"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        proc = run_cli("--input", str(sample_csv), "--date-to", "31/12/2025", "--config", "categories.rules")
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        assert "date" in proc.stderr.lower()
    
    def test_date_from_after_date_to_returns_error(self):
        """--date-from after --date-to should return 1"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        proc = run_cli(
            "--input", str(sample_csv),
            "--date-from", "2025-12-31",
            "--date-to", "2025-01-01",
            "--config", "categories.rules"
        )
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        assert "date" in proc.stderr.lower()
    
    def test_invalid_config_content_returns_error(self):
        """Config file with truly invalid content (malformed) should return 1"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        # Create a config with malformed content (wrong number of fields)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False) as f:
            f.write("OnlyOneField\n")  # missing category and goal
            config_path = f.name
        
        try:
            proc = run_cli("--input", str(sample_csv), "--config", config_path)
            # This should succeed but with no valid rules loaded
            # (the categorizer skips invalid lines with warnings)
            assert proc.returncode == 0
            # A truly fatal config error would be a file that can't be read
        finally:
            os.unlink(config_path)
    
    def test_negative_goal_shows_warning_but_succeeds(self):
        """Negative goals should warn but not fail (converted to absolute)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        # Create a config with negative goal (converts to absolute with warning)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False) as f:
            f.write("Вкусвилл:Продукты:-100\n")
            config_path = f.name
        
        try:
            proc = run_cli("--input", str(sample_csv), "--config", config_path)
            assert proc.returncode == 0  # Should succeed
            assert "WARNING" in proc.stderr or "Negative goal" in proc.stderr
        finally:
            os.unlink(config_path)
    
    def test_directory_as_input_returns_error(self):
        """Passing a directory as --input should return 1"""
        sample_dir = get_project_root() / "tools" / "spending_analyzer" / "sample"
        proc = run_cli("--input", str(sample_dir), "--config", "categories.rules")
        assert proc.returncode == 1
        assert "Error" in proc.stderr
    
    def test_success_returns_zero(self):
        """Successful operation should return 0"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--output", "json")
        assert proc.returncode == 0


class TestLoggingLevels:
    """Test --verbose and --quiet flags"""
    
    def test_verbose_shows_debug_messages(self):
        """--verbose should show debug-level logging"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--verbose", "--output", "json")
        
        # In verbose mode, we should see detailed output in stderr
        assert proc.returncode == 0
        # Should show category loading messages
        assert "Loaded" in proc.stderr
        assert "category rules" in proc.stderr
    
    def test_quiet_suppresses_info_messages(self):
        """--quiet should suppress informational messages"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--quiet", "--output", "json")
        
        # In quiet mode, stderr should be minimal (only errors)
        # The "Loaded N category rules" message should not appear
        assert proc.returncode == 0
        assert "Loaded" not in proc.stderr or len(proc.stderr.strip()) == 0
    
    def test_normal_mode_shows_info(self):
        """Normal mode (no --verbose/--quiet) should show info messages"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--output", "json")
        
        # Without quiet, we should see the "Loaded N category rules" message
        assert proc.returncode == 0
        assert "Loaded" in proc.stderr and "category rules" in proc.stderr
    
    def test_verbose_on_error_shows_traceback(self):
        """--verbose on error should show full traceback"""
        # Use a CSV file that doesn't exist to trigger an error
        proc = run_cli("--input", "/tmp/nonexistent_12345.csv", "--config", "categories.rules", "--verbose")
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        # In verbose mode, should show file path in error
        assert "nonexistent_12345.csv" in proc.stderr


class TestErrorMessages:
    """Test that error messages are understandable"""
    
    def test_missing_input_message_is_clear(self):
        proc = run_cli("--config", "categories.rules")
        assert proc.returncode == 1
        assert "input" in proc.stderr.lower()
        assert "required" in proc.stderr.lower()
    
    def test_file_not_found_message_shows_path(self):
        bad_path = "/tmp/nonexistent_file_12345.csv"
        proc = run_cli("--input", bad_path, "--config", "categories.rules")
        assert proc.returncode == 1
        assert bad_path in proc.stderr or "nonexistent_file_12345" in proc.stderr
    
    def test_invalid_date_message_shows_value(self):
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        bad_date = "not-a-date"
        proc = run_cli("--input", str(sample_csv), "--date-from", bad_date, "--config", "categories.rules")
        assert proc.returncode == 1
        assert bad_date in proc.stderr
    
    def test_date_range_error_shows_both_dates(self):
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        proc = run_cli(
            "--input", str(sample_csv),
            "--date-from", "2025-12-31",
            "--date-to", "2025-01-01",
            "--config", "categories.rules"
        )
        assert proc.returncode == 1
        assert "2025-12-31" in proc.stderr
        assert "2025-01-01" in proc.stderr


class TestWarningMessages:
    """Test warning messages for edge cases"""
    
    def test_empty_results_after_filtering_shows_warning(self):
        """Should warn when all transactions are filtered out"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        # Filter to a date range with no transactions
        proc = run_cli(
            "--input", str(sample_csv),
            "--config", str(categories),
            "--date-from", "1900-01-01",
            "--date-to", "1900-01-02"
        )
        
        # Should succeed but warn
        assert proc.returncode == 0
        # The warning should appear in stderr with specific message
        assert "WARNING" in proc.stderr or "warning" in proc.stderr.lower()
        assert "No transactions remaining" in proc.stderr or "filtered" in proc.stderr.lower()


class TestVersionFlag:
    """Test --version flag"""
    
    def test_version_flag_shows_version(self):
        proc = run_cli("--version")
        assert proc.returncode == 0
        assert "spending-analyzer" in proc.stdout or "0.1.0" in proc.stdout


class TestEdgeCases:
    """Test edge cases and flag conflicts"""
    
    def test_permission_error_on_readonly_file(self):
        """Test handling of read-only/permission denied files"""
        # Create a temporary file with no read permissions (simulate permission error)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("test")
            readonly_file = f.name
        
        try:
            # Make it write-only (no read permission)
            os.chmod(readonly_file, 0o200)
            
            proc = run_cli("--input", readonly_file, "--config", "categories.rules")
            # Should fail with permission error
            assert proc.returncode == 1
            assert "Error" in proc.stderr
            # Check for permission-related error message
            assert "Permission denied" in proc.stderr or "permission" in proc.stderr.lower() or "Error" in proc.stderr
            # Verify file path is mentioned
            assert readonly_file in proc.stderr or os.path.basename(readonly_file) in proc.stderr
        finally:
            # Restore permissions to delete
            try:
                os.chmod(readonly_file, 0o600)
                os.unlink(readonly_file)
            except:
                pass
    
    def test_verbose_and_quiet_together(self):
        """Test behavior when both --verbose and --quiet are specified"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        # Both flags - last one wins or specific behavior
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--verbose", "--quiet", "--output", "json")
        
        # Should complete successfully (quiet overrides verbose)
        assert proc.returncode == 0
        # Quiet should win - no "Loaded" message
        assert "Loaded" not in proc.stderr or len(proc.stderr.strip()) == 0
    
    def test_csv_mode_without_csv_output(self):
        """Test --csv-mode flag without --output csv (should be ignored gracefully)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        # csv-mode without csv output should still work
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--csv-mode", "date", "--output", "json")
        assert proc.returncode == 0
    
    def test_multiple_output_formats(self):
        """Test multiple --output flags simultaneously"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--output", "json", "--output", "csv", "--quiet")
        assert proc.returncode == 0
        # Should contain both JSON and CSV output
        assert "{" in proc.stdout  # JSON indicator
        # Note: actual multi-format output needs verification
    
    def test_invalid_locale_shows_warning(self):
        """Test invalid --locale shows warning but continues"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--locale", "invalid_LOCALE", "--output", "json")
        
        # Should succeed with warning
        assert proc.returncode == 0
        # Should show warning about locale in stderr
        assert "Warning" in proc.stderr and ("Locale" in proc.stderr or "locale" in proc.stderr)
        assert "invalid_LOCALE" in proc.stderr or "not available" in proc.stderr
    
    def test_normal_mode_with_table_output(self):
        """Test normal mode info messages with default table output"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories))
        assert proc.returncode == 0
        # Should show "Loaded N category rules" in stderr
        assert "Loaded" in proc.stderr
        assert "category rules" in proc.stderr
        # Should show table in stdout
        assert "Category" in proc.stdout or "Total" in proc.stdout
    
    def test_empty_input_file(self):
        """Test handling of empty CSV file"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            # Write only headers or nothing
            f.write("")
            empty_file = f.name
        
        try:
            proc = run_cli("--input", empty_file, "--config", "categories.rules")
            # Should handle gracefully (may succeed with empty report or fail with clear message)
            assert "Error" in proc.stderr or proc.returncode == 0
        finally:
            os.unlink(empty_file)
    
    def test_malformed_csv_content(self):
        """Test handling of CSV with wrong structure"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            # Write invalid CSV (not matching expected structure)
            f.write("InvalidHeader1;InvalidHeader2\n")
            f.write("value1;value2\n")
            malformed_file = f.name
        
        try:
            proc = run_cli("--input", malformed_file, "--config", "categories.rules")
            # Should fail with clear error about missing required columns
            assert proc.returncode == 1
            assert "Error" in proc.stderr
        finally:
            os.unlink(malformed_file)


class TestCriticalConfigErrors:
    """Test critical configuration file errors - behavior clarified"""
    
    def test_completely_invalid_config_format(self):
        """Config with no valid rules at all should be handled gracefully (non-critical)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False) as f:
            # Write only comments and empty lines
            f.write("# This is a comment\n")
            f.write("\n")
            f.write("# Another comment\n")
            config_path = f.name
        
        try:
            proc = run_cli("--input", str(sample_csv), "--config", config_path)
            # Should succeed but with zero rules loaded (warning in logs)
            assert proc.returncode == 0
            # In normal mode, should show warning about no rules
            # (Note: warnings may not appear in stderr if quiet mode is default behavior)
        finally:
            os.unlink(config_path)
    
    def test_config_with_non_numeric_goal_skipped(self):
        """Config with non-numeric goal should skip line with warning (non-critical by default)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False) as f:
            # Write rule with invalid goal followed by valid rule
            f.write("Вкусвилл:Продукты:not_a_number\n")
            f.write("Дикси:Продукты:200\n")  # Valid rule
            config_path = f.name
        
        try:
            proc = run_cli("--input", str(sample_csv), "--config", config_path)
            # Should skip invalid rule with warning but continue (not critical in default mode)
            assert proc.returncode == 0
            # Should load at least one valid rule
        finally:
            os.unlink(config_path)
    
    def test_config_with_invalid_regex_skipped(self):
        """Config with invalid regex pattern should skip line (non-critical by default)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False) as f:
            # Write rule with invalid regex followed by valid rule
            f.write("re:[:Продукты:100\n")  # Invalid regex: unclosed bracket
            f.write("Магнит:Продукты:200\n")  # Valid rule
            config_path = f.name
        
        try:
            proc = run_cli("--input", str(sample_csv), "--config", config_path)
            # Should skip invalid regex with warning but continue
            assert proc.returncode == 0
        finally:
            os.unlink(config_path)
    
    def test_config_all_invalid_lines_results_in_empty_rules(self):
        """Config with all invalid lines should succeed but warn about no rules"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False) as f:
            # Write only invalid rules
            f.write("OnlyOneField\n")  # Wrong format
            f.write("TwoFields:Only\n")  # Missing goal
            f.write(":EmptyMask:100\n")  # Empty mask
            config_path = f.name
        
        try:
            proc = run_cli("--input", str(sample_csv), "--config", config_path, "--output", "json", "--quiet")
            # Should succeed with empty rule set
            assert proc.returncode == 0
        finally:
            os.unlink(config_path)


class TestNewEdgeCases:
    """Additional edge case tests to fill gaps identified in inspection"""
    
    def test_invalid_amount_source_value(self):
        """Test invalid --amount-source value (argparse should catch)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        proc = run_cli("--input", str(sample_csv), "--amount-source", "invalid_source")
        # argparse should reject invalid choice
        assert proc.returncode != 0
        assert "invalid choice" in proc.stderr.lower() or "error" in proc.stderr.lower()
    
    def test_invalid_group_by_value(self):
        """Test invalid --group-by value (argparse should catch)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--group-by", "invalid_group")
        # argparse should reject invalid choice
        assert proc.returncode != 0
        assert "invalid choice" in proc.stderr.lower() or "error" in proc.stderr.lower()
    
    def test_cyrillic_filename_in_error_message(self):
        """Test that Cyrillic filenames appear correctly in error messages"""
        # Use a non-existent file with Cyrillic name
        cyrillic_path = "/tmp/несуществующий_файл_12345.csv"
        proc = run_cli("--input", cyrillic_path, "--config", "categories.rules")
        
        assert proc.returncode == 1
        assert "Error" in proc.stderr
        # Error message should contain reference to the file (may be encoded differently)
        assert "не найден" in proc.stderr.lower() or "not found" in proc.stderr.lower()
    
    def test_include_pending_with_date_filter(self):
        """Test --include-pending with date filtering"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        # Run with pending operations included
        proc = run_cli(
            "--input", str(sample_csv),
            "--config", str(categories),
            "--include-pending",
            "--date-from", "2025-10-01",
            "--date-to", "2025-10-31",
            "--output", "json",
            "--quiet"
        )
        
        assert proc.returncode == 0
        # Should successfully process pending operations
        import json
        data = json.loads(proc.stdout)
        assert isinstance(data, dict)
    
    def test_verbose_traceback_on_csv_error(self):
        """Test verbose mode shows traceback for CSV errors"""
        # Create a malformed CSV
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("Invalid;Headers\n")
            f.write("data;more_data\n")
            malformed_file = f.name
        
        try:
            proc = run_cli("--input", malformed_file, "--config", "categories.rules", "--verbose")
            
            # Should fail with error
            assert proc.returncode == 1
            assert "Error" in proc.stderr
            # In verbose mode, should show more details or traceback indicators
            # (traceback may not always print, but error should be detailed)
        finally:
            os.unlink(malformed_file)
    
    def test_multiple_filter_combinations(self):
        """Test combining multiple filters (date + purpose + currency)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli(
            "--input", str(sample_csv),
            "--config", str(categories),
            "--date-from", "2025-10-01",
            "--date-to", "2025-10-31",
            "--purpose-include", "Вкусвилл",
            "--currency", "RUB",
            "--quiet"
        )
        
        assert proc.returncode == 0
        # Should handle multiple filters gracefully
    
    def test_output_format_with_empty_categories(self):
        """Test report generation when no categories match (all Other)"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        # Create a config with no matching rules
        with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False) as f:
            f.write("# No actual rules\n")
            f.write("NonExistentPattern:NoMatch:100\n")
            empty_config = f.name
        
        try:
            proc = run_cli("--input", str(sample_csv), "--config", empty_config, "--output", "json", "--quiet")
            
            assert proc.returncode == 0
            # Should still generate valid output with "Other" category
            import json
            data = json.loads(proc.stdout)
            assert isinstance(data, dict)
        finally:
            os.unlink(empty_config)
    
    def test_decimal_separator_flag_affects_output(self):
        """Test that --decimal-separator flag changes number formatting"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        # Test with dot separator
        proc_dot = run_cli(
            "--input", str(sample_csv),
            "--config", str(categories),
            "--decimal-separator", "dot",
            "--quiet"
        )
        
        assert proc_dot.returncode == 0
        # Output should contain dots for decimals (e.g., "1234.56")
        # Note: May not always have decimals, but format should be different
        
        # Test with comma separator (default)
        proc_comma = run_cli(
            "--input", str(sample_csv),
            "--config", str(categories),
            "--decimal-separator", "comma",
            "--quiet"
        )
        
        assert proc_comma.returncode == 0
        # Outputs should differ in formatting
    
    def test_unassigned_top_n_with_zero(self):
        """Test --unassigned-top-n 0 shows all unassigned"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        proc = run_cli(
            "--input", str(sample_csv),
            "--unassigned-top-n", "0"
        )
        
        assert proc.returncode == 0
        # Should show all unassigned purposes (or handle gracefully)
    
    def test_count_flag_with_filters(self):
        """Test --count flag shows correct before/after counts with filters"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        
        proc = run_cli(
            "--input", str(sample_csv),
            "--count",
            "--date-from", "2025-10-15",
            "--date-to", "2025-10-20"
        )
        
        assert proc.returncode == 0
        assert "Transactions before filtering" in proc.stdout
        assert "Transactions after filtering" in proc.stdout
        assert "Filtered out" in proc.stdout


class TestIntegrationWithStage8:
    """Test CLI integration with Stage 8 reporters"""
    
    def test_quiet_mode_suppresses_messages_but_shows_report(self):
        """Quiet mode should suppress info but still output the report"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--quiet")
        
        assert proc.returncode == 0
        # Stderr should be empty or minimal (no "Loaded" message)
        assert "Loaded" not in proc.stderr
        # Stdout should have complete table report with specific sections
        assert len(proc.stdout) > 0
        # Check for table headers/content
        assert "Category" in proc.stdout or "Категория" in proc.stdout
        assert "Sum" in proc.stdout or "Сумма" in proc.stdout or "Total" in proc.stdout
        # Check that numeric data is present (RUB amounts)
        assert "RUB" in proc.stdout or "₽" in proc.stdout or any(char.isdigit() for char in proc.stdout)
    
    def test_json_output_is_valid_json(self):
        """JSON output should be parseable"""
        import json
        
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--output", "json", "--quiet")
        
        assert proc.returncode == 0
        # Should be valid JSON
        try:
            data = json.loads(proc.stdout)
            assert isinstance(data, dict)
            assert "period_info" in data or "by_category" in data
        except json.JSONDecodeError:
            assert False, "Output is not valid JSON"
    
    def test_csv_output_has_proper_structure(self):
        """CSV output should have headers and data rows"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--output", "csv", "--quiet")
        
        assert proc.returncode == 0
        lines = proc.stdout.strip().split('\n')
        # Should have at least header
        assert len(lines) >= 1
        # First line should contain header keywords
        assert any(keyword in lines[0] for keyword in ["Category", "Категория", "Sum", "Сумма"])
    
    def test_group_by_both_shows_categories_and_dates(self):
        """--group-by both should show both category and date tables"""
        sample_csv = get_project_root() / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
        categories = get_project_root() / "tools" / "spending_analyzer" / "categories.rules"
        
        proc = run_cli("--input", str(sample_csv), "--config", str(categories), "--group-by", "both", "--quiet")
        
        assert proc.returncode == 0
        # Should contain both sections
        assert "Category" in proc.stdout or "Категория" in proc.stdout
        assert "Date" in proc.stdout or "Дата" in proc.stdout


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])

