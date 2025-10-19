"""Expense categorization logic.

Stage 1: Placeholder module.
Will implement rule parsing and category assignment (glob/regex matching).
"""

from typing import List


def load_rules(config_path: str) -> List[dict]:
    """Load and parse category rules from config file.
    
    Args:
        config_path: Path to categories.rules file.
        
    Returns:
        List of rule dictionaries with 'mask', 'category', 'goal_in_day'.
        
    Raises:
        ValueError: If config format is invalid.
    """
    # TODO: Implement in Stage 5
    raise NotImplementedError("Rule loading will be implemented in Stage 5")


def categorize_transaction(transaction: dict, rules: List[dict]) -> str:
    """Assign category to a transaction based on rules.
    
    Args:
        transaction: Transaction dictionary with 'purpose' field.
        rules: List of category rules (ordered by priority).
        
    Returns:
        Category name, or 'Other' if no rule matches.
    """
    # TODO: Implement in Stage 5
    raise NotImplementedError("Categorization will be implemented in Stage 5")

