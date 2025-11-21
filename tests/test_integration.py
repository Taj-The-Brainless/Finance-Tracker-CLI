"""Integration tests for the entire finance tracker system."""

import pytest
from datetime import date, timedelta
from click.testing import CliRunner

from src.cli import cli
from src.infrastructure.database import Database
from src.infrastructure.sqlite_repositories import (
    SQLiteCategoryRepository,
    SQLiteTransactionRepository,
)
from src.domain.entities import Category, Transaction
from src.domain.value_objects import TransactionType

@pytest.fixture
def runner():
    """Create CLI test runner."""
    return CliRunner()

@pytest.fixture
def isolated_db(runner):
    """Use isolated temporary database for tests."""
    with runner.isolated_filesystem():
        yield

class TestCompleteWorkflow:
    """Tests for complete user workflows."""

    def test_basic_expense_tracking_workflow(self, runner, isolated_db):
        """Test a complete expense tracking workflow."""

        runner.invoke(cli, ["add-category", "groceries"])
        runner.invoke(cli, ["add-category", "entertainment"])

        runner.invoke(cli, ["add", "120.50", "-t", "expense", "-c", "groceries", "-n", "Weekly shopping"])
        runner.invoke(cli, ["add", "25.99", "-t", "expense", "-c", "entertainment", "-n", "Movie tickets"])
        runner.invoke(cli, ["add", "3000", "-t", "income", "-c", "salary"])

        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "Found 3 transaction" in result.output
        assert "$120.50" in result.output
        assert "$25.99" in result.output
        assert "$3000" in result.output

        result = runner.invoke(cli, ["list", "--category", "groceries"])
        assert result.exit_code == 0
        assert "Found 1 transaction" in result.output

        result = runner.invoke(cli, ["remove", "1"])
        assert result.exit_code == 0

        result = runner.invoke(cli, ["list"])
        assert "Found 2 transaction" in result.output

    def test_budget_management_workflow(self, runner, isolated_db):
        """Test a complete budget management workflow."""

        runner.invoke(cli, ["add-category", "groceries"])
        result = runner.invoke(cli, ["set-budget", "groceries", "200"])
        assert result.exit_code == 0

        result = runner.invoke(cli, ["view-budgets"])
        assert "0.0%" in result.output


        runner.invoke(cli, ["add", "50", "-t", "expense", "-c", "groceries"])
        result = runner.invoke(cli, ["view-budgets"])
        assert "25.0%" in result.output


        result = runner.invoke(cli, ["add", "120", "-t", "expense", "-c", "groceries"])
        assert "Budget Warning" in result.output
        assert "85.0%" in result.output

        result = runner.invoke(cli, ["view-budgets"])
        assert "85.0%" in result.output


        runner.invoke(cli, ["set-budget", "groceries", "300"])
        result = runner.invoke(cli, ["view-budgets"])

        assert "56." in result.output


    def test_monthly_budget_reset_scenario(self, runner, isolated_db):
        """Test that budgets only count current month."""

        runner.invoke(cli, ["add-category", "groceries"])
        runner.invoke(cli, ["set-budget", "groceries", "200"])

        last_month = date.today().replace(day=1) - timedelta(days=1)
        runner.invoke(cli, [
            "add", "150", "-t", "expense", "-c", "groceries",
            "--date", last_month.isoformat()
        ])

        result = runner.invoke(cli, ["view-budgets"])
        assert "0.0%" in result.output

        runner.invoke(cli, ["add", "100", "-t", "expense", "-c", "groceries"])

        result = runner.invoke(cli, ["view-budgets"])
        assert "50.0%" in result.output

    def test_category_with_transactions_cannot_be_removed(self, runner, isolated_db):
        """Test that category with transactions cannot be removed."""

        runner.invoke(cli, ["add-category", "groceries"])
        runner.invoke(cli, ["add", "100", "-t", "expense", "-c", "groceries"])

        result = runner.invoke(cli, ["remove-category", "groceries"])
        assert result.exit_code == 1
        assert "transaction" in result.output.lower()

        runner.invoke(cli, ["remove", "1"])

        result = runner.invoke(cli, ["remove-category", "groceries"])
        assert result.exit_code == 0
        assert "removed" in result.output

    def test_filtering_transactions_by_multiple_criteria(self, runner, isolated_db):
        """Test complex transaction filtering."""

        runner.invoke(cli, ["add-category", "groceries"])
        runner.invoke(cli, ["add-category", "entertainment"])

        runner.invoke(cli, [
            "add", "100", "-t", "expense", "-c", "groceries",
            "--date", "2024-01-15"
        ])
        runner.invoke(cli, [
            "add", "50", "-t", "expense", "-c", "entertainment",
            "--date", "2024-01-20"
        ])
        runner.invoke(cli, [
            "add", "200", "-t", "income", "-c", "salary",
            "--date", "2024-01-25"
        ])
        runner.invoke(cli, [
            "add", "75", "-t", "expense", "-c", "groceries",
            "--date", "2024-02-10"
        ])

        result = runner.invoke(cli, [
            "list",
            "--after", "2024-01-01",
            "--before", "2024-01-31"
        ])
        assert "Found 3 transaction" in result.output

        result = runner.invoke(cli, ["list", "--category", "groceries"])
        assert "Found 2 transaction" in result.output

        result = runner.invoke(cli, ["list", "--type", "expense"])
        assert "Found 3 transaction" in result.output

    def test_auto_create_category_on_transaction(self, runner, isolated_db):
        """Test that adding transaction auto-creates category."""

        result = runner.invoke(cli, [
            "add", "50", "-t", "expense", "-c", "new_category"
        ])
        assert result.exit_code == 0

        result = runner.invoke(cli, ["list-categories"])
        assert "new_category" in result.output

        result = runner.invoke(cli, ["list"])
        assert "Found 1 transaction" in result.output

