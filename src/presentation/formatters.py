"""Output formatters for CLI."""

from src.domain.entities import Transaction


def format_success(message: str) -> str:
    """
    Format success message.

    Args:
        message: Success message

    Returns:
        Formatted success message
    """
    return f"✅ {message}"


def format_error(message: str) -> str:
    """
    Format error message.

    Args:
        message: Error message

    Returns:
        Formatted error message
    """
    return f"❌ Error: {message}"


def format_transaction(transaction: Transaction) -> str:
    """
    Format a transaction for display.

    Args:
        transaction: Transaction to format

    Returns:
        Formatted transaction string
    """
    note_str = f" - {transaction.note}" if transaction.note else ""
    return (
        f"Transaction #{transaction.id}: "
        f"${transaction.amount:.2f} ({transaction.type.value}) "
        f"on {transaction.date}{note_str}"
    )