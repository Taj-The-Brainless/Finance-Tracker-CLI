"""Tests for application services."""

import pytest
from datetime import date

from src.application.dtos import AddTransactionCommand
from src.application.services import AddTransactionService, CategoryService
from src.domain.entities import Category
from src.infrastructure.database import Database
from src.infrastructure.sqlite_repositories import (
    SQLiteCategoryRepository,
    SQLiteTransactionRepository,
)


@pytest.fixture
def db():
    """Create test database."""
    database = Database(":memory:")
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


@pytest.fixture
def cat_service(cat_repo):
    """Create category service."""
    return CategoryService(cat_repo)


@pytest.fixture
def tx_service(tx_repo, cat_repo):
    """Create transaction service."""
    return AddTransactionService(tx_repo, cat_repo)


class TestCategoryService:
    """Tests for CategoryService."""

    def test_add_category(self, cat_service):
        """Test adding a category."""
        cat_id = cat_service.add_category("groceries")
        assert cat_id > 0

    def test_add_duplicate_category(self, cat_service):
        """Test adding duplicate category fails."""
        cat_service.add_category("groceries")
        
        with pytest.raises(ValueError, match="already exists"):
            cat_service.add_category("groceries")

    def test_list_categories_empty(self, cat_service):
        """Test listing categories when none exist."""
        categories = cat_service.list_categories()
        assert categories == []

    def test_list_categories(self, cat_service):
        """Test listing categories."""
        cat_service.add_category("groceries")
        cat_service.add_category("entertainment")
        
        categories = cat_service.list_categories()
        assert len(categories) == 2
        assert "groceries" in categories
        assert "entertainment" in categories

    def test_ensure_category_exists_new(self, cat_service):
        """Test ensuring category exists creates new one."""
        cat_id = cat_service.ensure_category_exists("groceries")
        assert cat_id > 0
        
        categories = cat_service.list_categories()
        assert "groceries" in categories

    def test_ensure_category_exists_existing(self, cat_service):
        """Test ensuring category exists returns existing ID."""
        cat_id1 = cat_service.add_category("groceries")
        cat_id2 = cat_service.ensure_category_exists("groceries")
        assert cat_id1 == cat_id2


class TestAddTransactionService:
    """Tests for AddTransactionService."""

    def test_add_transaction_success(self, tx_service, cat_service):
        """Test adding a transaction successfully."""
        cat_service.add_category("groceries")
        
        command = AddTransactionCommand(
            amount=100.50,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
            note="Weekly shopping",
        )
        
        result = tx_service.execute(command)
        assert result.transaction_id > 0
        assert "added successfully" in result.message

    def test_add_transaction_negative_amount(self, tx_service, cat_service):
        """Test adding transaction with negative amount fails."""
        cat_service.add_category("groceries")
        
        command = AddTransactionCommand(
            amount=-50,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        
        with pytest.raises(ValueError, match="Amount must be positive"):
            tx_service.execute(command)

    def test_add_transaction_invalid_type(self, tx_service, cat_service):
        """Test adding transaction with invalid type fails."""
        cat_service.add_category("groceries")
        
        command = AddTransactionCommand(
            amount=50,
            transaction_type="invalid",
            category_name="groceries",
            date=date.today(),
        )
        
        with pytest.raises(ValueError, match="Invalid transaction type"):
            tx_service.execute(command)

    def test_add_transaction_nonexistent_category(self, tx_service):
        """Test adding transaction with non-existent category fails."""
        command = AddTransactionCommand(
            amount=50,
            transaction_type="expense",
            category_name="nonexistent",
            date=date.today(),
        )
        
        with pytest.raises(ValueError, match="Category 'nonexistent' not found"):
            tx_service.execute(command)

    def test_add_transaction_income(self, tx_service, cat_service):
        """Test adding income transaction."""
        cat_service.add_category("salary")
        
        command = AddTransactionCommand(
            amount=5000,
            transaction_type="income",
            category_name="salary",
            date=date.today(),
        )
        
        result = tx_service.execute(command)
        assert result.transaction_id > 0