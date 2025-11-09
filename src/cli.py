"""CLI interface for finance tracker."""

import sys
from datetime import date

import click

from src.application.dtos import AddTransactionCommand
from src.application.services import AddTransactionService, CategoryService
from src.infrastructure.database import Database
from src.infrastructure.sqlite_repositories import (
    SQLiteCategoryRepository,
    SQLiteTransactionRepository,
)


@click.group()
def cli() -> None:
    """Finance tracker CLI."""
    pass
@cli.command()
@click.argument("amount", type=float)
@click.option("--type", "-t", required=True, help="Transaction type (income/expense)")
@click.option("--category", "-c", required=True, help="Category name")
@click.option("--note", "-n", default=None, help="Optional note")
@click.option("--date", "-d", "date_str", default=None, help="Date (YYYY-MM-DD)")
def add(amount: float, type: str, category: str, note: str | None, date_str: str | None) -> None:
    """Add a transaction."""
    db = Database()
    db.connect()

    try:
        cat_repo = SQLiteCategoryRepository(db)
        tx_repo = SQLiteTransactionRepository(db)

        cat_service = CategoryService(cat_repo)
        tx_service = AddTransactionService(tx_repo, cat_repo)

        # Parse date
        tx_date = date.today() if date_str is None else date.fromisoformat(date_str)

        # Ensure category exists
        cat_service.ensure_category_exists(category)

        # Create and execute command
        command = AddTransactionCommand(
            amount=amount,
            transaction_type=type,
            category_name=category,
            date=tx_date,
            note=note,
        )

        result = tx_service.execute(command)
        click.echo(f"✅ {result.message}")

    except ValueError as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)
    finally:
        db.close()
@cli.command()
@click.argument("name")
def add_category(name: str) -> None:
    """Add a category."""
    db = Database()
    db.connect()

    try:
        cat_repo = SQLiteCategoryRepository(db)
        cat_service = CategoryService(cat_repo)

        cat_id = cat_service.add_category(name)
        click.echo(f"✅ Category '{name}' added (ID: {cat_id})")

    except ValueError as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)
    finally:
        db.close()


@cli.command()
def list_categories() -> None:
    """List all categories."""
    db = Database()
    db.connect()

    try:
        cat_repo = SQLiteCategoryRepository(db)
        cat_service = CategoryService(cat_repo)

        categories = cat_service.list_categories()

        if not categories:
            click.echo("No categories found.")
        else:
            click.echo("Categories:")
            for name in sorted(categories):
                click.echo(f"  • {name}")

    finally:
        db.close()


if __name__ == "__main__":
    cli()