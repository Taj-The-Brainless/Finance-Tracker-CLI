## Use-Case: Add Transaction

**Actor:** CLI User
**Inputs:** 
- amount (float)
- date (default: today)
- type (income/expense)
- categories (list)
- note (optional string)

**Happy Path:**
1. Validate amount > 0
2. Validate at least one category exists
3. Create Transaction entity
4. Persist via TransactionRepository.add()
5. Return "Transaction #[id] added"

**Failure Cases:**
- amount ≤ 0 → "Amount must be positive"
- no categories → "At least one category required"
- invalid category → "Category not found"
```

Do similar cards for: remove transaction, list transactions, add category, etc.

### Step 3: Sketch Domain Model

Draw/write out your entities:
```
Transaction:
- id: int
- amount: float (>0)
- date: date
- type: enum(income, expense)
- note: str?
- category_ids: list[int]

Category:
- id: int
- name: str (unique)
```

Think about: What tables in SQLite? What relationships?

### Step 4: Plan the 4-Layer Architecture

Create this folder structure:
```
src/
├── presentation/     # CLI commands (Typer)
├── application/      # Services, use case logic
├── domain/          # Entities, business rules
└── infrastructure/  # SQLite implementation