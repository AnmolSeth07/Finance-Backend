from collections import defaultdict
from datetime import datetime, date
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.middleware.auth import require_any_role, require_analyst_or_above
from app.models.transaction import Transaction, TransactionType
from app.models.user import User

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
async def get_summary(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    _: User = Depends(require_any_role),
):
    """
    All authenticated users: aggregated summary.
    FIX: replaced MongoDB aggregate pipeline (incompatible with mongomock)
         with Python-side aggregation over Transaction.find().
    """
    query = Transaction.find(Transaction.is_deleted == False)
    if date_from:
        query = query.find(Transaction.date >= date_from)
    if date_to:
        query = query.find(Transaction.date <= date_to)

    transactions = await query.to_list()

    total_income = 0.0
    total_expenses = 0.0
    category_totals: dict = defaultdict(float)
    monthly: dict = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})

    for t in transactions:
        if t.type == TransactionType.INCOME:
            total_income += t.amount
        else:
            total_expenses += t.amount

        sign = 1 if t.type == TransactionType.INCOME else -1
        category_totals[t.category] += sign * t.amount

        month_key = t.date.strftime("%Y-%m") if hasattr(t.date, "strftime") else str(t.date)[:7]
        monthly[month_key]["income" if t.type == TransactionType.INCOME else "expenses"] += t.amount

    recent = sorted(transactions, key=lambda t: t.date, reverse=True)[:5]

    return {
        "summary": {
            "total_income": round(total_income, 2),
            "total_expenses": round(total_expenses, 2),
            "net_balance": round(total_income - total_expenses, 2),
            "transaction_count": len(transactions),
        },
        "category_breakdown": {k: round(v, 2) for k, v in sorted(category_totals.items())},
        "monthly_trend": [
            {"month": k, **{kk: round(vv, 2) for kk, vv in v.items()}}
            for k, v in sorted(monthly.items())
        ],
        "recent_activity": [
            {
                "id": str(t.id),
                "amount": t.amount,
                "type": t.type,
                "category": t.category,
                "date": t.date.isoformat() if hasattr(t.date, "isoformat") else str(t.date),
                "notes": t.notes,
            }
            for t in recent
        ],
    }


@router.get("/category-breakdown")
async def get_category_breakdown(_: User = Depends(require_analyst_or_above)):
    """Analyst and Admin: totals grouped by category."""
    transactions = await Transaction.find(Transaction.is_deleted == False).to_list()
    breakdown: dict = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for t in transactions:
        breakdown[t.category][t.type.value] += t.amount
    return {"category_breakdown": {k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in breakdown.items()}}


@router.get("/monthly-trends")
async def get_monthly_trends(
    year: Optional[int] = Query(None),
    _: User = Depends(require_analyst_or_above),
):
    """Analyst and Admin: monthly income vs expense trends."""
    transactions = await Transaction.find(Transaction.is_deleted == False).to_list()
    trends: dict = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})
    for t in transactions:
        d = t.date
        if year and (d.year if hasattr(d, "year") else int(str(d)[:4])) != year:
            continue
        key = d.strftime("%Y-%m") if hasattr(d, "strftime") else str(d)[:7]
        trends[key]["income" if t.type == TransactionType.INCOME else "expenses"] += t.amount

    result = []
    for k, v in sorted(trends.items()):
        entry = {"month": k, "income": round(v["income"], 2), "expenses": round(v["expenses"], 2)}
        entry["net"] = round(entry["income"] - entry["expenses"], 2)
        result.append(entry)
    return {"monthly_trends": result}


@router.get("/recent-activity")
async def get_recent_activity(
    limit: int = Query(10, ge=1, le=50),
    _: User = Depends(require_any_role),
):
    """All authenticated users: most recent N transactions."""
    transactions = (
        await Transaction.find(Transaction.is_deleted == False)
        .sort(-Transaction.date)
        .limit(limit)
        .to_list()
    )
    return {
        "recent_transactions": [
            {
                "id": str(t.id),
                "amount": t.amount,
                "type": t.type,
                "category": t.category,
                "date": t.date.isoformat() if hasattr(t.date, "isoformat") else str(t.date),
                "notes": t.notes,
            }
            for t in transactions
        ]
    }
