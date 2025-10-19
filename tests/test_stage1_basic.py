"""Stage 1 basic tests: verify structure and imports."""
import sys
from pathlib import Path


def test_all_modules_importable():
    """Verify that all placeholder modules can be imported without errors."""
    try:
        from tools.spending_analyzer.spending_analyzer import (
            cli,
            csv_reader,
            parsers,
            filters,
            categorizer,
            aggregates,
            reporters,
            models,
        )
        assert cli is not None
        assert csv_reader is not None
        assert parsers is not None
        assert filters is not None
        assert categorizer is not None
        assert aggregates is not None
        assert reporters is not None
        assert models is not None
    except ImportError as e:
        assert False, f"Failed to import modules: {e}"


def test_sample_csv_exists_and_has_correct_structure():
    """Verify sample CSV exists and has the expected column structure."""
    project_root = Path(__file__).resolve().parents[3]
    sample_csv = project_root / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
    
    assert sample_csv.exists(), f"Sample CSV not found at {sample_csv}"
    
    # Read first line (header)
    with open(sample_csv, 'r', encoding='utf-8') as f:
        header = f.readline().strip()
    
    # Verify all required columns are present
    required_columns = [
        "Дата операции",
        "Выполнено банком",
        "Номер документа",
        "Сумма в валюте операции (поступления)",
        "Сумма в валюте операции (расходы)",
        "Валюта операции",
        "Сумма в валюте счета (поступления)",
        "Сумма в валюте счета (расходы)",
        "Валюта счета",
        "Детали операции (назначение платежа)",
        "Номер карты",
    ]
    
    for column in required_columns:
        assert column in header, f"Required column '{column}' not found in header"


def test_sample_csv_has_realistic_data():
    """Verify sample CSV contains realistic test data."""
    project_root = Path(__file__).resolve().parents[3]
    sample_csv = project_root / "tools" / "spending_analyzer" / "sample" / "Выписка.csv"
    
    with open(sample_csv, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Should have header + at least 5 data rows
    assert len(lines) >= 6, f"Sample CSV should have at least 6 lines (header + 5 data), got {len(lines)}"
    
    # Check for quoted dates in data rows
    data_lines = [line for line in lines[1:] if line.strip()]
    assert any('"' in line for line in data_lines), "Sample should have quoted date fields"
    
    # Check for 'В обработке' status with HTML
    csv_content = ''.join(lines)
    assert 'В обработке <sup>2</sup>' in csv_content or 'В обработке' in csv_content, \
        "Sample should include pending ('В обработке') transactions"
    
    # Check for income transaction (has value in income column)
    assert ';"";"' not in csv_content or ';"40 000,00";""' in csv_content, \
        "Sample should include at least one income transaction"


def test_categories_rules_file_exists():
    """Verify categories.rules configuration file exists."""
    project_root = Path(__file__).resolve().parents[3]
    rules_file = project_root / "tools" / "spending_analyzer" / "categories.rules"
    
    assert rules_file.exists(), f"categories.rules not found at {rules_file}"
    
    with open(rules_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Should have at least basic categories
    assert "Продукты" in content, "Should have 'Продукты' category"
    assert ":" in content, "Should use colon separator format"


def test_transaction_model_matches_csv_structure():
    """Verify Transaction model has fields matching the actual CSV columns."""
    from tools.spending_analyzer.spending_analyzer.models import Transaction
    from dataclasses import fields
    
    field_names = {f.name for f in fields(Transaction)}
    
    # Check for key fields that match the CSV structure
    expected_fields = {
        'operation_date',
        'completed_date',
        'document_number',
        'income_amount_operation',
        'expense_amount_operation',
        'operation_currency',
        'income_amount_account',
        'expense_amount_account',
        'account_currency',
        'purpose',
        'card_number',
        'category',
    }
    
    assert expected_fields.issubset(field_names), \
        f"Transaction model missing fields: {expected_fields - field_names}"

