# Finance Data Processing & Access Control Backend

A backend system for a **finance dashboard** built with **FastAPI**, **MongoDB**, and **JWT authentication** — featuring role-based access control, financial record management, and aggregated analytics.

Built as part of the **Zorvyn FinTech Backend Developer Intern** screening assignment.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| Database | MongoDB + Beanie ODM (async) |
| Authentication | JWT (python-jose) + bcrypt |
| Validation | Pydantic v2 |
| Testing | pytest-asyncio + mongomock-motor |
| Server | Uvicorn |

---

## Project Structure

```
finance-backend/
├── app/
│   ├── main.py                  # App entry point, lifespan, CORS
│   ├── core/
│   │   ├── config.py            # Environment settings (.env)
│   │   └── security.py          # JWT + bcrypt password hashing
│   ├── middleware/
│   │   └── auth.py              # get_current_user + require_roles dependency
│   ├── models/
│   │   ├── user.py              # User Beanie document + Role enum
│   │   └── transaction.py       # Transaction Beanie document + enums
│   ├── schemas/
│   │   ├── user.py              # UserCreate, UserUpdate, UserOut
│   │   ├── transaction.py       # TransactionCreate, TransactionOut, filters
│   │   └── auth.py              # LoginRequest, TokenResponse
│   ├── routers/
│   │   ├── auth.py              # POST /api/auth/register, /login
│   │   ├── users.py             # CRUD /api/users/
│   │   ├── transactions.py      # CRUD + filter /api/transactions/
│   │   └── dashboard.py         # Analytics /api/dashboard/
│   └── services/
│       ├── user_service.py
│       ├── transaction_service.py
│       └── dashboard_service.py
├── tests/
│   ├── conftest.py              # Shared fixtures (in-memory MongoDB)
│   ├── test_auth.py
│   ├── test_users.py
│   ├── test_transactions.py
│   └── test_dashboard.py
├── seed.py                      # Populates demo data
├── pytest.ini
├── requirements.txt
└── .env.example
```

---

## Setup & Installation

### Step 1 — Prerequisites

- **Python 3.11 or higher** — https://www.python.org/downloads/
- **MongoDB** running on port `27017`

Quickest way to run MongoDB via Docker:
```bash
docker run -d -p 27017:27017 --name mongo mongo
```

Or install MongoDB Community Edition: https://www.mongodb.com/try/download/community

---

### Step 2 — Clone the Repository

```bash
git clone <your-repo-url>
cd finance-backend
```

---

### Step 3 — Create a Virtual Environment

**Windows:**
```bash
python -m venv venv
.\venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal prompt.

---

### Step 4 — Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 5 — Configure Environment Variables

```bash
cp .env.example .env
```

Default `.env` values work out of the box for local development:

```env
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=finance_db
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

> Change `SECRET_KEY` to a long random string before deploying to production.

---

### Step 6 — Seed Demo Data (Optional)

```bash
python seed.py
```

Creates 3 users and 16 sample transactions:

| Role | Email | Password |
|---|---|---|
| Admin | admin@zorvyn.io | admin123 |
| Analyst | analyst@zorvyn.io | analyst123 |
| Viewer | viewer@zorvyn.io | viewer123 |

---

### Step 7 — Run the Server

```bash
uvicorn app.main:app --reload
```

| URL | Description |
|---|---|
| http://localhost:8000 | API base |
| http://localhost:8000/docs | Swagger UI (interactive docs) |
| http://localhost:8000/health | Health check |

---

### Step 8 — Run Tests

Tests use an in-memory MongoDB mock — no database needed.

```bash
pytest -v
```

Expected: **26 passed**

```
tests/test_auth.py::test_register_success                        PASSED
tests/test_auth.py::test_register_duplicate_email                PASSED
tests/test_auth.py::test_register_short_password                 PASSED
tests/test_auth.py::test_login_success                           PASSED
tests/test_auth.py::test_login_wrong_password                    PASSED
tests/test_dashboard.py::test_viewer_can_access_dashboard        PASSED
tests/test_dashboard.py::test_dashboard_summary_structure        PASSED
tests/test_dashboard.py::test_dashboard_date_filter              PASSED
tests/test_dashboard.py::test_unauthenticated_dashboard_rejected PASSED
tests/test_transactions.py::test_admin_can_create_transaction    PASSED
... (26 passed total)
```

Run a specific file:
```bash
pytest tests/test_auth.py -v
pytest tests/test_transactions.py -v
pytest tests/test_dashboard.py -v
pytest tests/test_users.py -v
```

---

## Features

### 1. JWT Authentication

Authentication is implemented using **JSON Web Tokens (JWT)** via `python-jose`. Passwords are hashed using `bcrypt` directly (no passlib dependency) for compatibility with Python 3.12+.

