"""Tests for budget feature."""

import pytest
from datetime import date, timedelta

from src.domain.entities import Category, Transaction
from src.domain.value_objects import TransactionType
from src.application.dtos import AddTransactionCommand
from src.application.services import AddTransactionService, CategoryService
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

class TestCategoryWithBudget:
    """Tests for Category entity with budget_limit."""

    def test_create_category_with_budget(self):
        """Test creating category with budget limit."""
        category = Category(name="groceries", budget_limit=200.0)
        assert category.name == "groceries"
        assert category.budget_limit == 200.0

    def test_create_category_without_budget(self):
        """Test creating category without budget limit."""
        category = Category(name="groceries")
        assert category.budget_limit is None

    def test_validate_positive_budget(self):
        """Test validation accepts positive budget."""
        category = Category(name="groceries", budget_limit=100.0)
        category.validate()  

    def test_validate_negative_budget(self):
        """Test validation fails for negative budget."""
        category = Category(name="groceries", budget_limit=-100.0)
        with pytest.raises(ValueError, match="Budget limit must be positive"):
            category.validate()

    def test_validate_zero_budget(self):
        """Test validation fails for zero budget."""
        category = Category(name="groceries", budget_limit=0)
        with pytest.raises(ValueError, match="Budget limit must be positive"):
            category.validate()

