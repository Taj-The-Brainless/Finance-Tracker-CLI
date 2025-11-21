"""Repository interfaces (ports) for the domain."""

from datetime import date
from typing import Protocol

from .entities import Category, Transaction


class CategoryRepository(Protocol):
    """Interface for category persistence."""

    def add(self, category: Category) -> int:
        """
        Save a category.

        Args:
            category: Category to save

        Returns:
            Generated category ID
        """
        ...

    def get_by_id(self, category_id: int) -> Category | None:
        """
        Retrieve category by ID.

        Args:
            category_id: Category ID

        Returns:
            Category if found, None otherwise
        """
        ...

    def get_by_name(self, name: str) -> Category | None:
        """
        Retrieve category by name.

        Args:
            name: Category name

        Returns:
            Category if found, None otherwise
        """
        ...

    def list_all(self) -> list[Category]:
        """
        Get all categories.

        Returns:
            List of all categories
        """
        ...

    def delete(self, category_id: int) -> bool:
        """
        Delete a category.

        Args:
            category_id: Category ID to delete

        Returns:
            True if deleted, False if not found
        """
        ...

    def update(self, category: Category) -> bool:
        """
        Update existing category.

        Args:
            category: Category to update

        Returns:
            True if updated, False if not found
        """
        ...


class TransactionRepository(Protocol):
    """Interface for transaction persistence."""

    def add(self, transaction: Transaction) -> int:
        """
        Save a transaction.

        Args:
            transaction: Transaction to save

        Returns:
            Generated transaction ID
        """
        ...

    def get_by_id(self, transaction_id: int) -> Transaction | None:
        """
        Retrieve transaction by ID.

        Args:
            transaction_id: Transaction ID

        Returns:
            Transaction if found, None otherwise
        """
        ...

    def list_all(
        self,
        after: date | None = None,
        before: date | None = None,
        category_id: int | None = None,
        transaction_type: str | None = None,
    ) -> list[Transaction]:
        """
        List transactions with optional filters.

        Args:
            after: Only transactions after this date
            before: Only transactions before this date
            category_id: Only transactions with this category
            transaction_type: Only transactions of this type

        Returns:
            List of matching transactions
        """
        ...

    def delete(self, transaction_id: int) -> bool:
        """
        Delete a transaction.

        Args:
            transaction_id: Transaction ID to delete

        Returns:
            True if deleted, False if not found
        """
        ...