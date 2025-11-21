"""SQLite implementations of repository interfaces."""

from datetime import date

from src.domain.entities import Category, Transaction
from src.domain.value_objects import TransactionType

from .database import Database


class SQLiteCategoryRepository:
    """SQLite implementation of CategoryRepository."""

    def __init__(self, database: Database) -> None:
        """
        Initialize repository.

        Args:
            database: Database instance
        """
        self.db = database

    def add(self, category: Category) -> int:
        """
        Save a category.

        Args:
            category: Category to save

        Returns:
            Generated category ID

        Raises:
            ValueError: If category validation fails
            RuntimeError: If database operation fails
        """
        category.validate()

        cursor = self.db.get_cursor()
        cursor.execute(
            "INSERT INTO categories (name, budget_limit) VALUES (?, ?)",
            (category.name, category.budget_limit),
        )
        self.db.commit()

        category_id = cursor.lastrowid
        if category_id is None:
            raise RuntimeError("Failed to insert category")

        return category_id

    def get_by_id(self, category_id: int) -> Category | None:
        """
        Retrieve category by ID.

        Args:
            category_id: Category ID

        Returns:
            Category if found, None otherwise
        """
        cursor = self.db.get_cursor()
        cursor.execute("SELECT id, name, budget_limit FROM categories WHERE id = ?", (category_id,))
        row = cursor.fetchone()

        if row is None:
            return None

        return Category(id=row["id"], name=row["name"], budget_limit=row["budget_limit"])

    def get_by_name(self, name: str) -> Category | None:
        """
        Retrieve category by name.

        Args:
            name: Category name

        Returns:
            Category if found, None otherwise
        """
        cursor = self.db.get_cursor()
        cursor.execute("SELECT id, name, budget_limit FROM categories WHERE name = ?", (name,))
        row = cursor.fetchone()

        if row is None:
            return None

        return Category(id=row["id"], name=row["name"], budget_limit=row["budget_limit"])

    def list_all(self) -> list[Category]:
        """
        Get all categories.

        Returns:
            List of all categories
        """
        cursor = self.db.get_cursor()
        cursor.execute("SELECT id, name, budget_limit FROM categories ORDER BY name")
        rows = cursor.fetchall()

        return [Category(id=row["id"], name=row["name"], 
                         budget_limit=row["budget_limit"]) for row in rows]

    def update(self, category: Category) -> bool:
        """
        Update existing category.

        Args:
            category: Category to update

        Returns:
            True if updated, False if not found
        """
        category.validate()

        if category.id is None:
            raise ValueError("Cannot update category without ID")

        cursor = self.db.get_cursor()
        cursor.execute(
            "UPDATE categories SET name = ?, budget_limit = ? WHERE id = ?",
            (category.name, category.budget_limit, category.id),
        )
        self.db.commit()

        return cursor.rowcount > 0

    def delete(self, category_id: int) -> bool:
        """Delete a category."""
        cursor = self.db.get_cursor()
        cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        self.db.commit()

        return cursor.rowcount > 0


class SQLiteTransactionRepository:
    """SQLite implementation of TransactionRepository."""

    def __init__(self, database: Database) -> None:
        """
        Initialize repository.

        Args:
            database: Database instance
        """
        self.db = database

    def add(self, transaction: Transaction) -> int:
        """
        Save a transaction.

        Args:
            transaction: Transaction to save

        Returns:
            Generated transaction ID

        Raises:
            ValueError: If transaction validation fails
            RuntimeError: If database operation fails
        """
        transaction.validate()

        cursor = self.db.get_cursor()
        cursor.execute(
            """
            INSERT INTO transactions (amount, date, type, category_id, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                transaction.amount,
                transaction.date.isoformat(),
                transaction.type.value,
                transaction.category_id,
                transaction.note,
            ),
        )
        self.db.commit()

        transaction_id = cursor.lastrowid
        if transaction_id is None:
            raise RuntimeError("Failed to insert transaction")

        return transaction_id

    def get_by_id(self, transaction_id: int) -> Transaction | None:
        """
        Retrieve transaction by ID.

        Args:
            transaction_id: Transaction ID

        Returns:
            Transaction if found, None otherwise
        """
        cursor = self.db.get_cursor()
        cursor.execute(
            """
            SELECT id, amount, date, type, category_id, note
            FROM transactions
            WHERE id = ?
            """,
            (transaction_id,),
        )
        row = cursor.fetchone()

        if row is None:
            return None

        return Transaction(
            id=row["id"],
            amount=row["amount"],
            date=date.fromisoformat(row["date"]),
            type=TransactionType(row["type"]),
            category_id=row["category_id"],
            note=row["note"],
        )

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
        cursor = self.db.get_cursor()

        query = "SELECT id, amount, date, type, category_id, note FROM transactions WHERE 1=1"
        params: list[str | int] = []

        if after is not None:
            query += " AND date >= ?"
            params.append(after.isoformat())

        if before is not None:
            query += " AND date <= ?"
            params.append(before.isoformat())

        if category_id is not None:
            query += " AND category_id = ?"
            params.append(category_id)

        if transaction_type is not None:
            query += " AND type = ?"
            params.append(transaction_type)

        query += " ORDER BY date DESC, id DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            Transaction(
                id=row["id"],
                amount=row["amount"],
                date=date.fromisoformat(row["date"]),
                type=TransactionType(row["type"]),
                category_id=row["category_id"],
                note=row["note"],
            )
            for row in rows
        ]

    def delete(self, transaction_id: int) -> bool:
        """
        Delete a transaction.

        Args:
            transaction_id: Transaction ID to delete

        Returns:
            True if deleted, False if not found
        """
        cursor = self.db.get_cursor()
        cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
        self.db.commit()

        return cursor.rowcount > 0