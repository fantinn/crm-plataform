"""Dashboard counters for the CRM home screen."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from db.accessors import commitments as commitments_accessor
from db.accessors import customers as customers_accessor
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.db_session import get_session
from api.schemas import CrmSummary

router = APIRouter()

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=CrmSummary, operation_id="get_crm_summary")
async def get_summary(session: SessionDep) -> CrmSummary:
    now = datetime.now(UTC)
    return CrmSummary(
        customers_total=await customers_accessor.count_all(session),
        customers_new_7d=await customers_accessor.count_new_since(
            session, now - timedelta(days=7)
        ),
        commitments_pending=await commitments_accessor.count_by_status(
            session, commitments_accessor.PENDING
        ),
        commitments_next_7d=await commitments_accessor.count_due_between(
            session, now, now + timedelta(days=7)
        ),
    )
