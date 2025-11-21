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

        
        tx_date = date.today() if date_str is None else date.fromisoformat(date_str)

        
        cat_service.ensure_category_exists(category)

       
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

@cli.command()
@click.option("--after", default=None, help="Show transactions after date (YYYY-MM-DD)")
@click.option("--before", default=None, help="Show transactions before date (YYYY-MM-DD)")
@click.option("--category", "-c", default=None, help="Filter by category")
@click.option("--type", "-t", default=None, help="Filter by type (income/expense)")
def list(after: str | None, before: str | None, category: str | None, type: str | None) -> None:
    """List transactions with optional filters."""
    db = Database()
    db.connect()

    try:
        cat_repo = SQLiteCategoryRepository(db)
        tx_repo = SQLiteTransactionRepository(db)

        
        from src.application.services import ListTransactionsService
        service = ListTransactionsService(tx_repo, cat_repo)

        
        after_date = None if after is None else date.fromisoformat(after)
        before_date = None if before is None else date.fromisoformat(before)

        
        transactions = service.execute(
            after=after_date,
            before=before_date,
            category_name=category,
            transaction_type=type,
        )

        # Display results
        if not transactions:
            click.echo("No transactions found.")
        else:
            click.echo(f"Found {len(transactions)} transaction(s):\n")
            for tx in transactions:
                note_str = f" - {tx['note']}" if tx['note'] else ""
                click.echo(
                    f"#{tx['id']}: ${tx['amount']:.2f} ({tx['type']}) "
                    f"on {tx['date']} [{tx['category']}]{note_str}"
                )

    except ValueError as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)
    finally:
        db.close()

@cli.command()
@click.argument("transaction_id", type=int)
def remove(transaction_id: int) -> None:
    """Remove a transaction by ID."""
    db = Database()
    db.connect()

    try:
        tx_repo = SQLiteTransactionRepository(db)

        from src.application.services import RemoveTransactionService
        service = RemoveTransactionService(tx_repo)

        message = service.execute(transaction_id)
        click.echo(f"✅ {message}")

    except ValueError as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)
    finally:
        db.close()

@cli.command()
@click.argument("name")
def remove_category(name: str) -> None:
    """Remove a category (only if no transactions use it)."""
    db = Database()
    db.connect()

    try:
        cat_repo = SQLiteCategoryRepository(db)
        tx_repo = SQLiteTransactionRepository(db)

        cat_service = CategoryService(cat_repo)

        message = cat_service.remove_category(name, tx_repo)
        click.echo(f"✅ {message}")

    except ValueError as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)
    finally:
        db.close()

@cli.command()
@click.argument("category")
@click.argument("limit", type=float)
def set_budget(category: str, limit: float) -> None:
    """Set monthly budget limit for a category."""
    db = Database()
    db.connect()

    try:
        cat_repo = SQLiteCategoryRepository(db)
        cat_service = CategoryService(cat_repo)

        message = cat_service.set_budget(category, limit)
        click.echo(f"✅ {message}")

    except ValueError as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)
    finally:
        db.close()

@cli.command()
def view_budgets() -> None:
    """View budget status for all categories."""
    db = Database()
    db.connect()

    try:
        cat_repo = SQLiteCategoryRepository(db)
        tx_repo = SQLiteTransactionRepository(db)

        cat_service = CategoryService(cat_repo)
        budgets = cat_service.list_budgets(tx_repo)

        if not budgets:
            click.echo("No budgets set.")
        else:
            click.echo("Budget Status (This Month):\n")
            for b in budgets:
                # Visual indicator
                if b["percentage"] >= 100:
                    status = "red"
                elif b["percentage"] >= 80:
                    status = "yellow"
                else:
                    status = "green"
                mesg = f"${b['remaining']:.2f} remaining"
                if b["spent"] > b["budget"]:
                    mesg = f"Over budget by ${-b['remaining']:.2f}"
                
                styled_message = click.style(mesg, fg=status)

                click.echo(
                    f"{b['category']}: "
                    f"${b['spent']:.2f} / ${b['budget']:.2f} "
                    f"({b['percentage']:.1f}%) - "
                    f"{styled_message}"
                )

    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)
    finally:
        db.close()
        
if __name__ == "__main__":
    cli()