**How it works:**
- User registers with name, email, password, and role
- On login, the server verifies the password and issues a signed JWT token
- The token encodes the user's email and role and expires after 60 minutes (configurable)
- All protected endpoints require the token in the `Authorization: Bearer <token>` header
- If the token is missing, invalid, or expired, the server responds with `401 Unauthorized`

**Endpoints:**

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create a new user account |
| POST | `/api/auth/login` | Authenticate and receive a JWT token |

**Register example:**
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@example.com", "password": "secret123", "role": "viewer"}'
```

**Login example:**
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@zorvyn.io", "password": "admin123"}'
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Use this token in all subsequent requests:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

### 2. Role-Based Access Control (RBAC)

Every protected endpoint enforces access based on the authenticated user's role. The role check is implemented as a **FastAPI dependency factory** (`require_roles()`) in `app/middleware/auth.py`, keeping route handlers clean and declarative.

**Three roles are defined:**

| Role | Description |
|---|---|
| `viewer` | Read-only access to dashboard and recent activity |
| `analyst` | Everything a viewer can do, plus view and filter transactions |
| `admin` | Full access — create, update, delete transactions and manage users |

**How it works in code:**
```python
require_admin             = require_roles(Role.ADMIN)
require_analyst_or_above  = require_roles(Role.ANALYST, Role.ADMIN)
require_any_role          = require_roles(Role.VIEWER, Role.ANALYST, Role.ADMIN)
```

Each router declares its guard inline:
```python
@router.post("/", dependencies=[Depends(require_admin)])
```

If a user's role is insufficient, the server returns `403 Forbidden` with a clear message listing the required roles.

**Access control matrix:**

| Action | Viewer | Analyst | Admin |
|---|:---:|:---:|:---:|
| Register / Login | ✅ | ✅ | ✅ |
| View own profile | ✅ | ✅ | ✅ |
| Dashboard summary | ✅ | ✅ | ✅ |
| Recent activity | ✅ | ✅ | ✅ |
| View / filter transactions | ❌ | ✅ | ✅ |
| Category breakdown | ❌ | ✅ | ✅ |
| Monthly trends | ❌ | ✅ | ✅ |
| Create transactions | ❌ | ❌ | ✅ |
| Update transactions | ❌ | ❌ | ✅ |
| Delete transactions | ❌ | ❌ | ✅ |
| Manage users | ❌ | ❌ | ✅ |

---

### 3. User Management

Full user lifecycle management, restricted to admins.

**Endpoints:**

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/api/users/me` | Any | Get currently logged-in user's profile |
| GET | `/api/users/` | Admin | List all users in the system |
| GET | `/api/users/{id}` | Admin | Get a specific user by their ID |
| PATCH | `/api/users/{id}` | Admin | Update a user's name, role, or active status |
| DELETE | `/api/users/{id}` | Admin | Permanently delete a user |

**User fields:**

| Field | Type | Description |
|---|---|---|
| `id` | string | MongoDB ObjectId |
| `name` | string | Display name |
| `email` | string | Unique email address |
| `role` | enum | `viewer`, `analyst`, or `admin` |
| `is_active` | boolean | Whether the account is active |
| `created_at` | datetime | Account creation timestamp |

**Account deactivation:** An admin can set `is_active: false` on any user. Inactive users cannot log in — the server returns `403 Forbidden` at login and on every authenticated request.

**Self-deletion guard:** An admin cannot delete their own account — the server returns `400 Bad Request` if attempted.

**Example — promote a user to analyst:**
```bash
curl -X PATCH http://localhost:8000/api/users/<user_id> \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{"role": "analyst"}'
```

**Example — deactivate a user:**
```bash
curl -X PATCH http://localhost:8000/api/users/<user_id> \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{"is_active": false}'
```

---

### 4. Financial Transaction Management

Full CRUD for financial records with filtering, pagination, and soft delete.

**Endpoints:**

| Method | Endpoint | Role | Description |
|---|---|---|---|
| POST | `/api/transactions/` | Admin | Create a new transaction |
| GET | `/api/transactions/` | Analyst, Admin | List transactions (with filters + pagination) |
| GET | `/api/transactions/{id}` | Analyst, Admin | Get a single transaction by ID |
| PATCH | `/api/transactions/{id}` | Admin | Update any field of a transaction |
| DELETE | `/api/transactions/{id}` | Admin | Soft-delete a transaction |

**Transaction fields:**

