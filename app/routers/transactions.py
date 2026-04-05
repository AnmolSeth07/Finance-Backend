from datetime import datetime, timezone
from typing import List, Optional

from beanie.operators import GTE, LTE
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.middleware.auth import require_admin, require_analyst_or_above
from app.models.transaction import Transaction, TransactionType
from app.models.user import User
from app.schemas.transaction import TransactionCreate, TransactionOut, TransactionUpdate

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


class PaginatedTransactions:
    pass


@router.post("/", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    payload: TransactionCreate,
    current_user: User = Depends(require_admin),    # FIX: admin only (was analyst_or_above)
):
    """Admin only: create a transaction."""
    txn = Transaction(**payload.model_dump(), created_by=current_user.email)
    await txn.insert()
    return TransactionOut.from_doc(txn)


@router.get("/")                                    # FIX: returns paginated dict, not plain list
async def list_transactions(
    type: Optional[TransactionType] = Query(None),
    category: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_analyst_or_above),    # FIX: analyst+ only (was any role)
):
    """Analyst and Admin: list transactions with filters and pagination."""
    query = Transaction.find(Transaction.is_deleted == False)

    if type:
        query = query.find(Transaction.type == type)
    if category:
        query = query.find(Transaction.category == category.lower())
    if date_from:
        query = query.find(GTE(Transaction.date, date_from))
    if date_to:
        query = query.find(LTE(Transaction.date, date_to))

    total = await query.count()
    skip = (page - 1) * page_size
    transactions = await query.sort(-Transaction.date).skip(skip).limit(page_size).to_list()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": [TransactionOut.from_doc(t) for t in transactions],
    }


@router.get("/{txn_id}", response_model=TransactionOut)
async def get_transaction(txn_id: str, _: User = Depends(require_analyst_or_above)):
    """Analyst and Admin: view a single transaction."""
    txn = await Transaction.get(txn_id)
    if not txn or txn.is_deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return TransactionOut.from_doc(txn)


@router.patch("/{txn_id}", response_model=TransactionOut)
async def update_transaction(
    txn_id: str,
    payload: TransactionUpdate,
    _: User = Depends(require_admin),
):
    """Admin only: update a transaction."""
    txn = await Transaction.get(txn_id)
    if not txn or txn.is_deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")

    update_data = payload.model_dump(exclude_none=True)
    update_data["updated_at"] = datetime.now(timezone.utc)
    await txn.set(update_data)
    return TransactionOut.from_doc(txn)


@router.delete("/{txn_id}")                         # FIX: return 200 + message (was 204 no content)
async def delete_transaction(txn_id: str, _: User = Depends(require_admin)):
    """Admin only: soft-delete a transaction."""
    txn = await Transaction.get(txn_id)
    if not txn or txn.is_deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
    await txn.set({"is_deleted": True, "updated_at": datetime.now(timezone.utc)})
    return {"message": "Transaction deleted successfully"}
