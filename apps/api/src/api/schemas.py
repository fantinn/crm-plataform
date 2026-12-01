"""Shared request/response models for the CRM API routes."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    phone: str
    name: str | None = None
    business_name: str | None = None
    notes: str = ""
    source: str = "manual"
    created_at: datetime
    updated_at: datetime
    last_contact_at: datetime | None = None


class CustomerCreate(BaseModel):
    phone: str = Field(
        min_length=8, description="International format, e.g. +5511999990000"
    )
    name: str | None = None
    business_name: str | None = None
    notes: str = ""


class CustomerUpdate(BaseModel):
    name: str | None = None
    business_name: str | None = None
    notes: str | None = None


class CustomerList(BaseModel):
    items: list[CustomerRead]
    total: int


class CommitmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer_id: UUID
    customer_phone: str | None = None
    description: str
    promised_at: datetime
    status: str
    origin: str = "agent"
    reminded_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class CommitmentCreate(BaseModel):
    customer_id: UUID
    description: str = Field(min_length=1)
    promised_at: datetime


class CommitmentStatusUpdate(BaseModel):
    status: str = Field(description="pending, done or cancelled")


class CommitmentList(BaseModel):
    items: list[CommitmentRead]
    total: int


class InteractionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    direction: str
    text: str
    occurred_at: datetime


class InteractionCreate(BaseModel):
    customer_id: UUID
    text: str = Field(min_length=1)
    direction: str = Field(default="out", description="in or out")


class InteractionList(BaseModel):
    items: list[InteractionRead]


class CustomerDetail(CustomerRead):
    commitments: list[CommitmentRead]
    interactions: list[InteractionRead]


class CrmSummary(BaseModel):
    customers_total: int
    customers_new_7d: int
    commitments_pending: int
    commitments_next_7d: int
