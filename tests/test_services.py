"""Tests for application services."""

import pytest
from datetime import date, timedelta

from src.application.dtos import AddTransactionCommand, TransactionResult
from src.application.services import (
    AddTransactionService,
    CategoryService,
    ListTransactionsService,
    RemoveTransactionService,
)
from src.domain.entities import Category, Transaction
from src.domain.value_objects import TransactionType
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

    def test_set_budget(self, cat_service):
        """Test setting budget for category."""
        cat_service.add_category("groceries")
        
        message = cat_service.set_budget("groceries", 200.0)
        
        assert "200.00/month" in message

    def test_set_budget_updates_existing(self, cat_service):
        """Test updating existing budget."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)
        
        message = cat_service.set_budget("groceries", 300.0)
        
        assert "300.00/month" in message

    def test_set_budget_nonexistent_category(self, cat_service):
        """Test setting budget for non-existent category."""
        with pytest.raises(ValueError, match="not found"):
            cat_service.set_budget("nonexistent", 200.0)

    def test_set_budget_negative(self, cat_service):
        """Test setting negative budget fails."""
        cat_service.add_category("groceries")
        
        with pytest.raises(ValueError, match="Budget limit must be positive"):
            cat_service.set_budget("groceries", -100.0)

    def test_set_budget_zero(self, cat_service):
        """Test setting zero budget fails."""
        cat_service.add_category("groceries")
        
        with pytest.raises(ValueError, match="Budget limit must be positive"):
            cat_service.set_budget("groceries", 0.0)

    def test_list_budgets_empty(self, cat_service, tx_repo):
        """Test listing budgets when none set."""
        cat_service.add_category("groceries")
        
        budgets = cat_service.list_budgets(tx_repo)
        
        assert len(budgets) == 0

    def test_list_budgets_with_spending(self, cat_service, cat_repo, tx_repo):
        """Test listing budgets with transactions."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)
        
        category = cat_repo.get_by_name("groceries")
        
        tx = Transaction(
            amount=50.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=category.id,
        )
        tx_repo.add(tx)
        
        budgets = cat_service.list_budgets(tx_repo)
        
        assert len(budgets) == 1
        assert budgets[0]["spent"] == 50.0
        assert budgets[0]["remaining"] == 150.0
        assert budgets[0]["percentage"] == 25.0

    def test_list_budgets_only_current_month(self, cat_service, cat_repo, tx_repo):
        """Test list_budgets only counts current month."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)
        
        category = cat_repo.get_by_name("groceries")
        
        
        last_month = date.today().replace(day=1) - timedelta(days=1)
        tx1 = Transaction(
            amount=100.0,
            date=last_month,
            type=TransactionType.EXPENSE,
            category_id=category.id,
        )
        tx_repo.add(tx1)
        
        
        tx2 = Transaction(
            amount=50.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=category.id,
        )
        tx_repo.add(tx2)
        
        budgets = cat_service.list_budgets(tx_repo)
        
        
        assert budgets[0]["spent"] == 50.0

    def test_remove_category_success(self, cat_service, tx_repo):
        """Test removing category without transactions."""
        cat_service.add_category("groceries")
        
        message = cat_service.remove_category("groceries", tx_repo)
        
        assert "removed" in message
        categories = cat_service.list_categories()
        assert "groceries" not in categories

    def test_remove_category_with_transactions(self, cat_service, cat_repo, tx_repo):
        """Test removing category with transactions fails."""
        cat_service.add_category("groceries")
        
        category = cat_repo.get_by_name("groceries")
        tx = Transaction(
            amount=100.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=category.id,
        )
        tx_repo.add(tx)
        
        with pytest.raises(ValueError, match="transaction.*still use it"):
            cat_service.remove_category("groceries", tx_repo)

    def test_remove_category_nonexistent(self, cat_service, tx_repo):
        """Test removing non-existent category fails."""
        with pytest.raises(ValueError, match="not found"):
            cat_service.remove_category("nonexistent", tx_repo)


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

    def test_add_transaction_zero_amount(self, tx_service, cat_service):
        """Test adding transaction with zero amount fails."""
        cat_service.add_category("groceries")
        
        command = AddTransactionCommand(
            amount=0,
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

    def test_add_transaction_with_budget_warning(self, tx_service, cat_service):
        """Test budget warning at 80% threshold."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)
        
        command = AddTransactionCommand(
            amount=160.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        
        result = tx_service.execute(command)
        
        assert "Budget Warning" in result.message
        assert "80.0%" in result.message

    def test_add_transaction_no_warning_under_80(self, tx_service, cat_service):
        """Test no warning under 80% threshold."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)
        
        command = AddTransactionCommand(
            amount=100.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        
        result = tx_service.execute(command)
        
        assert "Budget Warning" not in result.message

    def test_add_transaction_no_warning_for_income(self, tx_service, cat_service):
        """Test no budget warning for income."""
        cat_service.add_category("salary")
        cat_service.set_budget("salary", 1000.0)
        
        command = AddTransactionCommand(
            amount=5000.0,
            transaction_type="income",
            category_name="salary",
            date=date.today(),
        )
        
        result = tx_service.execute(command)
        
        assert "Budget Warning" not in result.message

    def test_add_transaction_no_warning_no_budget(self, tx_service, cat_service):
        """Test no warning when category has no budget."""
        cat_service.add_category("groceries")
        
        command = AddTransactionCommand(
            amount=1000.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        
        result = tx_service.execute(command)
        
        assert "Budget Warning" not in result.message


class TestListTransactionsService:
    """Tests for ListTransactionsService."""

    def test_list_empty(self, cat_repo, tx_repo):
        """Test listing when no transactions exist."""
        service = ListTransactionsService(tx_repo, cat_repo)
        
        transactions = service.execute()
        
        assert transactions == []

    def test_list_all_transactions(self, cat_repo, tx_repo):
        """Test listing all transactions."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx_repo.add(Transaction(
            amount=100.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=50.0,
            date=date.today(),
            type=TransactionType.INCOME,
            category_id=cat_id,
        ))
        
        service = ListTransactionsService(tx_repo, cat_repo)
        transactions = service.execute()
        
        assert len(transactions) == 2

    def test_list_includes_category_name(self, cat_repo, tx_repo):
        """Test that list includes enriched category name."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx_repo.add(Transaction(
            amount=100.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        
        service = ListTransactionsService(tx_repo, cat_repo)
        transactions = service.execute()
        
        assert transactions[0]["category"] == "groceries"

    def test_list_with_date_filter(self, cat_repo, tx_repo):
        """Test listing with date filter."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx_repo.add(Transaction(
            amount=100.0,
            date=date(2024, 1, 10),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=50.0,
            date=date(2024, 1, 20),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        
        service = ListTransactionsService(tx_repo, cat_repo)
        transactions = service.execute(after=date(2024, 1, 15))
        
        assert len(transactions) == 1
        assert transactions[0]["amount"] == 50.0

    def test_list_with_category_filter(self, cat_repo, tx_repo):
        """Test listing with category name filter."""
        cat1_id = cat_repo.add(Category(name="groceries"))
        cat2_id = cat_repo.add(Category(name="entertainment"))
        
        tx_repo.add(Transaction(
            amount=100.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat1_id,
        ))
        tx_repo.add(Transaction(
            amount=50.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat2_id,
        ))
        
        service = ListTransactionsService(tx_repo, cat_repo)
        transactions = service.execute(category_name="groceries")
        
        assert len(transactions) == 1
        assert transactions[0]["category"] == "groceries"

    def test_list_with_category_filter_not_found(self, cat_repo, tx_repo):
        """Test filtering by non-existent category fails."""
        service = ListTransactionsService(tx_repo, cat_repo)
        
        with pytest.raises(ValueError, match="not found"):
            service.execute(category_name="nonexistent")

    def test_list_with_type_filter(self, cat_repo, tx_repo):
        """Test listing with type filter."""
        cat_id = cat_repo.add(Category(name="mixed"))
        
        tx_repo.add(Transaction(
            amount=100.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        ))
        tx_repo.add(Transaction(
            amount=50.0,
            date=date.today(),
            type=TransactionType.INCOME,
            category_id=cat_id,
        ))
        
        service = ListTransactionsService(tx_repo, cat_repo)
        expenses = service.execute(transaction_type="expense")
        
        assert len(expenses) == 1
        assert expenses[0]["type"] == "expense"


