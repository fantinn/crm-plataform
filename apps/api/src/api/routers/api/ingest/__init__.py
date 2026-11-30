"""Ingest routes for server-to-server events, such as WhatsApp messages from the agent workflow.

Unlike the CRM routes, these are app-authenticated: a shared ingest token, stored as a workspace
secret (``WHATSAPP_INGEST_TOKEN``), is checked on every request.
"""

import os
import secrets
from typing import Annotated

from fastapi import Header, HTTPException, params

# Named segment: ``whatsapp/route.py`` becomes ``/api/ingest/whatsapp``.
segment = "ingest"


async def require_ingest_token(
    x_ingest_token: Annotated[str | None, Header()] = None,
) -> None:
    expected = os.environ.get("WHATSAPP_INGEST_TOKEN", "").strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Ingest is not configured: set WHATSAPP_INGEST_TOKEN",
        )
    if not x_ingest_token or not secrets.compare_digest(x_ingest_token, expected):
        raise HTTPException(status_code=401, detail="Invalid ingest token")


dependencies: tuple[params.Depends, ...] = (params.Depends(require_ingest_token),)
