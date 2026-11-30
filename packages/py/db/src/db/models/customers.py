"""The CRM customer: one WhatsApp contact the seller talks to."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(UTC)


class Customer(SQLModel, table=True):
    __tablename__ = "customers"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    phone: str = Field(
        index=True,
        sa_column_kwargs={"unique": True},
        description="WhatsApp number in international format, the natural key",
    )
    name: str | None = Field(default=None, description="Customer's own name")
    business_name: str | None = Field(
        default=None, description="The customer's business"
    )
    notes: str = Field(default="", description="Free-form notes the seller adds")
    source: str = Field(default="manual", description="Where the customer came from")
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)
    last_contact_at: datetime | None = Field(default=None)
