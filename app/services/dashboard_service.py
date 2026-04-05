from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Dict, List, Optional

from app.models.transaction import Transaction, TransactionType


async def get_dashboard_summary(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> dict:
    """
    Returns aggregated financial metrics:
      - total income / expenses / net balance
      - category-wise breakdown
      - monthly trend
      - recent 5 transactions
    """
    query = Transaction.find(Transaction.is_deleted == False)
    if date_from:
        query = query.find(Transaction.date >= date_from)
    if date_to:
        query = query.find(Transaction.date <= date_to)

    transactions = await query.to_list()

    total_income = 0.0
    total_expense = 0.0
    category_totals: Dict[str, float] = defaultdict(float)
    monthly_trend: Dict[str, Dict[str, float]] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})

    for tx in transactions:
        if tx.type == TransactionType.INCOME:
            total_income += tx.amount
        else:
            total_expense += tx.amount

        category_totals[tx.category.value] += (
            tx.amount if tx.type == TransactionType.INCOME else -tx.amount
        )

        month_key = tx.date.strftime("%Y-%m")
        monthly_trend[month_key][tx.type.value] += tx.amount

    # Sort monthly trend chronologically
    sorted_trend = [
        {"month": k, **v} for k, v in sorted(monthly_trend.items())
    ]

    # Recent 5 transactions (most recent first)
    recent = sorted(transactions, key=lambda t: t.date, reverse=True)[:5]
    recent_data = [
        {
            "id": str(t.id),
            "amount": t.amount,
            "type": t.type.value,
            "category": t.category.value,
            "date": t.date.isoformat(),
            "notes": t.notes,
        }
        for t in recent
    ]

    return {
        "summary": {
            "total_income": round(total_income, 2),
            "total_expenses": round(total_expense, 2),
            "net_balance": round(total_income - total_expense, 2),
            "transaction_count": len(transactions),
        },
        "category_breakdown": {
            k: round(v, 2) for k, v in sorted(category_totals.items())
        },
        "monthly_trend": sorted_trend,
        "recent_activity": recent_data,
    }
