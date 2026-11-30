"""Customer list, creation, detail and edit."""

from typing import Annotated
from uuid import UUID

from db.accessors import commitments as commitments_accessor
from db.accessors import customers as customers_accessor
from db.accessors import interactions as interactions_accessor
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from api.db_session import get_session
from api.schemas import (
    CommitmentRead,
    CustomerCreate,
    CustomerDetail,
    CustomerList,
    CustomerRead,
    CustomerUpdate,
    InteractionRead,
)

router = APIRouter()

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=CustomerList, operation_id="list_customers")
async def list_customers(
    session: SessionDep,
    search: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CustomerList:
    rows, total = await customers_accessor.search(
        session, query=search, limit=limit, offset=offset
    )
    return CustomerList(
        items=[CustomerRead.model_validate(row) for row in rows],
        total=total,
    )


@router.post(
    "", response_model=CustomerRead, status_code=201, operation_id="create_customer"
)
async def create_customer(session: SessionDep, payload: CustomerCreate) -> CustomerRead:
    customer = await customers_accessor.upsert(
        session,
        phone=payload.phone,
        name=payload.name,
        business_name=payload.business_name,
        source="manual",
    )
    if payload.notes:
        customer = await customers_accessor.update_fields(
            session, customer, notes=payload.notes
        )
    return CustomerRead.model_validate(customer)


@router.get(
    "/{customer_id}", response_model=CustomerDetail, operation_id="get_customer"
)
async def get_customer(session: SessionDep, customer_id: UUID) -> CustomerDetail:
    customer = await customers_accessor.get(session, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    commitments, _ = await commitments_accessor.list_commitments(
        session, customer_id=customer_id, order="desc"
    )
    history = await interactions_accessor.list_for_customer(session, customer_id)
    return CustomerDetail(
        **CustomerRead.model_validate(customer).model_dump(),
        commitments=[CommitmentRead.model_validate(row) for row in commitments],
        interactions=[InteractionRead.model_validate(row) for row in history],
    )


@router.patch(
    "/{customer_id}", response_model=CustomerRead, operation_id="update_customer"
)
async def update_customer(
    session: SessionDep, customer_id: UUID, payload: CustomerUpdate
) -> CustomerRead:
    customer = await customers_accessor.get(session, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    customer = await customers_accessor.update_fields(
        session,
        customer,
        name=payload.name,
        business_name=payload.business_name,
        notes=payload.notes,
    )
    return CustomerRead.model_validate(customer)
