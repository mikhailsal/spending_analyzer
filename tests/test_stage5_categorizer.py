"""Tests for Stage 5: Category configuration and categorization.

Tests cover:
- Rule parsing (empty lines, comments, validation)
- Glob matching
- Regex matching
- Category assignment priority
- Validation (duplicates, invalid goals)
- Top-N uncategorized purposes
"""

import sys
from pathlib import Path
import pytest
from decimal import Decimal
from datetime import datetime
import tempfile
import logging

_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.categorizer import (
    load_rules,
    categorize_transaction,
    get_uncategorized_purposes,
    _matches_rule
)
from tools.spending_analyzer.spending_analyzer.models import CategoryRule, Transaction


# ============ Rule Parsing Tests ============

def test_load_rules_basic():
    """Test basic rule loading with valid rules."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("# Comment line\n")
        f.write("\n")  # Empty line
        f.write("Вкусвилл:Продукты:200\n")
        f.write("Яндекс Go:Такси:150.50\n")
        f.write("Транспорт:Транспорт:100,00\n")  # Comma as decimal separator
        config_path = f.name
    
    try:
        rules = load_rules(config_path)
        
        assert len(rules) == 3
        
        # Rule 1
        assert rules[0].mask == "Вкусвилл"
        assert rules[0].category == "Продукты"
        assert rules[0].goal_per_day == Decimal("200")
        assert rules[0].is_regex is False
        
        # Rule 2
        assert rules[1].mask == "Яндекс Go"
        assert rules[1].category == "Такси"
        assert rules[1].goal_per_day == Decimal("150.50")
        
        # Rule 3 (comma as decimal separator)
        assert rules[2].mask == "Транспорт"
        assert rules[2].goal_per_day == Decimal("100.00")
    finally:
        Path(config_path).unlink()


def test_load_rules_regex():
    """Test regex rule loading with re: prefix."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("re:^SP_.*USLUGI$:Ритуальные:0\n")
        f.write("re : \\d{10}:Телефон:50\n")  # whitespace-tolerant prefix
        config_path = f.name
    
    try:
        rules = load_rules(config_path)
        
        assert len(rules) == 2
        assert rules[0].is_regex is True
        assert rules[0].mask == "^SP_.*USLUGI$"
        assert rules[1].is_regex is True
        assert rules[1].mask == "\\d{10}"
    finally:
        Path(config_path).unlink()


def test_load_rules_glob():
    """Test glob pattern support."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("*Вкусвилл*:Продукты:200\n")
        f.write("Яндекс ?o:Такси:150\n")
        config_path = f.name
    
    try:
        rules = load_rules(config_path)
        
        assert len(rules) == 2
        assert rules[0].mask == "*Вкусвилл*"
        assert rules[1].mask == "Яндекс ?o"
    finally:
        Path(config_path).unlink()


def test_load_rules_skip_invalid_lines(caplog):
    """Test that invalid lines are skipped with warnings."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("Valid:Category:100\n")
        f.write("InvalidFormat\n")  # Missing colons
        f.write(":EmptyMask:100\n")  # Empty mask
        f.write("Mask::100\n")  # Empty category
        f.write("Mask:Category:invalid_goal\n")  # Invalid goal
        f.write("Mask2:Category2:200\n")  # Valid
        config_path = f.name
    
    try:
        with caplog.at_level(logging.WARNING):
            rules = load_rules(config_path)
        
        # Only 2 valid rules should be loaded
        assert len(rules) == 2
        assert rules[0].mask == "Valid"
        assert rules[1].mask == "Mask2"
        
        # Check warnings were logged
        assert "Invalid format" in caplog.text
        assert "Empty mask" in caplog.text
        assert "Empty category" in caplog.text
        assert "Invalid goal value" in caplog.text
    finally:
        Path(config_path).unlink()


def test_load_rules_negative_goal(caplog):
    """Test that negative goals are converted to absolute values with warning."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("Mask:Category:-100\n")
        config_path = f.name
    
    try:
        with caplog.at_level(logging.WARNING):
            rules = load_rules(config_path)
        
        assert len(rules) == 1
        assert rules[0].goal_per_day == Decimal("100")  # Absolute value
        assert "Negative goal" in caplog.text
    finally:
        Path(config_path).unlink()


def test_load_rules_duplicate_masks(caplog):
    """Test warning for duplicate masks."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("Duplicate:Category1:100\n")
        f.write("Duplicate:Category2:200\n")
        config_path = f.name
    
    try:
        with caplog.at_level(logging.WARNING):
            rules = load_rules(config_path)
        
        # Both rules should be loaded (first wins on matching)
        assert len(rules) == 2
        assert "Duplicate mask" in caplog.text
    finally:
        Path(config_path).unlink()


