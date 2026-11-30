"""A commitment the customer made in conversation, such as calling back on a date."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlmodel import Field, SQLModel

PENDING = "pending"
DONE = "done"
CANCELLED = "cancelled"
STATUSES = (PENDING, DONE, CANCELLED)


def _now() -> datetime:
    return datetime.now(UTC)


class Commitment(SQLModel, table=True):
    __tablename__ = "commitments"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    customer_id: UUID = Field(foreign_key="customers.id", index=True)
    description: str = Field(description="What was promised, in one sentence")
    promised_at: datetime = Field(
        index=True, description="When the customer committed to it"
    )
    status: str = Field(default=PENDING, index=True)
    origin: str = Field(default="agent", description="agent extracted it, or manual")
    reminded_at: datetime | None = Field(
        default=None, description="When the seller was reminded"
    )
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)