class TestRemoveTransactionService:
    """Tests for RemoveTransactionService."""

    def test_remove_transaction_success(self, cat_repo, tx_repo):
        """Test removing a transaction."""
        cat_id = cat_repo.add(Category(name="groceries"))
        
        tx = Transaction(
            amount=100.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=cat_id,
        )
        tx_id = tx_repo.add(tx)
        
        service = RemoveTransactionService(tx_repo)
        message = service.execute(tx_id)
        
        assert "removed" in message
        assert tx_repo.get_by_id(tx_id) is None

    def test_remove_nonexistent_transaction(self, tx_repo):
        """Test removing non-existent transaction fails."""
        service = RemoveTransactionService(tx_repo)
        
        with pytest.raises(ValueError, match="not found"):
            service.execute(999)


class TestTransactionResult:
    """Tests for TransactionResult DTO."""

    def test_create_transaction_result(self):
        """Test creating transaction result."""
        result = TransactionResult(
            transaction_id=1,
            message="Transaction #1 added successfully"
        )
        
        assert result.transaction_id == 1
        assert result.message == "Transaction #1 added successfully"


class TestAddTransactionCommand:
    """Tests for AddTransactionCommand DTO."""

    def test_create_command(self):
        """Test creating add transaction command."""
        command = AddTransactionCommand(
            amount=100.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
            note="Test"
        )
        
        assert command.amount == 100.0
        assert command.transaction_type == "expense"
        assert command.category_name == "groceries"
        assert command.note == "Test"

    def test_create_command_without_note(self):
        """Test creating command without note."""
        command = AddTransactionCommand(
            amount=100.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        
        assert command.note is None