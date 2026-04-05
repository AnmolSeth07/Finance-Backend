from datetime import date
from typing import List, Optional

from fastapi import HTTPException, status

from app.models.transaction import Transaction, TransactionType, Category
from app.schemas.transaction import (
    TransactionCreate,
    TransactionUpdate,
    TransactionFilters,
    TransactionResponse,
    PaginatedTransactions,
)


async def create_transaction(data: TransactionCreate, user_id: str) -> TransactionResponse:
    tx = Transaction(
        amount=data.amount,
        type=data.type,
        category=data.category,
        date=data.date,
        notes=data.notes,
        created_by=user_id,
    )
    await tx.insert()
    return TransactionResponse.from_doc(tx)


async def list_transactions(filters: TransactionFilters) -> PaginatedTransactions:
    query = Transaction.find(Transaction.is_deleted == False)

    if filters.type:
        query = query.find(Transaction.type == filters.type)
    if filters.category:
        query = query.find(Transaction.category == filters.category)
    if filters.date_from:
        query = query.find(Transaction.date >= filters.date_from)
    if filters.date_to:
        query = query.find(Transaction.date <= filters.date_to)

    total = await query.count()
    skip = (filters.page - 1) * filters.page_size
    records = await query.skip(skip).limit(filters.page_size).to_list()

    return PaginatedTransactions(
        total=total,
        page=filters.page,
        page_size=filters.page_size,
        data=[TransactionResponse.from_doc(r) for r in records],
    )


async def get_transaction(tx_id: str) -> TransactionResponse:
    tx = await _get_or_404(tx_id)
    return TransactionResponse.from_doc(tx)


async def update_transaction(tx_id: str, data: TransactionUpdate) -> TransactionResponse:
    tx = await _get_or_404(tx_id)
    updates = data.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")
    for field, value in updates.items():
        setattr(tx, field, value)
    tx.update_timestamp()
    await tx.save()
    return TransactionResponse.from_doc(tx)


async def delete_transaction(tx_id: str) -> dict:
    """Soft delete — sets is_deleted flag instead of removing the document."""
    tx = await _get_or_404(tx_id)
    tx.is_deleted = True
    tx.update_timestamp()
    await tx.save()
    return {"message": "Transaction deleted successfully"}


# ---------- Internal helpers ----------

async def _get_or_404(tx_id: str) -> Transaction:
    try:
        tx = await Transaction.get(tx_id)
    except Exception:
        tx = None
    if not tx or tx.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return tx
