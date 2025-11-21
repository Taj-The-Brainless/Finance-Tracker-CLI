"""Tests for domain entities."""

import pytest
from datetime import date

from src.domain.entities import Category, Transaction
from src.domain.value_objects import TransactionType


class TestCategory:
    """Tests for Category entity."""

    def test_create_valid_category(self):
        """Test creating a valid category."""
        category = Category(name="groceries")
        assert category.name == "groceries"
        assert category.id is None
        assert category.budget_limit is None

    def test_create_category_with_id(self):
        """Test creating a category with an ID."""
        category = Category(name="groceries", id=1)
        assert category.id == 1

    def test_create_category_with_budget(self):
        """Test creating a category with budget limit."""
        category = Category(name="groceries", budget_limit=200.0)
        assert category.budget_limit == 200.0

    def test_create_category_with_all_fields(self):
        """Test creating category with all fields."""
        category = Category(name="groceries", id=1, budget_limit=150.0)
        assert category.name == "groceries"
        assert category.id == 1
        assert category.budget_limit == 150.0

    def test_validate_empty_name(self):
        """Test validation fails for empty name."""
        category = Category(name="")
        with pytest.raises(ValueError, match="Category name cannot be empty"):
            category.validate()

    def test_validate_whitespace_name(self):
        """Test validation fails for whitespace-only name."""
        category = Category(name="   ")
        with pytest.raises(ValueError, match="Category name cannot be empty"):
            category.validate()

    def test_validate_long_name(self):
        """Test validation fails for name over 100 characters."""
        category = Category(name="x" * 101)
        with pytest.raises(ValueError, match="cannot exceed 100 characters"):
            category.validate()

    def test_validate_negative_budget(self):
        """Test validation fails for negative budget limit."""
        category = Category(name="groceries", budget_limit=-100.0)
        with pytest.raises(ValueError, match="Budget limit must be positive"):
            category.validate()

    def test_validate_zero_budget(self):
        """Test validation fails for zero budget limit."""
        category = Category(name="groceries", budget_limit=0.0)
        with pytest.raises(ValueError, match="Budget limit must be positive"):
            category.validate()

    def test_validate_positive_budget(self):
        """Test validation passes for positive budget."""
        category = Category(name="groceries", budget_limit=100.0)
        category.validate()  

    def test_validate_none_budget(self):
        """Test validation passes for None budget."""
        category = Category(name="groceries", budget_limit=None)
        category.validate()  

    def test_validate_valid_name_with_budget(self):
        """Test validation passes for valid name and budget."""
        category = Category(name="groceries", budget_limit=200.0)
        category.validate() 


class TestTransaction:
    """Tests for Transaction entity."""

    def test_create_valid_transaction(self):
        """Test creating a valid transaction."""
        tx = Transaction(
            amount=100.50,
            date=date(2024, 1, 15),
            type=TransactionType.EXPENSE,
            category_id=1,
        )
        assert tx.amount == 100.50
        assert tx.type == TransactionType.EXPENSE
        assert tx.category_id == 1
        assert tx.note is None
        assert tx.id is None

    def test_create_transaction_with_note(self):
        """Test creating a transaction with a note."""
        tx = Transaction(
            amount=50.0,
            date=date.today(),
            type=TransactionType.INCOME,
            category_id=2,
            note="Salary payment",
        )
        assert tx.note == "Salary payment"

    def test_create_transaction_with_id(self):
        """Test creating transaction with ID."""
        tx = Transaction(
            amount=100.0,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=1,
            id=5,
        )
        assert tx.id == 5

    def test_create_transaction_all_fields(self):
        """Test creating transaction with all fields."""
        tx = Transaction(
            id=10,
            amount=123.45,
            date=date(2024, 6, 15),
            type=TransactionType.INCOME,
            category_id=3,
            note="Test note",
        )
        assert tx.id == 10
        assert tx.amount == 123.45
        assert tx.date == date(2024, 6, 15)
        assert tx.type == TransactionType.INCOME
        assert tx.category_id == 3
        assert tx.note == "Test note"

    def test_validate_negative_amount(self):
        """Test validation fails for negative amount."""
        with pytest.raises(ValueError, match="Amount must be positive"):
            Transaction(
                amount=-50,
                date=date.today(),
                type=TransactionType.EXPENSE,
                category_id=1,
            )

    def test_validate_zero_amount(self):
        """Test validation fails for zero amount."""
        with pytest.raises(ValueError, match="Amount must be positive"):
            Transaction(
                amount=0,
                date=date.today(),
                type=TransactionType.EXPENSE,
                category_id=1,
            )

    def test_validate_long_note(self):
        """Test validation fails for note over 500 characters."""
        with pytest.raises(ValueError, match="Note cannot exceed 500 characters"):
            Transaction(
                amount=50,
                date=date.today(),
                type=TransactionType.EXPENSE,
                category_id=1,
                note="x" * 501,
            )

    def test_validate_exactly_500_char_note(self):
        """Test validation passes for exactly 500 character note."""
        tx = Transaction(
            amount=50,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=1,
            note="x" * 500,
        )
        assert len(tx.note) == 500

    def test_validate_positive_amount(self):
        """Test validation passes for positive amount."""
        tx = Transaction(
            amount=100.5,
            date=date.today(),
            type=TransactionType.EXPENSE,
            category_id=1,
        )
        tx.validate() 

    def test_post_init_calls_validate(self):
        """Test that __post_init__ calls validate."""
        
        with pytest.raises(ValueError, match="Amount must be positive"):
            Transaction(
                amount=-10,
                date=date.today(),
                type=TransactionType.EXPENSE,
                category_id=1,
            )


class TestTransactionType:
    """Tests for TransactionType value object."""

    def test_from_string_income(self):
        """Test creating INCOME from string."""
        tx_type = TransactionType.from_string("income")
        assert tx_type == TransactionType.INCOME

    def test_from_string_expense(self):
        """Test creating EXPENSE from string."""
        tx_type = TransactionType.from_string("expense")
        assert tx_type == TransactionType.EXPENSE

    def test_from_string_case_insensitive(self):
        """Test case insensitive parsing."""
        assert TransactionType.from_string("INCOME") == TransactionType.INCOME
        assert TransactionType.from_string("Expense") == TransactionType.EXPENSE
        assert TransactionType.from_string("InCoMe") == TransactionType.INCOME
        assert TransactionType.from_string("EXPENSE") == TransactionType.EXPENSE

    def test_from_string_invalid(self):
        """Test error for invalid transaction type."""
        with pytest.raises(ValueError, match="Invalid transaction type"):
            TransactionType.from_string("invalid")

    def test_from_string_empty(self):
        """Test error for empty string."""
        with pytest.raises(ValueError, match="Invalid transaction type"):
            TransactionType.from_string("")

    def test_from_string_numeric(self):
        """Test error for numeric string."""
        with pytest.raises(ValueError, match="Invalid transaction type"):
            TransactionType.from_string("123")

    def test_enum_values(self):
        """Test enum values are correct."""
        assert TransactionType.INCOME.value == "income"
        assert TransactionType.EXPENSE.value == "expense"

    def test_enum_members(self):
        """Test all enum members exist."""
        members = list(TransactionType)
        assert len(members) == 2
        assert TransactionType.INCOME in members
        assert TransactionType.EXPENSE in members