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

    def test_create_category_with_id(self):
        """Test creating a category with an ID."""
        category = Category(name="groceries", id=1)
        assert category.id == 1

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

    def test_from_string_invalid(self):
        """Test error for invalid transaction type."""
        with pytest.raises(ValueError, match="Invalid transaction type"):
            TransactionType.from_string("invalid")