def test_load_rules_invalid_regex(caplog):
    """Test that invalid regex patterns are skipped."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("re:[invalid(regex:Category:100\n")  # Invalid regex
        f.write("re:valid.*:Category2:200\n")  # Valid regex
        config_path = f.name
    
    try:
        with caplog.at_level(logging.WARNING):
            rules = load_rules(config_path)
        
        # Only valid regex should be loaded
        assert len(rules) == 1
        assert rules[0].mask == "valid.*"
        assert "Invalid regex" in caplog.text
    finally:
        Path(config_path).unlink()


def test_load_rules_file_not_found():
    """Test that FileNotFoundError is raised for missing config."""
    with pytest.raises(FileNotFoundError):
        load_rules("/nonexistent/path/to/config.rules")


def test_load_rules_empty_file(caplog):
    """Test loading an empty config file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("# Only comments\n")
        f.write("\n")
        config_path = f.name
    
    try:
        with caplog.at_level(logging.WARNING):
            rules = load_rules(config_path)
        
        assert len(rules) == 0
        assert "No valid rules found" in caplog.text
    finally:
        Path(config_path).unlink()


# ============ Matching Tests ============

def test_matches_rule_substring():
    """Test substring matching (no glob or regex)."""
    rule = CategoryRule(mask="Вкусвилл", category="Продукты", goal_per_day=Decimal("200"))
    
    assert _matches_rule(" Вкусвилл", rule) is True
    assert _matches_rule("Магазин Вкусвилл на улице", rule) is True
    assert _matches_rule("вкусвилл", rule) is False  # Case-sensitive
    # Case-insensitive on
    assert _matches_rule("вкусвилл", rule, case_insensitive=True) is True
    assert _matches_rule("Магнит", rule) is False


def test_matches_rule_glob_wildcard():
    """Test glob pattern matching with wildcards."""
    rule = CategoryRule(mask="*Вкусвилл*", category="Продукты", goal_per_day=Decimal("200"))
    
    assert _matches_rule(" Вкусвилл", rule) is True
    assert _matches_rule("Магазин Вкусвилл", rule) is True
    assert _matches_rule("Вкусвилл центр", rule) is True
    assert _matches_rule("Магнит", rule) is False
    # Case-insensitive glob
    assert _matches_rule("вКуСвИлЛ", rule, case_insensitive=True) is True


def test_matches_rule_glob_question_mark():
    """Test glob pattern matching with ? wildcard."""
    rule = CategoryRule(mask="Яндекс ?o", category="Такси", goal_per_day=Decimal("150"))
    
    assert _matches_rule("Яндекс Go", rule) is True
    assert _matches_rule("Яндекс Po", rule) is True
    assert _matches_rule("Яндекс Taxi", rule) is False


def test_matches_rule_regex():
    """Test regex matching."""
    rule = CategoryRule(
        mask="^SP_.*USLUGI$",
        category="Ритуальные",
        goal_per_day=Decimal("0"),
        is_regex=True
    )
    
    assert _matches_rule("SP_123USLUGI", rule) is True
    # Case-insensitive regex
    assert _matches_rule("sp_123uslugi", rule, case_insensitive=True) is True
    assert _matches_rule("SP_USLUGI", rule) is True
    assert _matches_rule("SP_123USLUGI_EXTRA", rule) is False  # $ anchor
    assert _matches_rule("PREFIX_SP_123USLUGI", rule) is False  # ^ anchor


def test_matches_rule_regex_phone():
    """Test regex for phone numbers."""
    rule = CategoryRule(
        mask="796\\d{8}",
        category="Телефон",
        goal_per_day=Decimal("50"),
        is_regex=True
    )
    
    assert _matches_rule("Телефон получателя 70000000001", rule) is True
    assert _matches_rule("70000000001", rule) is True
    assert _matches_rule("7961234567", rule) is False  # Too short


