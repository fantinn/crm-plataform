"""One WhatsApp message exchanged with a customer, kept as conversation history."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlmodel import Field, SQLModel

INBOUND = "in"
OUTBOUND = "out"


def _now() -> datetime:
    return datetime.now(UTC)


class Interaction(SQLModel, table=True):
    __tablename__ = "interactions"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    customer_id: UUID = Field(foreign_key="customers.id", index=True)
    direction: str = Field(
        default=INBOUND, description="in: the customer wrote; out: the seller"
    )
    text: str
    wa_message_id: str | None = Field(
        default=None,
        index=True,
        description="WhatsApp's message id, for ingest idempotency",
    )
    occurred_at: datetime = Field(default_factory=_now, index=True)
