"""Value objects for the finance tracker domain."""

from enum import Enum


class TransactionType(Enum):
    """Transaction type enumeration."""

    INCOME = "income"
    EXPENSE = "expense"

    @classmethod
    def from_string(cls, value: str) -> "TransactionType":
        """
        Create TransactionType from string.

        Args:
            value: String representation of transaction type

        Returns:
            TransactionType enum value

        Raises:
            ValueError: If value is not valid transaction type
        """
        try:
            return cls(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid transaction type: {value}. Must be 'income' or 'expense'"
            ) from e