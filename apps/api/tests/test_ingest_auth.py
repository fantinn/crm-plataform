"""The WhatsApp ingest route answers only with the configured token."""

from api.routers.api.ingest import require_ingest_token

import pytest
from fastapi import HTTPException


async def test_503_when_not_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WHATSAPP_INGEST_TOKEN", raising=False)
    with pytest.raises(HTTPException) as raised:
        await require_ingest_token(x_ingest_token="anything")
    assert raised.value.status_code == 503


async def test_401_without_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WHATSAPP_INGEST_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as raised:
        await require_ingest_token(x_ingest_token=None)
    assert raised.value.status_code == 401


async def test_401_with_wrong_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WHATSAPP_INGEST_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as raised:
        await require_ingest_token(x_ingest_token="wrong")
    assert raised.value.status_code == 401


async def test_ok_with_the_configured_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WHATSAPP_INGEST_TOKEN", "secret-token")
    await require_ingest_token(x_ingest_token="secret-token")
