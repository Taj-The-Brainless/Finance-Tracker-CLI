"""Domain entities for the finance tracker."""

from dataclasses import dataclass
from datetime import date

from .value_objects import TransactionType


@dataclass
class Category:
    """
    Category entity.

    Attributes:
        id: Unique identifier (None before persistence)
        name: Category name
        budget_limit: Optional monthly spending limit
    """

    name: str
    id: int | None = None
    budget_limit: float | None = None  

    def validate(self) -> None:
        """
        Validate category invariants.

        Raises:
            ValueError: If validation fails
        """
        if not self.name or not self.name.strip():
            raise ValueError("Category name cannot be empty")

        if len(self.name.strip()) > 100:
            raise ValueError("Category name cannot exceed 100 characters")

        # NEW: Validate budget if set
        if self.budget_limit is not None and self.budget_limit <= 0:
            raise ValueError("Budget limit must be positive")


@dataclass
class Transaction:
    """
    Transaction entity.

    Attributes:
        amount: Transaction amount (must be positive)
        date: Transaction date
        type: Transaction type (income or expense)
        category_id: Reference to category
        note: Optional note
        id: Unique identifier (None before persistence)
    """

    amount: float
    date: date
    type: TransactionType
    category_id: int
    note: str | None = None
    id: int | None = None

    def validate(self) -> None:
        """
        Validate transaction invariants.

        Raises:
            ValueError: If validation fails
        """
        if self.amount <= 0:
            raise ValueError("Amount must be positive")

        if self.note is not None and len(self.note) > 500:
            raise ValueError("Note cannot exceed 500 characters")

    def __post_init__(self) -> None:
        """Validate on creation."""
        self.validate()