from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from beanie import Document
from pydantic import Field


class TransactionType(str, Enum):
    INCOME = "income"
    EXPENSE = "expense"


class Transaction(Document):
    amount: float
    type: TransactionType
    category: str
    date: datetime
    notes: Optional[str] = None
    created_by: str  # user email
    is_deleted: bool = False  # soft delete
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "transactions"
        indexes = ["created_by", "date", "category", "type"]
