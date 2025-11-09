"""Application services for use case orchestration."""


from src.domain.entities import Transaction
from src.domain.repositories import CategoryRepository, TransactionRepository
from src.domain.value_objects import TransactionType

from .dtos import AddTransactionCommand, TransactionResult


class AddTransactionService:
    """Service for adding transactions."""

    def __init__(
        self,
        transaction_repo: TransactionRepository,
        category_repo: CategoryRepository,
    ) -> None:
        """
        Initialize service.

        Args:
            transaction_repo: Transaction repository
            category_repo: Category repository
        """
        self.transaction_repo = transaction_repo
        self.category_repo = category_repo

    def execute(self, command: AddTransactionCommand) -> TransactionResult:
        """
        Add a new transaction.

        Args:
            command: Command containing transaction data

        Returns:
            Result with transaction ID and success message

        Raises:
            ValueError: If validation fails or category not found
        """
        # Validate amount
        if command.amount <= 0:
            raise ValueError("Amount must be positive")

        # Validate and parse transaction type
        try:
            tx_type = TransactionType.from_string(command.transaction_type)
        except ValueError as e:
            raise ValueError(str(e)) from e

        # Check category exists
        category = self.category_repo.get_by_name(command.category_name)
        if category is None:
            raise ValueError(f"Category '{command.category_name}' not found")

        if category.id is None:
            raise RuntimeError("Category ID is None")

        # Create transaction entity
        transaction = Transaction(
            amount=command.amount,
            date=command.date,
            type=tx_type,
            category_id=category.id,
            note=command.note,
        )

        # Persist transaction
        transaction_id = self.transaction_repo.add(transaction)

        return TransactionResult(
            transaction_id=transaction_id,
            message=f"Transaction #{transaction_id} added successfully",
        )


class CategoryService:
    """Service for category management."""

    def __init__(self, category_repo: CategoryRepository) -> None:
        """
        Initialize service.

        Args:
            category_repo: Category repository
        """
        self.category_repo = category_repo

    def add_category(self, name: str) -> int:
        """
        Add a new category.

        Args:
            name: Category name

        Returns:
            Generated category ID

        Raises:
            ValueError: If category name is invalid or already exists
        """
        from src.domain.entities import Category

        # Check if category already exists
        existing = self.category_repo.get_by_name(name)
        if existing is not None:
            raise ValueError(f"Category '{name}' already exists")

        # Create and save category
        category = Category(name=name)
        category_id = self.category_repo.add(category)

        return category_id

    def list_categories(self) -> list[str]:
        """
        List all category names.

        Returns:
            List of category names
        """
        categories = self.category_repo.list_all()
        return [cat.name for cat in categories]

    def ensure_category_exists(self, name: str) -> int:
        """
        Ensure a category exists, creating it if necessary.

        Args:
            name: Category name

        Returns:
            Category ID (existing or newly created)
        """
        existing = self.category_repo.get_by_name(name)
        if existing is not None:
            if existing.id is None:
                raise RuntimeError("Category ID is None")
            return existing.id

        return self.add_category(name)