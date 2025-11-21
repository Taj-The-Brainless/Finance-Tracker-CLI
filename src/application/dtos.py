"""Data Transfer Objects for application layer."""

from dataclasses import dataclass
from datetime import date


@dataclass
class AddTransactionCommand:
    """
    Command to add a transaction.

    Attributes:
        amount: Transaction amount
        transaction_type: Type of transaction ('income' or 'expense')
        category_name: Name of the category
        date: Transaction date
        note: Optional note
    """

    amount: float
    transaction_type: str
    category_name: str
    date: date
    note: str | None = None


@dataclass
class TransactionResult:
    """
    Result of adding a transaction.

    Attributes:
        transaction_id: ID of the created transaction
        message: Success message
    """

    transaction_id: int
    message: str