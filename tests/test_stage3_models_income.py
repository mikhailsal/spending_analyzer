import sys
from pathlib import Path
from decimal import Decimal

import pytest

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.models import Transaction


@pytest.mark.parametrize(
    "row, expected_income_op",
    [
        ({
            "Дата операции": "01.01.2025 00:00",
            "Выполнено банком": "01.01.2025",
            "Номер документа": "DOC2",
            "Сумма в валюте операции (поступления)": "1 000,00",
            "Сумма в валюте операции (расходы)": "",
            "Валюта операции": "RUB",
            "Сумма в валюте счета (поступления)": "",
            "Сумма в валюте счета (расходы)": "",
            "Валюта счета": "RUB",
            "Детали операции (назначение платежа)": " Доход опер. валюта",
            "Номер карты": "*0000",
        }, Decimal("1000.00")),
        ({
            "Дата операции": "01.01.2025 00:00",
            "Выполнено банком": "01.01.2025",
            "Номер документа": "DOC3",
            "Сумма в валюте операции (поступления)": "invalid",
            "Сумма в валюте операции (расходы)": "",
            "Валюта операции": "RUB",
            "Сумма в валюте счета (поступления)": "",
            "Сумма в валюте счета (расходы)": "",
            "Валюта счета": "RUB",
            "Детали операции (назначение платежа)": " Доход invalid",
            "Номер карты": "*0000",
        }, None),
    ],
)
def test_transaction_income_operation(row, expected_income_op):
    trans = Transaction.from_dict(row)
    assert trans.income_amount_operation == expected_income_op
    # Ensure expense fields remain None in these setups
    assert trans.expense_amount_operation is None


@pytest.mark.parametrize(
    "row, expected_income_acc",
    [
        ({
            "Дата операции": "01.01.2025 00:00",
            "Выполнено банком": "01.01.2025",
            "Номер документа": "DOC4",
            "Сумма в валюте операции (поступления)": "",
            "Сумма в валюте операции (расходы)": "",
            "Валюта операции": "RUB",
            "Сумма в валюте счета (поступления)": "2 000,50",
            "Сумма в валюте счета (расходы)": "",
            "Валюта счета": "USD",
            "Детали операции (назначение платежа)": " Доход счет валюта",
            "Номер карты": "*0000",
        }, Decimal("2000.50")),
        ({
            "Дата операции": "01.01.2025 00:00",
            "Выполнено банком": "01.01.2025",
            "Номер документа": "DOC5",
            "Сумма в валюте операции (поступления)": "",
            "Сумма в валюте операции (расходы)": "",
            "Валюта операции": "RUB",
            "Сумма в валюте счета (поступления)": "invalid",
            "Сумма в валюте счета (расходы)": "",
            "Валюта счета": "USD",
            "Детали операции (назначение платежа)": " Доход invalid",
            "Номер карты": "*0000",
        }, None),
    ],
)
def test_transaction_income_account(row, expected_income_acc):
    trans = Transaction.from_dict(row)
    assert trans.income_amount_account == expected_income_acc
    # Ensure expense fields remain None in these setups
    assert trans.expense_amount_account is None