| Field | Type | Description |
|---|---|---|
| `id` | string | MongoDB ObjectId |
| `amount` | float | Must be greater than 0, rounded to 2 decimal places |
| `type` | enum | `income` or `expense` |
| `category` | string | e.g. `salary`, `rent`, `food` |
| `date` | datetime | Date of the transaction |
| `notes` | string (optional) | Free-text description |
| `created_by` | string | Email of the admin who created it |
| `created_at` | datetime | Record creation timestamp |
| `updated_at` | datetime | Last update timestamp |

**Filtering:** The listing endpoint supports multiple simultaneous query filters:

| Parameter | Type | Description |
|---|---|---|
| `type` | `income` / `expense` | Filter by transaction type |
| `category` | string | Filter by category name |
| `date_from` | datetime | Include records on or after this date |
| `date_to` | datetime | Include records on or before this date |
| `page` | integer (≥ 1) | Page number (default: 1) |
| `page_size` | integer (1–100) | Records per page (default: 20) |

**Paginated response shape:**
```json
{
  "total": 45,
  "page": 1,
  "page_size": 20,
  "data": [ { "id": "...", "amount": 5000.0, "type": "income", ... } ]
}
```

**Soft Delete:** Deleting a transaction sets `is_deleted: true` and updates `updated_at`. The record remains in MongoDB but is excluded from all listing and lookup responses. This preserves the audit trail — a critical requirement for financial systems.

**Example — create a transaction:**
```bash
curl -X POST http://localhost:8000/api/transactions/ \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 85000,
    "type": "income",
    "category": "salary",
    "date": "2024-03-01T00:00:00",
    "notes": "March salary"
  }'
```

**Example — filter transactions:**
```bash
curl "http://localhost:8000/api/transactions/?type=expense&category=rent&page=1&page_size=10" \
  -H "Authorization: Bearer <token>"
```

---

### 5. Dashboard & Analytics

Four dedicated analytics endpoints that aggregate transaction data and serve it to a frontend dashboard. All computations are done in Python over the live dataset, with optional date-range filtering.

#### 5a. Full Summary — `GET /api/dashboard/summary`
**Accessible by: Viewer, Analyst, Admin**

Returns a complete financial overview in a single call. Supports optional `date_from` and `date_to` query parameters to scope the analysis to a specific period.

**Response includes:**
- `summary` — total income, total expenses, net balance, total transaction count
- `category_breakdown` — net amount per category (positive = net income, negative = net expense)
- `monthly_trend` — month-by-month income and expenses breakdown
- `recent_activity` — the 5 most recent transactions

```json
{
  "summary": {
    "total_income": 107000.0,
    "total_expenses": 52600.0,
    "net_balance": 54400.0,
    "transaction_count": 16
  },
  "category_breakdown": {
    "food": -12100.0,
    "rent": -54000.0,
    "salary": 170000.0
  },
  "monthly_trend": [
    { "month": "2024-01", "income": 100000.0, "expenses": 26500.0 },
    { "month": "2024-02", "income": 90000.0,  "expenses": 33800.0 }
  ],
  "recent_activity": [
    { "id": "...", "amount": 6000.0, "type": "income", "category": "freelance", "date": "...", "notes": "..." }
  ]
}
```

#### 5b. Category Breakdown — `GET /api/dashboard/category-breakdown`
**Accessible by: Analyst, Admin**

Returns income and expense totals broken down by each category.

```json
{
  "category_breakdown": {
    "salary":  { "income": 85000.0, "expense": 0.0 },
    "food":    { "income": 0.0,     "expense": 4200.0 },
    "rent":    { "income": 0.0,     "expense": 18000.0 }
  }
}
```

#### 5c. Monthly Trends — `GET /api/dashboard/monthly-trends`
**Accessible by: Analyst, Admin**

Returns a chronological list of monthly income vs expenses with net balance per month. Supports an optional `year` query parameter to filter by year.

```json
{
  "monthly_trends": [
    { "month": "2024-01", "income": 100000.0, "expenses": 26500.0, "net": 73500.0 },
    { "month": "2024-02", "income": 90000.0,  "expenses": 33800.0, "net": 56200.0 },
    { "month": "2024-03", "income": 107000.0, "expenses": 36800.0, "net": 70200.0 }
  ]
}
```

#### 5d. Recent Activity — `GET /api/dashboard/recent-activity`
**Accessible by: Viewer, Analyst, Admin**

Returns the most recent N transactions (default 10, max 50) sorted by date descending. The `limit` query parameter controls how many are returned.

```json
{
  "recent_transactions": [
    { "id": "...", "amount": 22000.0, "type": "income", "category": "freelance", "date": "2024-03-25T00:00:00", "notes": "App development contract" }
  ]
}
```

---

### 6. Input Validation & Error Handling

All request bodies are validated by **Pydantic v2** before reaching the route handler. Invalid requests are rejected with a structured `422 Unprocessable Entity` response before any database operation occurs.

