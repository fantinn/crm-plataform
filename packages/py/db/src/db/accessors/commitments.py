"""Reads and writes for the ``commitments`` table."""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.commitments import CANCELLED, DONE, PENDING, STATUSES, Commitment


async def get(session: AsyncSession, commitment_id: UUID) -> Commitment | None:
    return await session.get(Commitment, commitment_id)


async def create(
    session: AsyncSession,
    *,
    customer_id: UUID,
    description: str,
    promised_at: datetime,
    origin: str = "agent",
) -> Commitment | None:
    """Create the commitment, or return None when the customer already has it pending."""
    duplicate = await session.execute(
        select(Commitment)
        .where(
            Commitment.customer_id == customer_id,
            Commitment.description == description,
            Commitment.promised_at == promised_at,
            Commitment.status == PENDING,
        )
        .limit(1)
    )
    if duplicate.scalar_one_or_none() is not None:
        return None
    commitment = Commitment(
        customer_id=customer_id,
        description=description,
        promised_at=promised_at,
        origin=origin,
    )
    session.add(commitment)
    await session.commit()
    await session.refresh(commitment)
    return commitment


async def list_commitments(
    session: AsyncSession,
    *,
    customer_id: UUID | None = None,
    status: str | None = None,
    due_before: datetime | None = None,
    order: str = "asc",
    limit: int = 100,
    offset: int = 0,
) -> tuple[Sequence[Commitment], int]:
    statement = select(Commitment)
    if customer_id is not None:
        statement = statement.where(Commitment.customer_id == customer_id)
    if status is not None:
        statement = statement.where(Commitment.status == status)
    if due_before is not None:
        statement = statement.where(Commitment.promised_at <= due_before)
    total = (
        await session.execute(select(func.count()).select_from(statement.subquery()))
    ).scalar_one()
    ordering = (
        Commitment.promised_at.asc()
        if order == "asc"
        else Commitment.promised_at.desc()
    )
    rows = (
        (
            await session.execute(
                statement.order_by(ordering).offset(offset).limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return rows, total


async def set_status(
    session: AsyncSession, commitment: Commitment, status: str
) -> Commitment:
    if status not in STATUSES:
        raise ValueError(f"unknown status {status!r}; expected one of {STATUSES}")
    commitment.status = status
    commitment.updated_at = datetime.now(UTC)
    session.add(commitment)
    await session.commit()
    await session.refresh(commitment)
    return commitment


async def mark_reminded(session: AsyncSession, commitment: Commitment) -> Commitment:
    commitment.reminded_at = datetime.now(UTC)
    commitment.updated_at = datetime.now(UTC)
    session.add(commitment)
    await session.commit()
    await session.refresh(commitment)
    return commitment


async def count_by_status(session: AsyncSession, status: str) -> int:
    statement = (
        select(func.count()).select_from(Commitment).where(Commitment.status == status)
    )
    return (await session.execute(statement)).scalar_one()


async def count_due_between(
    session: AsyncSession, start: datetime, end: datetime, status: str = PENDING
) -> int:
    statement = (
        select(func.count())
        .select_from(Commitment)
        .where(
            Commitment.status == status,
            Commitment.promised_at >= start,
            Commitment.promised_at < end,
        )
    )
    return (await session.execute(statement)).scalar_one()


__all__ = ["CANCELLED", "DONE", "PENDING", "STATUSES", "Commitment"]
