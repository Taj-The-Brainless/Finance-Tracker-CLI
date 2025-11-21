# Finance Tracker CLI

A command-line personal finance tracker built with Python and SQLite.

## Setup

### Prerequisites
- Python 3.12+
- uv package manager

### Installation

```bash
# Clone repository
cd lab02-TAJ-THE-BRAINLESS

# Install dependencies
uv sync

# Activate virtual environment
source .venv/bin/activate  # Mac/Linux
# OR
.venv\Scripts\activate     # Windows
```

## Backend

**Database:** SQLite (file-based)
- Default location: `finance_tracker.db` (created automatically)
- In-memory option available for testing
- No external database server required

## Usage

### Category Commands

```bash
# Add a category
python3 -m src.cli add-category groceries
python3 -m src.cli add-category salary

# List all categories
python3 -m src.cli list-categories

# Remove a category (only if no transactions use it)
python3 -m src.cli remove-category groceries
```

### Transaction Commands

```bash
# Add a transaction
python3 -m src.cli add 120.50 -t expense -c groceries

# Add with note
python3 -m src.cli add 50 -t income -c salary --note "Freelance payment"

# Add with specific date
python3 -m src.cli add 25.99 -t expense -c entertainment --date 2024-01-15

# List all transactions
python3 -m src.cli list

# Filter by category
python3 -m src.cli list --category groceries

# Filter by type
python3 -m src.cli list --type expense

# Filter by date range
python3 -m src.cli list --after 2024-01-01 --before 2024-01-31

# Remove a transaction by ID
python3 -m src.cli remove 1
```

**Transaction Options:**
- `amount` (required): Transaction amount
- `-t, --type` (required): `income` or `expense`
- `-c, --category` (required): Category name (auto-created if doesn't exist)
- `-n, --note` (optional): Note/description
- `-d, --date` (optional): Date in YYYY-MM-DD format (default: today)

### Budget Commands

```bash
# Set monthly budget for a category
python3 -m src.cli set-budget groceries 200
python3 -m src.cli set-budget entertainment 100

# View all budgets with current spending
python3 -m src.cli view-budgets
```

**Budget Features:**
- Monthly spending limits per category
- Automatic warning when spending exceeds 80% of budget
- Budget status resets each month

## Examples

### Basic Workflow

```bash
# 1. Add categories
$ python3 -m src.cli add-category groceries
✅ Category 'groceries' added (ID: 1)

$ python3 -m src.cli add-category entertainment
✅ Category 'entertainment' added (ID: 2)

$ python3 -m src.cli add-category salary
✅ Category 'salary' added (ID: 3)

# 2. Add transactions
$ python3 -m src.cli add 120.50 -t expense -c groceries --note "Weekly shopping"
✅ Transaction #1 added successfully

$ python3 -m src.cli add 50 -t income -c salary --note "Freelance payment"
✅ Transaction #2 added successfully

$ python3 -m src.cli add 25.99 -t expense -c entertainment --note "Movie tickets"
✅ Transaction #3 added successfully

# 3. List transactions
$ python3 -m src.cli list
Found 3 transaction(s):

#3: $25.99 (expense) on 2024-11-21 [entertainment] - Movie tickets
#2: $50.00 (income) on 2024-11-21 [salary] - Freelance payment
#1: $120.50 (expense) on 2024-11-21 [groceries] - Weekly shopping

# 4. Filter by category
$ python3 -m src.cli list --category groceries
Found 1 transaction(s):

#1: $120.50 (expense) on 2024-11-21 [groceries] - Weekly shopping
```

### Budget Management

```bash
# 1. Set budgets
$ python3 -m src.cli set-budget groceries 200
✅ Budget for 'groceries' set to $200.00/month

$ python3 -m src.cli set-budget entertainment 100
✅ Budget for 'entertainment' set to $100.00/month

# 2. Check budget status
$ python3 -m src.cli view-budgets
Budget Status (This Month):

groceries: $120.50 / $200.00 (60.3%) - $79.50 remaining
entertainment: $25.99 / $100.00 (26.0%) - $74.01 remaining

# 3. Add transaction that triggers warning (>80% of budget)
$ python3 -m src.cli add 50 -t expense -c groceries
✅ Transaction #4 added successfully

*** Budget Warning ***
This brings spending to $170.50 (85.3%) of $200.00 monthly budget

# 4. Updated budget status
$ python3 -m src.cli view-budgets
Budget Status (This Month):

groceries: $170.50 / $200.00 (85.3%) - $29.50 remaining
entertainment: $25.99 / $100.00 (26.0%) - $74.01 remaining
```

### Filtering Transactions

```bash
# By category
$ python3 -m src.cli list --category groceries

# By type (income or expense)
$ python3 -m src.cli list --type expense

# By date range
$ python3 -m src.cli list --after 2024-01-01 --before 2024-01-31

# Combine filters
$ python3 -m src.cli list --category groceries --type expense --after 2024-11-01
```

### Managing Data

```bash
# List all categories
$ python3 -m src.cli list-categories
Categories:
  • entertainment
  • groceries
  • salary

# Remove a transaction
$ python3 -m src.cli remove 4
✅ Transaction #4 removed

# Try to remove category with transactions (will fail)
$ python3 -m src.cli remove-category groceries
❌ Error: Cannot remove category 'groceries': 2 transaction(s) still use it

# Remove transactions first, then category
$ python3 -m src.cli remove 1
✅ Transaction #1 removed

$ python3 -m src.cli remove-category groceries
✅ Category 'groceries' removed
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=term-missing

# Check 80% coverage requirement
pytest --cov=src --cov-fail-under=80
```

## Architecture

4-layer clean architecture:
- **Presentation**: CLI interface (Click)
- **Application**: Business logic services
- **Domain**: Entities and repository interfaces
- **Infrastructure**: SQLite implementation

## Project Structure

```
src/
├── cli.py                        # CLI entry point
├── domain/
│   ├── entities.py              # Transaction, Category entities
│   ├── value_objects.py         # TransactionType enum
│   └── repositories.py          # Repository interfaces
├── application/
│   ├── dtos.py                  # Data transfer objects
│   └── services.py              # Business logic
└── infrastructure/
    ├── database.py              # Database connection
    └── sqlite_repositories.py   # SQLite implementations
```