**Validation rules enforced:**
- `amount` must be greater than 0 — negative or zero amounts are rejected
- `amount` is automatically rounded to 2 decimal places
- `password` must be at least 6 characters on registration
- `email` must be a valid email address format
- `type` must be exactly `income` or `expense`
- All required fields must be present — missing fields return field-level error messages

**Custom HTTP error responses used throughout:**

| Status Code | When it's returned |
|---|---|
| `400 Bad Request` | Invalid operation (e.g. admin deleting themselves) |
| `401 Unauthorized` | Missing, invalid, or expired JWT token |
| `403 Forbidden` | Valid token but insufficient role, or inactive account |
| `404 Not Found` | User or transaction ID does not exist |
| `409 Conflict` | Duplicate email on registration |
| `422 Unprocessable Entity` | Failed input validation |

---

### 7. Data Persistence with MongoDB

All data is stored in **MongoDB** using **Beanie**, an async ODM (Object Document Mapper) built on Motor and Pydantic. Each collection has indexes defined at the model level for efficient querying.

**Collections:**

`users` collection — indexed on `email` (unique):
```
{ name, email, hashed_password, role, is_active, created_at, updated_at }
```

`transactions` collection — indexed on `created_by`, `date`, `category`, `type`:
```
{ amount, type, category, date, notes, created_by, is_deleted, created_at, updated_at }
```

The MongoDB connection is managed via FastAPI's **lifespan** context manager — the connection opens on startup and closes cleanly on shutdown. The database name and URL are fully configurable via `.env`.

---

### 8. Test Suite (26 Tests)

A comprehensive async test suite covering all modules. Tests use **mongomock-motor** as an in-memory MongoDB replacement — no real database is required.

Each test function gets a **fresh empty database** via an `autouse` pytest fixture defined in `conftest.py`, so tests are fully isolated and never interfere with each other.

**Test coverage:**

| File | Tests | What's covered |
|---|---|---|
| `test_auth.py` | 5 | Register success, duplicate email (409), short password (422), login success, wrong password (401) |
| `test_users.py` | 6 | Own profile, admin list users, viewer blocked (403), role update, deactivation, inactive login blocked |
| `test_transactions.py` | 10 | Admin create, viewer/analyst blocked (403), analyst list, viewer blocked, type filter, update, soft delete, invalid amount (422), unauthenticated (401), pagination |
| `test_dashboard.py` | 4 | Viewer access, summary structure + totals accuracy, date range filter, unauthenticated blocked |

Run all tests:
```bash
pytest -v
```

Run a specific module:
```bash
pytest tests/test_transactions.py -v
```

---

## Design Decisions

**Soft Delete for Transactions** — Deleting a transaction sets `is_deleted: true` rather than removing the document. This preserves a complete audit trail, which is a standard requirement in any financial system. Soft-deleted records are excluded from all API responses but remain in the database.

**bcrypt directly (no passlib)** — The project uses the `bcrypt` library directly instead of `passlib`. `passlib` has a known incompatibility with `bcrypt >= 4.0` on Python 3.12+ where its internal bug-detection routine tries to hash a 200+ byte test string, which newer `bcrypt` rejects with a 72-byte limit error. Using `bcrypt` directly avoids this entirely.

**Role-Based Dependency Factory** — Access control is implemented as a single `require_roles(*roles)` factory function that returns a FastAPI dependency. This means role enforcement is declared at the router level in one line, keeping route handler logic focused on business logic only.

**Python-side Dashboard Aggregation** — Dashboard analytics are computed in Python over `Transaction.find().to_list()` rather than MongoDB aggregation pipelines. This approach is more readable, easier to test with mongomock, and sufficient for this scope. For very large datasets, a MongoDB `$group` pipeline would be significantly more performant.

**In-memory Test Database** — `mongomock-motor` provides a drop-in async MongoDB replacement that runs entirely in RAM. This means the test suite runs in seconds with zero external dependencies and is safe to run in any CI environment.

---

## Troubleshooting

**`ModuleNotFoundError`** — Virtual environment is not activated or dependencies are not installed.
```bash
.\venv\Scripts\activate       # Windows
pip install -r requirements.txt
```

**`ConnectionRefusedError` on startup** — MongoDB is not running.
```bash
docker run -d -p 27017:27017 mongo
```

**Tests fail with import errors** — Run `pytest` from the project root (where `pytest.ini` lives), not from inside the `tests/` folder.

**`ValueError: password cannot be longer than 72 bytes`** — Old `passlib` is installed. Reinstall with a clean venv:
```bash
Remove-Item -Recurse -Force venv    # Windows
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```