class TestCategoryRepositoryWithBudget:
    """Tests for CategoryRepository with budget_limit field."""

    def test_add_category_with_budget(self, cat_repo):
        """Test adding category with budget limit."""
        category = Category(name="groceries", budget_limit=200.0)
        cat_id = cat_repo.add(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved is not None
        assert retrieved.budget_limit == 200.0

    def test_add_category_without_budget(self, cat_repo):
        """Test adding category without budget limit."""
        category = Category(name="groceries")
        cat_id = cat_repo.add(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved is not None
        assert retrieved.budget_limit is None

    def test_update_category_budget(self, cat_repo):
        """Test updating category budget limit."""
        category = Category(name="groceries", budget_limit=200.0)
        cat_id = cat_repo.add(category)

        category.id = cat_id
        category.budget_limit = 300.0
        cat_repo.update(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved.budget_limit == 300.0

    def test_remove_category_budget(self, cat_repo):
        """Test removing budget from category."""
        category = Category(name="groceries", budget_limit=200.0)
        cat_id = cat_repo.add(category)

        category.id = cat_id
        category.budget_limit = None
        cat_repo.update(category)

        retrieved = cat_repo.get_by_id(cat_id)
        assert retrieved.budget_limit is None

class TestCategoryServiceBudget:
    """Tests for CategoryService budget methods."""

    def test_set_budget(self, cat_service):
        """Test setting budget for a category."""
        cat_service.add_category("groceries")

        message = cat_service.set_budget("groceries", 200.0)

        assert "set to $200.00/month" in message

    def test_set_budget_updates_existing(self, cat_service):
        """Test updating existing budget."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)

        message = cat_service.set_budget("groceries", 300.0)

        assert "set to $300.00/month" in message

    def test_set_budget_nonexistent_category(self, cat_service):
        """Test setting budget for non-existent category fails."""
        with pytest.raises(ValueError, match="not found"):
            cat_service.set_budget("nonexistent", 200.0)

    def test_set_budget_negative_amount(self, cat_service):
        """Test setting negative budget fails."""
        cat_service.add_category("groceries")

        with pytest.raises(ValueError, match="Budget limit must be positive"):
            cat_service.set_budget("groceries", -100.0)

    def test_list_budgets_empty(self, cat_service, tx_repo):
        """Test listing budgets when none set."""
        cat_service.add_category("groceries")

        budgets = cat_service.list_budgets(tx_repo)

        assert len(budgets) == 0

    def test_list_budgets_with_no_spending(self, cat_service, tx_repo):
        """Test listing budgets with no transactions."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)

        budgets = cat_service.list_budgets(tx_repo)

        assert len(budgets) == 1
        assert budgets[0]["category"] == "groceries"
        assert budgets[0]["budget"] == 200.0
        assert budgets[0]["spent"] == 0.0
        assert budgets[0]["remaining"] == 200.0
        assert budgets[0]["percentage"] == 0.0

    def test_list_budgets_with_spending(self, cat_service, cat_repo, tx_repo):
        """Test listing budgets with transactions."""

        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)

        category = cat_repo.get_by_name("groceries")

        tx1 = Transaction(
            amount=50.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=category.id,
        )
        tx_repo.add(tx1)

        budgets = cat_service.list_budgets(tx_repo)

        assert len(budgets) == 1
        assert budgets[0]["spent"] == 50.0
        assert budgets[0]["remaining"] == 150.0
        assert budgets[0]["percentage"] == 25.0

    def test_list_budgets_multiple_categories(self, cat_service, cat_repo, tx_repo):
        """Test listing multiple budgets."""
        cat_service.add_category("groceries")
        cat_service.add_category("entertainment")
        cat_service.set_budget("groceries", 200.0)
        cat_service.set_budget("entertainment", 100.0)

        budgets = cat_service.list_budgets(tx_repo)

        assert len(budgets) == 2
        names = [b["category"] for b in budgets]
        assert "groceries" in names
        assert "entertainment" in names

    def test_list_budgets_skips_categories_without_budget(self, cat_service, tx_repo):
        """Test that list_budgets only shows categories with budgets."""
        cat_service.add_category("groceries")
        cat_service.add_category("entertainment")
        cat_service.set_budget("groceries", 200.0)

        budgets = cat_service.list_budgets(tx_repo)

        assert len(budgets) == 1
        assert budgets[0]["category"] == "groceries"

class TestBudgetWarning:
    """Tests for budget warning functionality."""

    def test_no_warning_under_threshold(self, tx_service, cat_service):
        """Test no warning when under 80% threshold."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)

        command = AddTransactionCommand(
            amount=50.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" not in result.message
        assert "warning" not in result.message.lower()

    def test_warning_at_80_percent(self, tx_service, cat_service):
        """Test warning when hitting 80% threshold."""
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

    def test_warning_over_80_percent(self, tx_service, cat_service):
        """Test warning when exceeding 80% threshold."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)

        command1 = AddTransactionCommand(
            amount=100.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        tx_service.execute(command1)

        command2 = AddTransactionCommand(
            amount=70.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command2)

        assert "Budget Warning" in result.message
        assert "85.0%" in result.message

    def test_warning_over_100_percent(self, tx_service, cat_service):
        """Test warning still works when exceeding 100%."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 100.0)

        command1 = AddTransactionCommand(
            amount=80.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        tx_service.execute(command1)

        command2 = AddTransactionCommand(
            amount=50.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command2)

        assert "Budget Warning" in result.message
        assert "130.0%" in result.message

    def test_no_warning_for_income(self, tx_service, cat_service):
        """Test no warning for income transactions."""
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

    def test_no_warning_for_category_without_budget(self, tx_service, cat_service):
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

    def test_warning_calculation_monthly(self, tx_service, cat_service):
        """Test warning only considers current month."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)

        last_month = date.today().replace(day=1) - timedelta(days=1)
        command1 = AddTransactionCommand(
            amount=150.0,
            transaction_type="expense",
            category_name="groceries",
            date=last_month,
        )
        tx_service.execute(command1)

        command2 = AddTransactionCommand(
            amount=50.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command2)

        assert "Budget Warning" not in result.message

    def test_warning_with_multiple_transactions_same_month(self, tx_service, cat_service):
        """Test warning considers all transactions in current month."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 200.0)

        for amount in [30.0, 40.0, 50.0]:
            command = AddTransactionCommand(
                amount=amount,
                transaction_type="expense",
                category_name="groceries",
                date=date.today(),
            )
            tx_service.execute(command)

        command = AddTransactionCommand(
            amount=50.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" in result.message

    def test_transaction_still_added_with_warning(self, tx_service, tx_repo, cat_service):
        """Test transaction is still added even with warning."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 100.0)

        command = AddTransactionCommand(
            amount=90.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" in result.message

        tx = tx_repo.get_by_id(result.transaction_id)
        assert tx is not None
        assert tx.amount == 90.0

class TestBudgetEdgeCases:
    """Tests for edge cases in budget feature."""

    def test_exactly_80_percent(self, tx_service, cat_service):
        """Test warning at exactly 80.0%."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 100.0)

        command = AddTransactionCommand(
            amount=80.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" in result.message
        assert "80.0%" in result.message

    def test_just_under_80_percent(self, tx_service, cat_service):
        """Test no warning at 79.9%."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 1000.0)

        command = AddTransactionCommand(
            amount=799.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" not in result.message

    def test_multiple_categories_independent(self, tx_service, cat_service):
        """Test budgets for different categories are independent."""
        cat_service.add_category("groceries")
        cat_service.add_category("entertainment")
        cat_service.set_budget("groceries", 100.0)
        cat_service.set_budget("entertainment", 50.0)

        command1 = AddTransactionCommand(
            amount=90.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        result1 = tx_service.execute(command1)
        assert "***" in result1.message

        command2 = AddTransactionCommand(
            amount=20.0,
            transaction_type="expense",
            category_name="entertainment",
            date=date.today(),
        )
        result2 = tx_service.execute(command2)
        assert "***" not in result2.message

    def test_budget_with_floating_point(self, tx_service, cat_service):
        """Test budget calculation with decimal amounts."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 100.50)

        command1 = AddTransactionCommand(
            amount=50.25,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        tx_service.execute(command1)

        command2 = AddTransactionCommand(
            amount=30.50,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )
        result = tx_service.execute(command2)

        assert "Budget Warning" in result.message

    def test_warning_message_format(self, tx_service, cat_service):
        """Test that warning message has correct format."""
        cat_service.add_category("groceries")
        cat_service.set_budget("groceries", 100.0)

        command = AddTransactionCommand(
            amount=85.0,
            transaction_type="expense",
            category_name="groceries",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" in result.message
        assert "$85.00" in result.message
        assert "$100.00" in result.message
        assert "85.0%" in result.message
        assert "monthly budget" in result.message

    def test_very_small_budget(self, tx_service, cat_service):
        """Test budget with very small amount."""
        cat_service.add_category("coffee")
        cat_service.set_budget("coffee", 10.0)

        command = AddTransactionCommand(
            amount=8.5,
            transaction_type="expense",
            category_name="coffee",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" in result.message
        assert "85.0%" in result.message

    def test_very_large_budget(self, tx_service, cat_service):
        """Test budget with very large amount."""
        cat_service.add_category("investment")
        cat_service.set_budget("investment", 100000.0)

        command = AddTransactionCommand(
            amount=85000.0,
            transaction_type="expense",
            category_name="investment",
            date=date.today(),
        )

        result = tx_service.execute(command)

        assert "Budget Warning" in result.message
        assert "85.0%" in result.message