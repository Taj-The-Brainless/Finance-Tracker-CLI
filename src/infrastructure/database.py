"""Database connection and schema management."""

import sqlite3
from types import TracebackType


class Database:
    """SQLite database manager."""

    def __init__(self, db_path: str = "finance_tracker.db") -> None:
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.connection: sqlite3.Connection | None = None

    def connect(self) -> None:
        """Establish database connection and create tables if needed."""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row  # Access columns by name
        self._create_tables()

    def close(self) -> None:
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None

    def _create_tables(self) -> None:
        """Create database tables if they don't exist."""
        if not self.connection:
            raise RuntimeError("Database connection not established")

        cursor = self.connection.cursor()

        # Create categories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)

        # Create transactions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                date TEXT NOT NULL,
                type TEXT NOT NULL,
                category_id INTEGER NOT NULL,
                note TEXT,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)

        self.connection.commit()

    def get_cursor(self) -> sqlite3.Cursor:
        """
        Get database cursor.

        Returns:
            Database cursor

        Raises:
            RuntimeError: If connection not established
        """
        if not self.connection:
            raise RuntimeError("Database connection not established")
        return self.connection.cursor()

    def commit(self) -> None:
        """Commit current transaction."""
        if self.connection:
            self.connection.commit()

    def __enter__(self) -> "Database":
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Context manager exit."""
        self.close()