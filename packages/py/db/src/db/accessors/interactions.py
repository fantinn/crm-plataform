"""Reads and writes for the ``interactions`` table (the conversation history)."""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.interactions import INBOUND, Interaction


async def add(
    session: AsyncSession,
    *,
    customer_id: UUID,
    direction: str,
    text: str,
    wa_message_id: str | None = None,
    occurred_at: datetime | None = None,
) -> tuple[Interaction, bool]:
    """Record one message. Returns ``(interaction, created)``; an existing WhatsApp id is not re-recorded."""
    if wa_message_id:
        existing = await session.execute(
            select(Interaction)
            .where(Interaction.wa_message_id == wa_message_id)
            .limit(1)
        )
        found = existing.scalar_one_or_none()
        if found is not None:
            return found, False
    interaction = Interaction(
        customer_id=customer_id,
        direction=direction,
        text=text,
        wa_message_id=wa_message_id,
        occurred_at=occurred_at or datetime.now(UTC),
    )
    session.add(interaction)
    await session.commit()
    await session.refresh(interaction)
    return interaction, True


async def list_for_customer(
    session: AsyncSession, customer_id: UUID, *, limit: int = 200
) -> Sequence[Interaction]:
    statement = (
        select(Interaction)
        .where(Interaction.customer_id == customer_id)
        .order_by(Interaction.occurred_at.desc())
        .limit(limit)
    )
    return (await session.execute(statement)).scalars().all()


__all__ = ["INBOUND", "Interaction"]
