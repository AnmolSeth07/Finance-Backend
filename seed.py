"""
seed.py — Populate the database with sample users and transactions for demo/testing.

Usage:
    python seed.py

Requires a running MongoDB instance (configure via .env).
"""
import asyncio
from datetime import date

import motor.motor_asyncio
from beanie import init_beanie

from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User, Role
from app.models.transaction import Transaction, TransactionType, Category


USERS = [
    {"name": "Admin User",    "email": "admin@zorvyn.io",   "password": "admin123",   "role": Role.ADMIN},
    {"name": "Analyst User",  "email": "analyst@zorvyn.io", "password": "analyst123", "role": Role.ANALYST},
    {"name": "Viewer User",   "email": "viewer@zorvyn.io",  "password": "viewer123",  "role": Role.VIEWER},
]

TRANSACTIONS = [
    # January
    {"amount": 85000, "type": TransactionType.INCOME,  "category": Category.SALARY,       "date": date(2024, 1, 1),  "notes": "January salary"},
    {"amount": 15000, "type": TransactionType.INCOME,  "category": Category.FREELANCE,    "date": date(2024, 1, 12), "notes": "Freelance project"},
    {"amount": 18000, "type": TransactionType.EXPENSE, "category": Category.RENT,         "date": date(2024, 1, 5),  "notes": "Monthly rent"},
    {"amount": 4200,  "type": TransactionType.EXPENSE, "category": Category.FOOD,         "date": date(2024, 1, 18), "notes": "Groceries & dining"},
    {"amount": 1800,  "type": TransactionType.EXPENSE, "category": Category.TRANSPORT,    "date": date(2024, 1, 22), "notes": "Fuel & Uber"},
    {"amount": 2500,  "type": TransactionType.EXPENSE, "category": Category.UTILITIES,    "date": date(2024, 1, 10), "notes": "Electricity & internet"},
    # February
    {"amount": 85000, "type": TransactionType.INCOME,  "category": Category.SALARY,       "date": date(2024, 2, 1),  "notes": "February salary"},
    {"amount": 5000,  "type": TransactionType.INCOME,  "category": Category.INVESTMENT,   "date": date(2024, 2, 14), "notes": "Dividend income"},
    {"amount": 18000, "type": TransactionType.EXPENSE, "category": Category.RENT,         "date": date(2024, 2, 5)},
    {"amount": 3800,  "type": TransactionType.EXPENSE, "category": Category.FOOD,         "date": date(2024, 2, 20)},
    {"amount": 12000, "type": TransactionType.EXPENSE, "category": Category.HEALTHCARE,   "date": date(2024, 2, 8),  "notes": "Medical checkup"},
    # March
    {"amount": 85000, "type": TransactionType.INCOME,  "category": Category.SALARY,       "date": date(2024, 3, 1),  "notes": "March salary"},
    {"amount": 22000, "type": TransactionType.INCOME,  "category": Category.FREELANCE,    "date": date(2024, 3, 25), "notes": "App development contract"},
    {"amount": 18000, "type": TransactionType.EXPENSE, "category": Category.RENT,         "date": date(2024, 3, 5)},
    {"amount": 8500,  "type": TransactionType.EXPENSE, "category": Category.ENTERTAINMENT,"date": date(2024, 3, 15), "notes": "OTT subscriptions + trip"},
    {"amount": 6000,  "type": TransactionType.EXPENSE, "category": Category.EDUCATION,    "date": date(2024, 3, 18), "notes": "Online courses"},
    {"amount": 4100,  "type": TransactionType.EXPENSE, "category": Category.FOOD,         "date": date(2024, 3, 28)},
]


async def seed():
    client = motor.motor_asyncio.AsyncIOMotorClient(settings.mongodb_url)
    await init_beanie(
        database=client[settings.database_name],
        document_models=[User, Transaction],
    )

    print("🌱  Seeding database …\n")

    # Clear existing data
    await User.delete_all()
    await Transaction.delete_all()

    # Create users
    created_users = []
    for u in USERS:
        user = User(
            name=u["name"],
            email=u["email"],
            hashed_password=hash_password(u["password"]),
            role=u["role"],
        )
        await user.insert()
        created_users.append(user)
        print(f"  ✅  User created: {u['email']}  (role: {u['role'].value})")

    admin_id = str(created_users[0].id)

    # Create transactions (attributed to admin)
    for t in TRANSACTIONS:
        tx = Transaction(
            amount=t["amount"],
            type=t["type"],
            category=t["category"],
            date=t["date"],
            notes=t.get("notes"),
            created_by=admin_id,
        )
        await tx.insert()

    print(f"\n  ✅  {len(TRANSACTIONS)} transactions inserted\n")
    print("━" * 50)
    print("Demo credentials:")
    for u in USERS:
        print(f"  {u['role'].value:<10}  {u['email']}  /  {u['password']}")
    print("━" * 50)
    print("\n🎉  Seeding complete. Run the server with:  uvicorn app.main:app --reload\n")


if __name__ == "__main__":
    asyncio.run(seed())
