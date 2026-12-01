"""Interactions: one manually registered message in a customer's conversation history."""

from typing import Annotated

from db.accessors import customers as customers_accessor
from db.accessors import interactions as interactions_accessor
from db.models.interactions import INBOUND, OUTBOUND
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.db_session import get_session
from api.schemas import InteractionCreate, InteractionRead

router = APIRouter()

SessionDep = Annotated[AsyncSession, Depends(get_session)]

DIRECTIONS = {INBOUND, OUTBOUND}


@router.post(
    "",
    response_model=InteractionRead,
    status_code=201,
    operation_id="create_interaction",
)
async def create_interaction(
    session: SessionDep, payload: InteractionCreate
) -> InteractionRead:
    if await customers_accessor.get(session, payload.customer_id) is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    if payload.direction not in DIRECTIONS:
        raise HTTPException(
            status_code=422, detail=f"direction must be one of {sorted(DIRECTIONS)}"
        )
    interaction, _created = await interactions_accessor.add(
        session,
        customer_id=payload.customer_id,
        direction=payload.direction,
        text=payload.text,
    )
    return InteractionRead.model_validate(interaction)
