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

class TestCategoryRepository:
    """Tests for SQLiteCategoryRepository."""

    def test_add_category(self, cat_repo):
        """Test adding a category."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)
        assert cat_id > 0

    def test_add_category_with_budget(self, cat_repo):
        """Test adding category with budget."""
        category = Category(name="groceries", budget_limit=200.0)
        cat_id = cat_repo.add(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved.budget_limit == 200.0

    def test_add_category_validates(self, cat_repo):
        """Test that add validates the category."""
        category = Category(name="")
        with pytest.raises(ValueError, match="Category name cannot be empty"):
            cat_repo.add(category)

    def test_get_by_id(self, cat_repo):
        """Test retrieving category by ID."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved is not None
        assert retrieved.id == cat_id
        assert retrieved.name == "groceries"
        assert retrieved.budget_limit is None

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

    def test_get_by_name_case_sensitive(self, cat_repo):
        """Test that get_by_name is case sensitive."""
        cat_repo.add(Category(name="groceries"))

        retrieved = cat_repo.get_by_name("Groceries")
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

    def test_list_all_ordered_by_name(self, cat_repo):
        """Test that list_all returns categories ordered by name."""
        cat_repo.add(Category(name="zebra"))
        cat_repo.add(Category(name="apple"))
        cat_repo.add(Category(name="banana"))

        categories = cat_repo.list_all()
        names = [c.name for c in categories]
        assert names == ["apple", "banana", "zebra"]

    def test_list_all_includes_budget(self, cat_repo):
        """Test that list_all includes budget limits."""
        cat_repo.add(Category(name="groceries", budget_limit=200.0))
        cat_repo.add(Category(name="entertainment", budget_limit=100.0))

        categories = cat_repo.list_all()
        assert categories[0].budget_limit in [200.0, 100.0]
        assert categories[1].budget_limit in [200.0, 100.0]

    def test_update_category(self, cat_repo):
        """Test updating a category."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)

        category.id = cat_id
        category.name = "food"
        result = cat_repo.update(category)

        assert result is True
        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved.name == "food"

    def test_update_category_budget(self, cat_repo):
        """Test updating category budget."""
        category = Category(name="groceries", budget_limit=200.0)
        cat_id = cat_repo.add(category)

        category.id = cat_id
        category.budget_limit = 300.0
        cat_repo.update(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved.budget_limit == 300.0

    def test_update_category_remove_budget(self, cat_repo):
        """Test removing budget from category."""
        category = Category(name="groceries", budget_limit=200.0)
        cat_id = cat_repo.add(category)

        category.id = cat_id
        category.budget_limit = None
        cat_repo.update(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved.budget_limit is None

    def test_update_validates_category(self, cat_repo):
        """Test that update validates the category."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)

        category.id = cat_id
        category.name = ""
        with pytest.raises(ValueError, match="Category name cannot be empty"):
            cat_repo.update(category)

    def test_update_without_id_fails(self, cat_repo):
        """Test that update without ID fails."""
        category = Category(name="groceries")
        with pytest.raises(ValueError, match="Cannot update category without ID"):
            cat_repo.update(category)

    def test_update_nonexistent_returns_false(self, cat_repo):
        """Test updating non-existent category returns False."""
        category = Category(name="groceries", id=999)
        result = cat_repo.update(category)
        assert result is False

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

    def test_add_transaction_validates(self, cat_repo, tx_repo):
        """Test that add validates the transaction."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        
        with pytest.raises(ValueError, match="Amount must be positive"):
            Transaction(
                amount=-50,
                date=date.today(),
                type=TransactionType.EXPENSE,
                category_id=cat_id,
            )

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
        assert retrieved.date == date(2024, 1, 15)
        assert retrieved.category_id == cat_id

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

    def test_list_all_ordered_by_date_desc(self, cat_repo, tx_repo):
        """Test that transactions are ordered by date descending."""
        cat_id = cat_repo.add(Category(name="groceries"))

        tx1_id = tx_repo.add(Transaction(
            amount=100,
            date=date(2024, 1, 10),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx2_id = tx_repo.add(Transaction(
            amount=50,
            date=date(2024, 1, 20),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))

        transactions = tx_repo.list_all()
        assert transactions[0].id == tx2_id  
        assert transactions[1].id == tx1_id

    def test_list_with_after_filter(self, cat_repo, tx_repo):
        """Test listing transactions after a date."""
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

        transactions = tx_repo.list_all(after=date(2024, 1, 15))
        assert len(transactions) == 1
        assert transactions[0].date == date(2024, 1, 20)

    def test_list_with_before_filter(self, cat_repo, tx_repo):
        """Test listing transactions before a date."""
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

        transactions = tx_repo.list_all(before=date(2024, 1, 15))
        assert len(transactions) == 1
        assert transactions[0].date == date(2024, 1, 10)

    def test_list_with_date_range(self, cat_repo, tx_repo):
        """Test listing transactions in a date range."""
        cat_id = cat_repo.add(Category(name="groceries"))

        tx_repo.add(Transaction(
            amount=100,
            date=date(2024, 1, 5),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=50,
            date=date(2024, 1, 15),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=75,
            date=date(2024, 1, 25),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))

        transactions = tx_repo.list_all(
            after=date(2024, 1, 10),
            before=date(2024, 1, 20)
        )
        assert len(transactions) == 1
        assert transactions[0].amount == 50

    def test_list_with_category_filter(self, cat_repo, tx_repo):
        """Test listing transactions by category."""
        cat1_id = cat_repo.add(Category(name="groceries"))
        cat2_id = cat_repo.add(Category(name="entertainment"))

        tx_repo.add(Transaction(
            amount=100,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat1_id,
        ))
        tx_repo.add(Transaction(
            amount=50,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat2_id,
        ))

        transactions = tx_repo.list_all(category_id=cat1_id)
        assert len(transactions) == 1
        assert transactions[0].category_id == cat1_id

    def test_list_with_type_filter(self, cat_repo, tx_repo):
        """Test listing transactions by type."""
        cat_id = cat_repo.add(Category(name="groceries"))

        tx_repo.add(Transaction(
            amount=100,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=50,
            date=date.today(),
            type=TransactionType.INCOME,
            category_id=cat_id,
        ))

        expenses = tx_repo.list_all(transaction_type="expense")
        assert len(expenses) == 1
        assert expenses[0].type == TransactionType.EXPENSE

        incomes = tx_repo.list_all(transaction_type="income")
        assert len(incomes) == 1
        assert incomes[0].type == TransactionType.INCOME

    def test_list_with_multiple_filters(self, cat_repo, tx_repo):
        """Test listing with multiple filters combined."""
        cat1_id = cat_repo.add(Category(name="groceries"))
        cat2_id = cat_repo.add(Category(name="salary"))

        tx_repo.add(Transaction(
            amount=100,
            date=date(2024, 1, 15),
            type=TransactionType.EXPENSE,
            category_id=cat1_id,
        ))

        tx_repo.add(Transaction(
            amount=5000,
            date=date(2024, 1, 20),
            type=TransactionType.INCOME,
            category_id=cat2_id,
        ))

        tx_repo.add(Transaction(
            amount=150,
            date=date(2024, 2, 10),
            type=TransactionType.EXPENSE,
            category_id=cat1_id,
        ))

        transactions = tx_repo.list_all(
            after=date(2024, 1, 1),
            before=date(2024, 1, 31),
            category_id=cat1_id,
            transaction_type="expense"
        )
        assert len(transactions) == 1
        assert transactions[0].amount == 100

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

    def test_delete_nonexistent(self, tx_repo):
        """Test deleting non-existent transaction."""
        result = tx_repo.delete(999)
        assert result is False