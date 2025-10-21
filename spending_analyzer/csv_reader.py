"""CSV reading and validation for bank statements.

Stage 2: Implement CSV reading with `;`, UTF-8 (BOM) support, Cyrillic column names.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import logging
from decimal import Decimal

from .models import Transaction


# Required columns as they appear in the CSV header (11 columns)
REQUIRED_COLUMNS = [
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


def _is_completed_date_string(s: Optional[str]) -> bool:
    if not s or not isinstance(s, str):
        return False
    s = s.strip()
    try:
        # Bank puts just a date like "14.10.2025" for completed ops
        datetime.strptime(s, "%d.%m.%Y")
        return True
    except Exception:
        return False


def read_csv(file_path: str, include_pending: bool = False) -> List[Transaction]:
    """Read and validate CSV bank statement.
    
    Args:
        file_path: Path to the CSV file.
        
    Returns:
        List of Transaction objects (with basic parsing applied).
        
    Raises:
        ValueError: If required columns are missing.
        FileNotFoundError: If the file does not exist.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        if reader.fieldnames is None:
            raise ValueError("CSV appears to have no header row")

        header = [name.strip() if isinstance(name, str) else name for name in reader.fieldnames]
        missing = [col for col in REQUIRED_COLUMNS if col not in header]
        if missing:
            raise ValueError(
                "CSV missing required columns: " + ", ".join(missing)
            )

        transactions: List[Transaction] = []
        for raw in reader:
            if raw is None:
                continue
            normalized: dict[str, str] = {}
            for key, value in raw.items():
                k = key.strip() if isinstance(key, str) else key
                v = value.strip() if isinstance(value, str) else value
                normalized[k] = v
            if all((v == "" or v is None) for v in normalized.values()):
                continue

            # By default, skip operations that are not completed by bank (e.g., "В обработке ...")
            if not include_pending and not _is_completed_date_string(normalized.get("Выполнено банком")):
                continue
            
            try:
                trans = Transaction.from_dict(normalized)
                transactions.append(trans)
            except ValueError as e:
                logging.warning(f"Skipping invalid row: {e}")
                continue

        return transactions


def head(file_path: str, n: int, include_pending: bool = False) -> List[Transaction]:
    if n <= 0:
        return []
    transactions = read_csv(file_path, include_pending=include_pending)
    return transactions[:n]


# Note: is_negative_amount and is_refund_expense may need updates for Decimal
def is_negative_amount(amount: Optional[Decimal]) -> bool:
    return amount is not None and amount < 0

def is_refund_expense(trans: Transaction) -> bool:
    return is_negative_amount(trans.expense_amount_operation)

