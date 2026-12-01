"""Commitments: what customers promised, and when."""

from datetime import timedelta
from typing import Annotated
from uuid import UUID

from db.accessors import commitments as commitments_accessor
from db.accessors import customers as customers_accessor
from db.models.commitments import STATUSES
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from api.db_session import get_session
from api.schemas import (
    CommitmentCreate,
    CommitmentList,
    CommitmentRead,
    CommitmentStatusUpdate,
)

router = APIRouter()

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=CommitmentList, operation_id="list_commitments")
async def list_commitments(
    session: SessionDep,
    status: Annotated[str | None, Query(max_length=20)] = None,
    customer_id: Annotated[UUID | None, Query()] = None,
    upcoming_days: Annotated[int | None, Query(ge=1, le=90)] = None,
    order: Annotated[str, Query(pattern="^(asc|desc)$")] = "asc",
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CommitmentList:
    if status is not None and status not in STATUSES:
        raise HTTPException(status_code=422, detail=f"status must be one of {STATUSES}")
    due_before = None
    if upcoming_days is not None:
        from datetime import UTC, datetime

        due_before = datetime.now(UTC) + timedelta(days=upcoming_days)
    rows, total = await commitments_accessor.list_commitments(
        session,
        customer_id=customer_id,
        status=status,
        due_before=due_before,
        order=order,
        limit=limit,
        offset=offset,
    )
    phones: dict[UUID, str] = {}
    for row in rows:
        if row.customer_id not in phones:
            customer = await customers_accessor.get(session, row.customer_id)
            phones[row.customer_id] = customer.phone if customer else ""
    return CommitmentList(
        items=[
            CommitmentRead.model_validate(row).model_copy(
                update={"customer_phone": phones.get(row.customer_id) or None}
            )
            for row in rows
        ],
        total=total,
    )


@router.post(
    "", response_model=CommitmentRead, status_code=201, operation_id="create_commitment"
)
async def create_commitment(
    session: SessionDep, payload: CommitmentCreate
) -> CommitmentRead:
    if await customers_accessor.get(session, payload.customer_id) is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    commitment = await commitments_accessor.create(
        session,
        customer_id=payload.customer_id,
        description=payload.description,
        promised_at=payload.promised_at,
        origin="manual",
    )
    if commitment is None:
        raise HTTPException(status_code=409, detail="Commitment already pending")
    return CommitmentRead.model_validate(commitment)


@router.patch(
    "/{commitment_id}",
    response_model=CommitmentRead,
    operation_id="update_commitment_status",
)
async def update_commitment_status(
    session: SessionDep, commitment_id: UUID, payload: CommitmentStatusUpdate
) -> CommitmentRead:
    commitment = await commitments_accessor.get(session, commitment_id)
    if commitment is None:
        raise HTTPException(status_code=404, detail="Commitment not found")
    try:
        commitment = await commitments_accessor.set_status(
            session, commitment, payload.status
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return CommitmentRead.model_validate(commitment)
