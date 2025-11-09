"""Tests for repository implementations."""

import pytest
from datetime import date

from src.domain.entities import Category, Transaction
from src.domain.value_objects import TransactionType
from src.infrastructure.database import Database
from src.infrastructure.sqlite_repositories import (
    SQLiteCategoryRepository,
    SQLiteTransactionRepository,
)


@pytest.fixture
def db():
    """Create a test database."""
    database = Database(":memory:")  # In-memory database
    database.connect()
    yield database
    database.close()


@pytest.fixture
def cat_repo(db):
    """Create category repository."""
    return SQLiteCategoryRepository(db)


@pytest.fixture
def tx_repo(db):
    """Create transaction repository."""
    return SQLiteTransactionRepository(db)


class TestCategoryRepository:
    """Tests for SQLiteCategoryRepository."""

    def test_add_category(self, cat_repo):
        """Test adding a category."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)
        assert cat_id > 0

    def test_get_by_id(self, cat_repo):
        """Test retrieving category by ID."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)
        
        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved is not None
        assert retrieved.id == cat_id
        assert retrieved.name == "groceries"

    def test_get_by_id_not_found(self, cat_repo):
        """Test retrieving non-existent category."""
        retrieved = cat_repo.get_by_id(999)
        assert retrieved is None

    def test_get_by_name(self, cat_repo):
        """Test retrieving category by name."""
        category = Category(name="groceries")
        cat_repo.add(category)
        
        retrieved = cat_repo.get_by_name("groceries")
        assert retrieved is not None
        assert retrieved.name == "groceries"

    def test_get_by_name_not_found(self, cat_repo):
        """Test retrieving non-existent category by name."""
        retrieved = cat_repo.get_by_name("nonexistent")
        assert retrieved is None

    def test_list_all_empty(self, cat_repo):
        """Test listing categories when none exist."""
        categories = cat_repo.list_all()
        assert categories == []

    def test_list_all(self, cat_repo):
        """Test listing all categories."""
        cat_repo.add(Category(name="groceries"))
        cat_repo.add(Category(name="entertainment"))
        
        categories = cat_repo.list_all()
        assert len(categories) == 2
        names = [c.name for c in categories]
        assert "groceries" in names
        assert "entertainment" in names

    def test_delete_category(self, cat_repo):
        """Test deleting a category."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)
        
        result = cat_repo.delete(cat_id)
        assert result is True
        
        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved is None

    def test_delete_nonexistent(self, cat_repo):
        """Test deleting non-existent category."""
        result = cat_repo.delete(999)
        assert result is False


class TestTransactionRepository:
    """Tests for SQLiteTransactionRepository."""

    def test_add_transaction(self, cat_repo, tx_repo):
        """Test adding a transaction."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx = Transaction(
            amount=100.50,
            date=date(2024, 1, 15),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
            note="Weekly shopping",
        )
        tx_id = tx_repo.add(tx)
        assert tx_id > 0

    def test_get_by_id(self, cat_repo, tx_repo):
        """Test retrieving transaction by ID."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx = Transaction(
            amount=100.50,
            date=date(2024, 1, 15),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
            note="Weekly shopping",
        )
        tx_id = tx_repo.add(tx)
        
        retrieved = tx_repo.get_by_id(tx_id)
        assert retrieved is not None
        assert retrieved.id == tx_id
        assert retrieved.amount == 100.50
        assert retrieved.type == TransactionType.EXPENSE
        assert retrieved.note == "Weekly shopping"

    def test_get_by_id_not_found(self, tx_repo):
        """Test retrieving non-existent transaction."""
        retrieved = tx_repo.get_by_id(999)
        assert retrieved is None

    def test_list_all_empty(self, tx_repo):
        """Test listing transactions when none exist."""
        transactions = tx_repo.list_all()
        assert transactions == []

    def test_list_all(self, cat_repo, tx_repo):
        """Test listing all transactions."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx_repo.add(Transaction(
            amount=100,
            date=date(2024, 1, 15),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=50,
            date=date(2024, 1, 16),
            type=TransactionType.INCOME,
            category_id=cat_id,
        ))
        
        transactions = tx_repo.list_all()
        assert len(transactions) == 2

    def test_list_with_date_filter(self, cat_repo, tx_repo):
        """Test listing transactions with date filters."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx_repo.add(Transaction(
            amount=100,
            date=date(2024, 1, 10),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=50,
            date=date(2024, 1, 20),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        
        # After 2024-01-15
        transactions = tx_repo.list_all(after=date(2024, 1, 15))
        assert len(transactions) == 1
        assert transactions[0].date == date(2024, 1, 20)

    def test_delete_transaction(self, cat_repo, tx_repo):
        """Test deleting a transaction."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx = Transaction(
            amount=100,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        )
        tx_id = tx_repo.add(tx)
        
        result = tx_repo.delete(tx_id)
        assert result is True
        
        retrieved = tx_repo.get_by_id(tx_id)
        assert retrieved is None