def test_matches_rule_pipe_operator():
    """Test substring matching with pipe operator (OR)."""
    rule = CategoryRule(
        mask="Вкусвилл|Магнит|Дикси",
        category="Продукты",
        goal_per_day=Decimal("200")
    )
    
    # Pipe is literal in substring mode (not regex)
    assert _matches_rule("Вкусвилл|Магнит|Дикси", rule) is True
    assert _matches_rule(" Магнит", rule) is False  # Needs full match of the literal string
    
    # To match as OR, need regex:
    rule_regex = CategoryRule(
        mask="Вкусвилл|Магнит|Дикси",
        category="Продукты",
        goal_per_day=Decimal("200"),
        is_regex=True
    )
    
    assert _matches_rule(" Вкусвилл", rule_regex) is True
    assert _matches_rule(" Магнит", rule_regex) is True
    assert _matches_rule(" Дикси", rule_regex) is True
    assert _matches_rule(" Пятёрочка", rule_regex) is False


# ============ Categorization Tests ============

def create_test_transaction(purpose: str) -> Transaction:
    """Helper to create a test transaction."""
    return Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("100.00"),
        operation_currency="RUB",
        income_amount_account=None,
        expense_amount_account=Decimal("100.00"),
        account_currency="RUB",
        purpose=purpose,
        card_number="*0000"
    )


def test_categorize_transaction_first_match_wins():
    """Test that first matching rule takes priority."""
    rules = [
        CategoryRule(mask="Вкусвилл", category="Продукты", goal_per_day=Decimal("200")),
        CategoryRule(mask="Вкусвилл", category="Дублирующая", goal_per_day=Decimal("300")),
    ]
    
    txn = create_test_transaction(" Вкусвилл")
    category = categorize_transaction(txn, rules)
    
    assert category == "Продукты"  # First rule wins


def test_categorize_transaction_substring():
    """Test categorization with substring matching."""
    rules = [
        CategoryRule(mask="Вкусвилл", category="Продукты", goal_per_day=Decimal("200")),
        CategoryRule(mask="Яндекс Go", category="Такси", goal_per_day=Decimal("150")),
        CategoryRule(mask="транспорт", category="Транспорт", goal_per_day=Decimal("100")),  # lowercase to match sample
    ]
    
    assert categorize_transaction(create_test_transaction(" Вкусвилл"), rules) == "Продукты"
    assert categorize_transaction(create_test_transaction(" Яндекс Go"), rules) == "Такси"
    assert categorize_transaction(create_test_transaction(" Московский транспорт"), rules) == "Транспорт"
    # Case-insensitive categorization
    assert categorize_transaction(create_test_transaction(" МОСКОВСКИЙ ТРАНСПОРТ"), rules, case_insensitive=True) == "Транспорт"


def test_categorize_transaction_glob():
    """Test categorization with glob patterns."""
    rules = [
        CategoryRule(mask="*Вкусвилл*", category="Продукты", goal_per_day=Decimal("200")),
        CategoryRule(mask="Яндекс ?o", category="Такси", goal_per_day=Decimal("150")),
    ]
    
    assert categorize_transaction(create_test_transaction("Магазин Вкусвилл центр"), rules) == "Продукты"
    assert categorize_transaction(create_test_transaction("Яндекс Go"), rules) == "Такси"


def test_categorize_transaction_regex():
    """Test categorization with regex patterns."""
    rules = [
        CategoryRule(
            mask="796\\d{8}",
            category="Телефон",
            goal_per_day=Decimal("50"),
            is_regex=True
        ),
        CategoryRule(
            mask="Вкусвилл|Магнит|Дикси",
            category="Продукты",
            goal_per_day=Decimal("200"),
            is_regex=True
        ),
    ]
    
    assert categorize_transaction(
        create_test_transaction(" Телефон получателя 70000000001"),
        rules
    ) == "Телефон"
    
    assert categorize_transaction(create_test_transaction(" Магнит"), rules) == "Продукты"
    assert categorize_transaction(create_test_transaction(" Дикси"), rules) == "Продукты"


def test_categorize_transaction_no_match():
    """Test that unmatched transactions get 'Other' category."""
    rules = [
        CategoryRule(mask="Вкусвилл", category="Продукты", goal_per_day=Decimal("200")),
    ]
    
    txn = create_test_transaction(" Красное & Белое")
    category = categorize_transaction(txn, rules)
    
    assert category == "Other"


def test_categorize_transaction_empty_rules():
    """Test categorization with empty rules list."""
    txn = create_test_transaction(" Вкусвилл")
    category = categorize_transaction(txn, [])
    
    assert category == "Other"


# ============ Uncategorized Purposes Tests ============

