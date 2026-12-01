"""WhatsApp message ingest: records the message and hands it to the agent workflow."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from db.accessors import customers as customers_accessor
from db.accessors import interactions as interactions_accessor
from db.models.interactions import INBOUND, OUTBOUND
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from api.db_session import get_session

router = APIRouter()

SessionDep = Annotated[AsyncSession, Depends(get_session)]


class WhatsAppMessageIn(BaseModel):
    from_number: str = Field(
        min_length=8, description="Customer phone, international format"
    )
    from_name: str | None = Field(default=None, description="WhatsApp profile name")
    text: str = Field(min_length=1)
    message_id: str | None = Field(
        default=None, description="WhatsApp message id (idempotency)"
    )
    timestamp: datetime | None = None
    direction: str = Field(
        default="in", pattern="^(in|out)$", description="in or out"
    )


class IngestAccepted(BaseModel):
    customer_id: UUID
    recorded: bool
    duplicate: bool = False
    workflow_queued: bool


async def _start_agent(payload: WhatsAppMessageIn) -> bool:
    import structlog
    from env.workflows import env as workflows_env
    from mistralai_capabilities.workflows.client import get_client

    try:
        client = await get_client()
        await client.workflows.execute_workflow_async(
            workflow_identifier="whatsapp_crm_agente",
            input=payload.model_dump(mode="json"),
            deployment_name=workflows_env.deployment_name,
        )
        return True
    except Exception:
        structlog.get_logger(__name__).exception("whatsapp_agent_dispatch_failed")
        return False


@router.post(
    "",
    response_model=IngestAccepted,
    status_code=202,
    operation_id="ingest_whatsapp_message",
)
async def ingest_whatsapp_message(
    session: SessionDep, payload: WhatsAppMessageIn
) -> IngestAccepted:
    customer = await customers_accessor.upsert(
        session,
        phone=payload.from_number,
        source="whatsapp",
        touch_last_contact=True,
    )
    _, created = await interactions_accessor.add(
        session,
        customer_id=customer.id,
        direction=INBOUND if payload.direction == "in" else OUTBOUND,
        text=payload.text,
        wa_message_id=payload.message_id,
        occurred_at=payload.timestamp,
    )
    if not created:
        return IngestAccepted(
            customer_id=customer.id,
            recorded=False,
            duplicate=True,
            workflow_queued=False,
        )
    queued = await _start_agent(payload)
    return IngestAccepted(
        customer_id=customer.id, recorded=True, workflow_queued=queued
    )