class TestDatabasePersistence:
    """Tests for database persistence across sessions."""

    def test_data_persists_across_connections(self, runner, isolated_db):
        """Test that data persists when database is closed and reopened."""

        runner.invoke(cli, ["add-category", "groceries"])
        runner.invoke(cli, ["add", "100", "-t", "expense", "-c", "groceries"])

        result = runner.invoke(cli, ["list-categories"])
        assert "groceries" in result.output

        result = runner.invoke(cli, ["list"])
        assert "Found 1 transaction" in result.output

    def test_database_schema_creation(self):
        """Test that database schema is created correctly."""
        with Database(":memory:") as db:
            cursor = db.get_cursor()

            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]

            assert "categories" in tables
            assert "transactions" in tables

            cursor.execute("PRAGMA table_info(categories)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}
            assert "id" in columns
            assert "name" in columns
            assert "budget_limit" in columns

            cursor.execute("PRAGMA table_info(transactions)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}
            assert "id" in columns
            assert "amount" in columns
            assert "date" in columns
            assert "type" in columns
            assert "category_id" in columns
            assert "note" in columns

class TestErrorHandling:
    """Tests for error handling throughout the system."""

    def test_invalid_date_format(self, runner, isolated_db):
        """Test handling of invalid date format."""
        runner.invoke(cli, ["add-category", "groceries"])

        result = runner.invoke(cli, [
            "add", "100", "-t", "expense", "-c", "groceries",
            "--date", "invalid-date"
        ])

        assert result.exit_code == 1

    def test_invalid_amount_format(self, runner, isolated_db):
        """Test handling of invalid amount format."""
        runner.invoke(cli, ["add-category", "groceries"])

        result = runner.invoke(cli, [
            "add", "not-a-number", "-t", "expense", "-c", "groceries"
        ])

        assert result.exit_code != 0

    def test_database_connection_context_manager(self):
        """Test that database context manager works correctly."""

        with Database(":memory:") as db:
            assert db.connection is not None
            cursor = db.get_cursor()
            cursor.execute("SELECT 1")
            assert cursor.fetchone()[0] == 1

        assert db.connection is None

    def test_repository_error_on_invalid_data(self):
        """Test that repositories handle invalid data correctly."""
        with Database(":memory:") as db:
            repo = SQLiteCategoryRepository(db)

            category = Category(name="")
            with pytest.raises(ValueError):
                repo.add(category)

class TestPerformance:
    """Basic performance tests."""

    def test_many_transactions(self, runner, isolated_db):
        """Test handling many transactions."""
        runner.invoke(cli, ["add-category", "groceries"])

        for i in range(100):
            runner.invoke(cli, [
                "add", str(10 + i), "-t", "expense", "-c", "groceries"
            ])

        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "Found 100 transaction" in result.output

    def test_many_categories(self, runner, isolated_db):
        """Test handling many categories."""

        for i in range(50):
            runner.invoke(cli, ["add-category", f"category_{i}"])

        result = runner.invoke(cli, ["list-categories"])
        assert result.exit_code == 0
        assert "category_0" in result.output
        assert "category_49" in result.output

class TestDataIntegrity:
    """Tests for data integrity constraints."""

    def test_unique_category_names(self, runner, isolated_db):
        """Test that category names must be unique."""
        runner.invoke(cli, ["add-category", "groceries"])

        result = runner.invoke(cli, ["add-category", "groceries"])
        assert result.exit_code == 1
        assert "already exists" in result.output.lower()

    def test_transaction_references_valid_category(self):
        """Test that transactions must reference valid categories."""
        with Database(":memory:") as db:
            cat_repo = SQLiteCategoryRepository(db)
            tx_repo = SQLiteTransactionRepository(db)

            cat_id = cat_repo.add(Category(name="groceries"))

            from src.domain.entities import Transaction
            from src.domain.value_objects import TransactionType

            tx = Transaction(
                amount=100.0,
                date=date.today(),
                type=TransactionType.EXPENSE,
                category_id=cat_id,
            )
            tx_id = tx_repo.add(tx)
            assert tx_id > 0

    def test_budget_data_integrity(self, runner, isolated_db):
        """Test that budget data remains consistent."""

        runner.invoke(cli, ["add-category", "groceries"])
        runner.invoke(cli, ["set-budget", "groceries", "200"])

        runner.invoke(cli, ["add", "100", "-t", "expense", "-c", "groceries"])

        result = runner.invoke(cli, ["view-budgets"])
        assert "$100.00 / $200.00" in result.output
        assert "50.0%" in result.output

        runner.invoke(cli, ["set-budget", "groceries", "300"])

        result = runner.invoke(cli, ["view-budgets"])
        assert "$100.00 / $300.00" in result.output
        assert "33." in result.output