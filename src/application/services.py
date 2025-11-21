"""Application services for use case orchestration."""


from datetime import date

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
        
        if command.amount <= 0:
            raise ValueError("Amount must be positive")

        
        try:
            tx_type = TransactionType.from_string(command.transaction_type)
        except ValueError as e:
            raise ValueError(str(e)) from e

        
        category = self.category_repo.get_by_name(command.category_name)
        if category is None:
            raise ValueError(f"Category '{command.category_name}' not found")

        if category.id is None:
            raise RuntimeError("Category ID is None")

        
        budget_warning = None
        if tx_type == TransactionType.EXPENSE and category.budget_limit:
            budget_warning = self._check_budget_warning(
                category.id,
                category.budget_limit,
                command.amount,
                command.date,
            )

        
        transaction = Transaction(
            amount=command.amount,
            date=command.date,
            type=tx_type,
            category_id=category.id,
            note=command.note,
        )

        
        transaction_id = self.transaction_repo.add(transaction)

        
        message = f"Transaction #{transaction_id} added successfully"
        if budget_warning:
            message += f"\n{budget_warning}"

        return TransactionResult(
            transaction_id=transaction_id,
            message=message,
        )

    def _check_budget_warning(
        self,
        category_id: int,
        budget_limit: float,
        new_amount: float,
        transaction_date: date,
    ) -> str | None:
        """
        Check if adding transaction exceeds 80% of monthly budget.

        Args:
            category_id: Category ID
            budget_limit: Monthly budget limit
            new_amount: Amount to be added
            transaction_date: Date of new transaction

        Returns:
            Warning message if threshold exceeded, None otherwise
        """
        
        start_of_month = date(transaction_date.year, transaction_date.month, 1)

       
        monthly_expenses = self.transaction_repo.list_all(
            after=start_of_month,
            category_id=category_id,
            transaction_type="expense",
        )

        
        current_spending = sum(tx.amount for tx in monthly_expenses)
        new_total = current_spending + new_amount

        
        threshold = budget_limit * 0.8
        percentage = (new_total / budget_limit) * 100

        if new_total >= threshold:
            return (
                f"\n*** Budget Warning *** \nThis brings spending to "
                f"${new_total:.2f} ({percentage:.1f}%) of "
                f"${budget_limit:.2f} monthly budget"
            )

        return None
    
class RemoveTransactionService:
    """Service for removing transactions."""

    def __init__(self, transaction_repo: TransactionRepository) -> None:
        """Initialize service."""
        self.transaction_repo = transaction_repo

    def execute(self, transaction_id: int) -> str:
        """
        Remove a transaction.

        Returns success message.
        Raises ValueError if transaction not found.
        """
        
        transaction = self.transaction_repo.get_by_id(transaction_id)
        if transaction is None:
            raise ValueError(f"Transaction #{transaction_id} not found")

        
        deleted = self.transaction_repo.delete(transaction_id)
        if not deleted:
            raise RuntimeError("Failed to delete transaction")

        return f"Transaction #{transaction_id} removed"
    

class ListTransactionsService:
    """Service for listing transactions."""

    def __init__(
        self,
        transaction_repo: TransactionRepository,
        category_repo: CategoryRepository,
    ) -> None:
        """Initialize service."""
        self.transaction_repo = transaction_repo
        self.category_repo = category_repo

    def execute(
        self,
        after: date | None = None,
        before: date | None = None,
        category_name: str | None = None,
        transaction_type: str | None = None,
    ) -> list[dict]:
        """
        List transactions with optional filters.

        Returns list of dicts with transaction details including category name.
        """
        
        category_id = None
        if category_name:
            category = self.category_repo.get_by_name(category_name)
            if category is None:
                raise ValueError(f"Category '{category_name}' not found")
            category_id = category.id

        
        transactions = self.transaction_repo.list_all(
            after=after,
            before=before,
            category_id=category_id,
            transaction_type=transaction_type,
        )

        
        result = []
        for tx in transactions:
            category = self.category_repo.get_by_id(tx.category_id)
            result.append({
                "id": tx.id,
                "amount": tx.amount,
                "date": tx.date,
                "type": tx.type.value,
                "category": category.name if category else "Unknown",
                "note": tx.note,
            })

        return result
    
    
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


        existing = self.category_repo.get_by_name(name)
        if existing is not None:
            raise ValueError(f"Category '{name}' already exists")


        category = Category(name=name)
        category_id = self.category_repo.add(category)

        return category_id


    def remove_category(self, category_name: str, transaction_repo: TransactionRepository) -> str:
        """
        Remove a category.

        Raises ValueError if category not found or has transactions.
        """
        
        category = self.category_repo.get_by_name(category_name)
        if category is None:
            raise ValueError(f"Category '{category_name}' not found")

        if category.id is None:
            raise RuntimeError("Category ID is None")

        
        transactions = transaction_repo.list_all(category_id=category.id)
        if transactions:
            raise ValueError(
                f"Cannot remove category '{category_name}': "
                f"{len(transactions)} transaction(s) still use it"
            )

       
        deleted = self.category_repo.delete(category.id)
        if not deleted:
            raise RuntimeError("Failed to delete category")

        return f"Category '{category_name}' removed"
    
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
    
    def set_budget(self, category_name: str, budget_limit: float) -> str:
        """
        Set budget limit for a category.

        Args:
            category_name: Category name
            budget_limit: Monthly budget limit (or None to remove)

        Returns:
            Success message

        Raises:
            ValueError: If category not found or validation fails
        """
        
        category = self.category_repo.get_by_name(category_name)
        if category is None:
            raise ValueError(f"Category '{category_name}' not found")

        
        category.budget_limit = budget_limit
        category.validate()

        
        self.category_repo.update(category)

        return f"Budget for '{category_name}' set to ${budget_limit:.2f}/month"

    def list_budgets(self, transaction_repo: TransactionRepository) -> list[dict]:
        """
        List all categories with budgets and current spending.

        Args:
            transaction_repo: Transaction repository for calculating spending

        Returns:
            List of budget info dicts
        """

        categories = self.category_repo.list_all()
        today = date.today()
        start_of_month = date(today.year, today.month, 1)

        result = []
        for cat in categories:
            if cat.budget_limit is None:
                continue  

            if cat.id is None:
                continue

            
            monthly_expenses = transaction_repo.list_all(
                after=start_of_month,
                category_id=cat.id,
                transaction_type="expense",
            )
            spent = sum(tx.amount for tx in monthly_expenses)
            percentage = (spent / cat.budget_limit) * 100 if cat.budget_limit > 0 else 0

            result.append({
                "category": cat.name,
                "budget": cat.budget_limit,
                "spent": spent,
                "remaining": cat.budget_limit - spent,
                "percentage": percentage,
            })

        return result