def test_get_uncategorized_purposes():
    """Test getting top-N uncategorized purposes."""
    rules = [
        CategoryRule(mask="Вкусвилл", category="Продукты", goal_per_day=Decimal("200")),
    ]
    
    transactions = [
        create_test_transaction(" Вкусвилл"),  # Categorized
        Transaction(
            operation_date=datetime(2025, 10, 15, 10, 0),
            completed_date="15.10.2025",
            document_number="TEST002",
            income_amount_operation=None,
            expense_amount_operation=Decimal("500.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("500.00"),
            account_currency="RUB",
            purpose=" Красное & Белое",
            card_number="*0000"
        ),
        Transaction(
            operation_date=datetime(2025, 10, 16, 10, 0),
            completed_date="16.10.2025",
            document_number="TEST003",
            income_amount_operation=None,
            expense_amount_operation=Decimal("300.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("300.00"),
            account_currency="RUB",
            purpose=" Магнолия",
            card_number="*0000"
        ),
        Transaction(
            operation_date=datetime(2025, 10, 17, 10, 0),
            completed_date="17.10.2025",
            document_number="TEST004",
            income_amount_operation=None,
            expense_amount_operation=Decimal("300.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("300.00"),
            account_currency="RUB",
            purpose=" Магнолия",  # Duplicate purpose
            card_number="*0000"
        ),
    ]
    
    uncategorized = get_uncategorized_purposes(transactions, rules, top_n=5, amount_source='operation')
    
    # Should have 2 unique uncategorized purposes
    assert len(uncategorized) == 2
    
    # Sorted by expense descending
    assert uncategorized[0][0] == " Магнолия"
    assert uncategorized[0][1] == Decimal("600.00")  # 300 + 300
    
    assert uncategorized[1][0] == " Красное & Белое"
    assert uncategorized[1][1] == Decimal("500.00")


def test_get_uncategorized_purposes_top_n():
    """Test top_n limit for uncategorized purposes."""
    rules = []  # No rules, all uncategorized
    
    transactions = [
        create_test_transaction(f"Purpose {i}")
        for i in range(20)  # 20 different purposes
    ]
    
    uncategorized = get_uncategorized_purposes(transactions, rules, top_n=5, amount_source='operation')
    
    assert len(uncategorized) == 5  # Limited to top 5


def test_get_uncategorized_purposes_negative_expenses():
    """Test that negative expenses (refunds) are excluded."""
    rules = []
    
    transactions = [
        Transaction(
            operation_date=datetime(2025, 10, 15, 10, 0),
            completed_date="15.10.2025",
            document_number="TEST001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("100.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("100.00"),
            account_currency="RUB",
            purpose=" Normal expense",
            card_number="*0000"
        ),
        Transaction(
            operation_date=datetime(2025, 10, 16, 10, 0),
            completed_date="16.10.2025",
            document_number="TEST002",
            income_amount_operation=None,
            expense_amount_operation=Decimal("-50.00"),  # Refund (negative)
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("-50.00"),
            account_currency="RUB",
            purpose=" Refund",
            card_number="*0000"
        ),
    ]
    
    uncategorized = get_uncategorized_purposes(transactions, rules, top_n=10, amount_source='operation')
    
    # Only normal expense should be included
    assert len(uncategorized) == 1
    assert uncategorized[0][0] == " Normal expense"


# ============ Integration Tests ============

def test_end_to_end_categorization():
    """Test complete workflow: load rules, categorize transactions."""
    # Create a test config file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("# Category rules\n")
        f.write("Вкусвилл|Магнит|Дикси:Продукты:200\n")  # Literal pipe
        f.write("re:Вкусвилл|Магнит|Дикси:Продукты_Regex:200\n")  # Regex pipe
        f.write("Яндекс Go:Такси:150\n")
        f.write("*транспорт*:Транспорт:100\n")
        config_path = f.name
    
    try:
        rules = load_rules(config_path)
        
        # Test various purposes
        test_cases = [
            (" Вкусвилл", "Продукты_Regex"),  # Matches regex rule (comes first)
            (" Магнит", "Продукты_Regex"),
            (" Яндекс Go", "Такси"),
            (" Московский транспорт", "Транспорт"),
            (" Красное & Белое", "Other"),
        ]
        
        for purpose, expected_category in test_cases:
            txn = create_test_transaction(purpose)
            category = categorize_transaction(txn, rules)
            assert category == expected_category, f"Failed for purpose: {purpose}"
    finally:
        Path(config_path).unlink()


def test_real_sample_categorization():
    """Test categorization with real sample data from the CSV."""
    # Create rules similar to the default categories.rules
    rules = [
        CategoryRule(
            mask="Вкусвилл|Магнит|Дикси",
            category="Продукты",
            goal_per_day=Decimal("200"),
            is_regex=True
        ),
        CategoryRule(mask="Яндекс Go", category="Такси", goal_per_day=Decimal("150")),
        CategoryRule(mask="транспорт", category="Транспорт", goal_per_day=Decimal("100")),
    ]
    
    # Test with purposes from sample CSV
    test_cases = [
        (" Дикси", "Продукты"),
        (" Вкусвилл", "Продукты"),
        (" Яндекс Go", "Такси"),
        (" Московский транспорт", "Транспорт"),
        (" Красное & Белое", "Other"),
        (" Магнолия", "Other"),
        ("Возврат Вкусвилл (отмена покупки)", "Продукты"),  # Matches "Вкусвилл"
    ]
    
    for purpose, expected_category in test_cases:
        txn = create_test_transaction(purpose)
        category = categorize_transaction(txn, rules)
        assert category == expected_category, f"Failed for purpose: {purpose}"


def test_load_rules_mask_with_colons_and_rsplit():
    """Rule mask can contain colons; parsing uses rsplit(':', 2)."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        # Mask contains colons; category and goal follow the last two colons
        f.write("http://example.com:Web:50\n")
        f.write("re:http://.*:RegexWeb:60\n")
        config_path = f.name
    try:
        rules = load_rules(config_path)
        assert len(rules) == 2
        assert rules[0].mask == "http://example.com"
        assert rules[0].category == "Web"
        assert rules[0].goal_per_day == Decimal("50")
        assert rules[0].is_regex is False

        assert rules[1].is_regex is True
        assert rules[1].mask == "http://.*"
    finally:
        Path(config_path).unlink()


def test_get_uncategorized_purposes_amount_source_account_and_auto():
    """Verify amount source selection for account and auto modes."""
    rules = [CategoryRule(mask="Вкусвилл", category="Продукты", goal_per_day=Decimal("200"))]
    # One categorized, two uncategorized with different operation/account amounts
    txns = [
        Transaction(
            operation_date=datetime(2025, 10, 15, 10, 0),
            completed_date="15.10.2025",
            document_number="T1",
            income_amount_operation=None,
            expense_amount_operation=Decimal("10.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("10.00"),
            account_currency="RUB",
            purpose=" Вкусвилл",
            card_number="*1",
        ),
        Transaction(
            operation_date=datetime(2025, 10, 16, 10, 0),
            completed_date="16.10.2025",
            document_number="T2",
            income_amount_operation=None,
            expense_amount_operation=Decimal("0.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("5.00"),
            account_currency="RUB",
            purpose=" ShopA",
            card_number="*2",
        ),
        Transaction(
            operation_date=datetime(2025, 10, 17, 10, 0),
            completed_date="17.10.2025",
            document_number="T3",
            income_amount_operation=None,
            expense_amount_operation=Decimal("2.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=None,
            account_currency="RUB",
            purpose=" ShopB",
            card_number="*3",
        ),
    ]

    # account mode: ShopA has 5.00 from account amount; ShopB has 0 (None)
    res_account = get_uncategorized_purposes(txns, rules, top_n=10, amount_source='account')
    assert (" ShopA", Decimal("5.00")) in res_account

    # auto mode: prefers operation if present else account
    res_auto = get_uncategorized_purposes(txns, rules, top_n=10, amount_source='auto')
    assert (" ShopB", Decimal("2.00")) in res_auto


def test_whitespace_trimming_in_rules_fields():
    """Leading/trailing spaces around fields are ignored during parsing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.rules', delete=False, encoding='utf-8') as f:
        f.write("  Вкусвилл  :  Продукты  :  200  \n")
        f.write("  re :  Вкус.*  :  RegexCat  :  100  \n")
        config_path = f.name
    try:
        rules = load_rules(config_path)
        assert len(rules) == 2
        assert rules[0].mask == "Вкусвилл"
        assert rules[0].category == "Продукты"
        assert rules[0].goal_per_day == Decimal("200")
        assert rules[1].is_regex is True
        assert rules[1].mask == "Вкус.*"
        assert rules[1].category == "RegexCat"
        assert rules[1].goal_per_day == Decimal("100")
    finally:
        Path(config_path).unlink()

