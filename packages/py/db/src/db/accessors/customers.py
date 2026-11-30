"""Reads and writes for the ``customers`` table."""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.customers import Customer


async def get(session: AsyncSession, customer_id: UUID) -> Customer | None:
    return await session.get(Customer, customer_id)


async def get_by_phone(session: AsyncSession, phone: str) -> Customer | None:
    statement = select(Customer).where(Customer.phone == phone)
    return (await session.execute(statement)).scalar_one_or_none()


async def upsert(
    session: AsyncSession,
    *,
    phone: str,
    name: str | None = None,
    business_name: str | None = None,
    source: str = "manual",
    touch_last_contact: bool = False,
) -> Customer:
    customer = await get_by_phone(session, phone)
    if customer is None:
        customer = Customer(phone=phone, source=source)
        session.add(customer)
    if name:
        customer.name = name
    if business_name:
        customer.business_name = business_name
    if touch_last_contact:
        customer.last_contact_at = datetime.now(UTC)
    customer.updated_at = datetime.now(UTC)
    session.add(customer)
    await session.commit()
    await session.refresh(customer)
    return customer


async def update_fields(
    session: AsyncSession,
    customer: Customer,
    *,
    name: str | None = None,
    business_name: str | None = None,
    notes: str | None = None,
) -> Customer:
    if name is not None:
        customer.name = name or None
    if business_name is not None:
        customer.business_name = business_name or None
    if notes is not None:
        customer.notes = notes
    customer.updated_at = datetime.now(UTC)
    session.add(customer)
    await session.commit()
    await session.refresh(customer)
    return customer


async def search(
    session: AsyncSession,
    *,
    query: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[Sequence[Customer], int]:
    filters = []
    if query:
        pattern = f"%{query.strip()}%"
        filters.append(
            or_(
                Customer.name.ilike(pattern),
                Customer.business_name.ilike(pattern),
                Customer.phone.ilike(pattern),
            )
        )
    statement = select(Customer)
    for condition in filters:
        statement = statement.where(condition)
    total = (
        await session.execute(select(func.count()).select_from(statement.subquery()))
    ).scalar_one()
    rows = (
        (
            await session.execute(
                statement.order_by(
                    Customer.last_contact_at.desc().nullslast(),
                    Customer.created_at.desc(),
                )
                .offset(offset)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return rows, total


async def count_all(session: AsyncSession) -> int:
    return (
        await session.execute(select(func.count()).select_from(Customer))
    ).scalar_one()


async def count_new_since(session: AsyncSession, since: datetime) -> int:
    statement = (
        select(func.count()).select_from(Customer).where(Customer.created_at >= since)
    )
    return (await session.execute(statement)).scalar_one()
