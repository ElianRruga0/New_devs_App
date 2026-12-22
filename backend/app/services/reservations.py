from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, List, Optional

from sqlalchemy import text

from app.core.database_pool import db_pool


def round_to_cents(amount: Decimal) -> Decimal:
    """
    Amounts are stored with 3 decimals. Round once, on the final total, and never through float.
    """
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


async def calculate_monthly_revenue(
    property_id: str, tenant_id: str, month: int, year: int
) -> Optional[Dict[str, Any]]:
    """
    Calculates revenue for a specific month, based on check-in date.
    The month starts and ends at midnight in the property's own timezone.
    """
    start_date = datetime(year, month, 1)
    if month < 12:
        end_date = datetime(year, month + 1, 1)
    else:
        end_date = datetime(year + 1, 1, 1)

    return await _aggregate_revenue(property_id, tenant_id, start_date, end_date)


async def calculate_total_revenue(property_id: str, tenant_id: str) -> Optional[Dict[str, Any]]:
    """
    Aggregates all-time revenue from database.
    """
    return await _aggregate_revenue(property_id, tenant_id)


async def _aggregate_revenue(
    property_id: str,
    tenant_id: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> Optional[Dict[str, Any]]:
    """
    Sums reservations for one property. Dates are naive and read as property local time.
    Returns None if the tenant does not own the property.
    """
    period_filter = ""
    params: Dict[str, Any] = {"property_id": property_id, "tenant_id": tenant_id}

    if start_date and end_date:
        period_filter = """
            AND r.check_in_date >= CAST(:start_date AS timestamp) AT TIME ZONE p.timezone
            AND r.check_in_date < CAST(:end_date AS timestamp) AT TIME ZONE p.timezone
        """
        params.update(start_date=start_date, end_date=end_date)

    # LEFT JOIN so that a property without reservations still returns a row.
    query = text(f"""
        SELECT
            COALESCE(SUM(r.total_amount), 0) AS total_revenue,
            COUNT(r.id) AS reservation_count
        FROM properties p
        LEFT JOIN reservations r
            ON r.property_id = p.id
            AND r.tenant_id = p.tenant_id
            {period_filter}
        WHERE p.id = :property_id AND p.tenant_id = :tenant_id
        GROUP BY p.id, p.tenant_id
    """)

    await db_pool.initialize()
    async with db_pool.get_session() as session:
        row = (await session.execute(query, params)).fetchone()

    if row is None:
        return None

    return {
        "property_id": property_id,
        "tenant_id": tenant_id,
        "total": str(round_to_cents(row.total_revenue)),
        "currency": "USD",
        "count": row.reservation_count,
    }


async def list_properties(tenant_id: str) -> List[Dict[str, Any]]:
    """
    Lists the properties owned by a tenant.
    """
    await db_pool.initialize()
    async with db_pool.get_session() as session:
        result = await session.execute(
            text("SELECT id, name, timezone FROM properties WHERE tenant_id = :tenant_id ORDER BY id"),
            {"tenant_id": tenant_id},
        )
        return [dict(row) for row in result.mappings()]
