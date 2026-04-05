from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator

from app.models.transaction import TransactionType


class TransactionCreate(BaseModel):
    amount: float
    type: TransactionType
    category: str
    date: datetime
    notes: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be greater than zero")
        return round(v, 2)

    @field_validator("category")
    @classmethod
    def category_not_empty(cls, v):
        if not v.strip():
            raise ValueError("Category cannot be empty")
        return v.strip().lower()


class TransactionUpdate(BaseModel):
    amount: Optional[float] = None
    type: Optional[TransactionType] = None
    category: Optional[str] = None
    date: Optional[datetime] = None
    notes: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Amount must be greater than zero")
        return round(v, 2) if v else v


class TransactionOut(BaseModel):
    id: str
    amount: float
    type: TransactionType
    category: str
    date: datetime
    notes: Optional[str]
    created_by: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_doc(cls, t) -> "TransactionOut":
        return cls(
            id=str(t.id),
            amount=t.amount,
            type=t.type,
            category=t.category,
            date=t.date,
            notes=t.notes,
            created_by=t.created_by,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )


class TransactionFilter(BaseModel):
    type: Optional[TransactionType] = None
    category: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    page: int = 1
    limit: int = 20
