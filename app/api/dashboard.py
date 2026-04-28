from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pymongo.collection import Collection

from app.api.deps import get_current_user, get_customer_collection, get_installment_collection, get_village_collection
from app.models.user import DashboardDailyCard, DashboardResponse, DashboardSummaryMetric, UserInDB

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _format_currency(value: int) -> str:
    amount = abs(int(round(value)))
    digits = str(amount)

    if len(digits) > 3:
        last_three = digits[-3:]
        remaining = digits[:-3]
        groups: list[str] = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        digits = ",".join([*groups, last_three])

    sign = "-" if value < 0 else ""
    return f"{sign}₹{digits}"



def _build_daily_values(
    village_collection: Collection,
    customer_collection: Collection,
    installment_collection: Collection,
    user: UserInDB,
) -> tuple[list[DashboardDailyCard], int, int]:
    village_documents = list(village_collection.find({"owner_user_id": user.id}, {"_id": 1, "day": 1}))
    customer_documents = list(customer_collection.find({"owner_user_id": user.id}, {"_id": 1, "village_id": 1, "amount_lent": 1}))
    installment_documents = list(installment_collection.find({"owner_user_id": user.id}, {"customer_id": 1, "amount_paid": 1}))
    daily_map: dict[str, dict[str, float]] = {day: {"invested": 0.0, "returns": 0.0} for day in DAYS}
    village_day_by_id = {str(document["_id"]): document.get("day", "") for document in village_documents}
    customer_day_by_id: dict[str, str] = {}

    for document in customer_documents:
        day = village_day_by_id.get(str(document.get("village_id")), "")
        customer_id = str(document.get("_id"))
        customer_day_by_id[customer_id] = day
        if day in daily_map:
            daily_map[day]["invested"] += float(document.get("amount_lent", 0))

    for document in installment_documents:
        day = customer_day_by_id.get(str(document.get("customer_id")), "")
        if day in daily_map:
            daily_map[day]["returns"] += float(document.get("amount_paid", 0))

    invested_total = round(sum(values["invested"] for values in daily_map.values()))
    returns_total = round(sum(values["returns"] for values in daily_map.values()))

    cards: list[DashboardDailyCard] = []
    for day in DAYS:
        invested = round(daily_map[day]["invested"])
        returns = round(daily_map[day]["returns"])
        difference = returns - invested
        tone = "positive" if difference > 0 else "negative" if difference < 0 else "neutral"
        sign = "+" if difference > 0 else ""
        cards.append(
            DashboardDailyCard(
                day=day,
                invested=_format_currency(invested),
                returns=_format_currency(returns),
                profit_or_loss=f"{sign}{_format_currency(difference)}",
                tone=tone,
            )
        )
    return cards, invested_total, returns_total


def _build_summary(invested_total: int, returns_total: int) -> list[DashboardSummaryMetric]:
    profit_total = returns_total - invested_total
    margin = profit_total / invested_total if invested_total else 0
    profit_tone = "positive" if profit_total > 0 else "negative" if profit_total < 0 else "neutral"
    sign = "+" if profit_total > 0 else ""

    return [
        DashboardSummaryMetric(
            label="Amount invested",
            value=_format_currency(invested_total),
            trend="Total principal across all days",
            tone="neutral",
        ),
        DashboardSummaryMetric(
            label="Amount in returns",
            value=_format_currency(returns_total),
            trend="Total collected across all days",
            tone=profit_tone,
        ),
        DashboardSummaryMetric(
            label="Profit or loss",
            value=f"{sign}{_format_currency(profit_total)}",
            trend=f"Margin {margin * 100:.1f}%",
            tone=profit_tone,
        ),
    ]


@router.get("", response_model=DashboardResponse)
def dashboard(
    current_user: UserInDB = Depends(get_current_user),
    village_collection: Collection = Depends(get_village_collection),
    customer_collection: Collection = Depends(get_customer_collection),
    installment_collection: Collection = Depends(get_installment_collection),
) -> DashboardResponse:
    daily_cards, invested_total, returns_total = _build_daily_values(
        village_collection,
        customer_collection,
        installment_collection,
        current_user,
    )

    return DashboardResponse(
        message=f"Welcome back, {current_user.full_name}.",
        user_id=current_user.id,
        role=current_user.role,
        has_subscription=current_user.has_subscription,
        summary=_build_summary(invested_total, returns_total),
        daily_cards=daily_cards,
    )