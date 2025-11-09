# Finance Tracker CLI

A command-line personal finance tracker built with Python and SQLite.

## Setup

### Prerequisites
- Python 3.12+
- uv package manager

### Installation

```bash
# Clone repository
cd lab02-pet-project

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

### Add a Category

```bash
python3 -m src.cli add-category groceries
python3 -m src.cli add-category salary
```

### Add a Transaction

```bash
# Basic transaction
python3 -m src.cli add 120.50 -t expense -c groceries

# With note
python3 -m src.cli add 50 -t income -c salary --note "Freelance payment"

# With specific date
python3 -m src.cli add 25.99 -t expense -c entertainment --date 2024-01-15
```

**Options:**
- `amount` (required): Transaction amount
- `-t, --type` (required): `income` or `expense`
- `-c, --category` (required): Category name (auto-created if doesn't exist)
- `-n, --note` (optional): Note/description
- `-d, --date` (optional): Date in YYYY-MM-DD format (default: today)

### List Categories

```bash
python3 -m src.cli list-categories
```

## Examples

![alt text](image.png)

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

