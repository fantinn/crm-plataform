"""Agente WhatsApp -> CRM.

Disparado pela rota de ingest (``POST /api/ingest/whatsapp``) para cada mensagem nova:

1. grava a mensagem e o cliente no banco;
2. extrai com LLM: nome do cliente, nome do negócio e compromissos
   ("na terça feira tu me manda mensagem" vira uma data concreta);
3. aplica a extração no CRM (nome, negócio, compromisso);
4. se há compromisso, dorme de forma durável até a data prometida
   e dispara o lembrete no canal configurado (``REMINDER_WEBHOOK_URL``).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from mistralai import workflows
from pydantic import BaseModel, Field

REMINDER_WEBHOOK_URL_ENV = "REMINDER_WEBHOOK_URL"
REMINDER_API_TOKEN_ENV = "REMINDER_API_TOKEN"


class WhatsAppMessageIn(BaseModel):
    from_number: str = Field(min_length=8)
    from_name: str | None = None
    text: str = Field(min_length=1)
    message_id: str | None = None
    timestamp: datetime | None = None


class Extraction(BaseModel):
    customer_name: str | None = Field(
        default=None, description="Nome próprio do cliente, se mencionado na mensagem"
    )
    business_name: str | None = Field(
        default=None, description="Nome do negócio/empresa do cliente, se mencionado"
    )
    commitment: str | None = Field(
        default=None, description="Compromisso que o cliente assumiu, em uma frase"
    )
    commitment_date: datetime | None = Field(
        default=None,
        description=(
            "Data/hora do compromisso prometido pelo cliente, ISO 8601. "
            "Datas relativas como 'terça feira' viram a data concreta da próxima ocorrência."
        ),
    )
    summary: str = ""


class AgentResult(BaseModel):
    customer_id: str
    customer_upserted: bool
    commitment_created: bool
    commitment_id: str | None = None
    reminder_scheduled: bool
    notes: list[str] = Field(default_factory=list)


@workflows.activity()
async def record_message(payload: dict[str, Any]) -> dict[str, Any]:
    from db.accessors import customers as customers_accessor
    from db.accessors import interactions as interactions_accessor
    from db.engine import get_session_maker
    from db.models.interactions import INBOUND

    message = WhatsAppMessageIn.model_validate(payload)
    async with get_session_maker()() as session:
        customer = await customers_accessor.upsert(
            session,
            phone=message.from_number,
            name=message.from_name,
            source="whatsapp",
            touch_last_contact=True,
        )
        _, created = await interactions_accessor.add(
            session,
            customer_id=customer.id,
            direction=INBOUND,
            text=message.text,
            wa_message_id=message.message_id,
            occurred_at=message.timestamp,
        )
        return {
            "customer_id": str(customer.id),
            "customer_name": customer.name,
            "recorded": created,
        }


@workflows.activity()
async def extract_facts(payload: dict[str, Any]) -> dict[str, Any]:
    from mistralai.workflows.plugins.mistralai import (
        ChatCompletionRequest,
        SystemMessage,
        UserMessage,
        chat_parse_to_model,
    )

    message = WhatsAppMessageIn.model_validate(payload)
    today = datetime.now(UTC).date().isoformat()
    request = ChatCompletionRequest(
        model="mistral-small-latest",
        messages=[
            SystemMessage(
                content=(
                    "Você extrai dados de conversas de WhatsApp de um vendedor com clientes. "
                    f"Hoje é {today} (a semana começa na segunda). Extraia apenas o que está explícito ou "
                    "diretamente implícito na mensagem. Datas relativas como 'terça feira' devem virar "
                    "a data concreta da próxima ocorrência, no fuso America/Sao_Paulo. Não invente dados."
                )
            ),
            UserMessage(
                content=(
                    f"Telefone do cliente: {message.from_number}\n"
                    f"Nome no perfil do WhatsApp: {message.from_name or 'desconhecido'}\n"
                    f"Mensagem: {message.text}"
                )
            ),
        ],
    )
    extraction = await chat_parse_to_model(Extraction, request)
    return extraction.model_dump(mode="json")


@workflows.activity()
async def apply_extraction(
    customer_id: str, extraction: dict[str, Any]
) -> dict[str, Any]:
    from db.accessors import commitments as commitments_accessor
    from db.accessors import customers as customers_accessor
    from db.engine import get_session_maker

    facts = Extraction.model_validate(extraction)
    async with get_session_maker()() as session:
        customer = await customers_accessor.get(session, UUID(customer_id))
        if customer is None:
            return {"customer_found": False, "commitment_id": None}
        updated = await customers_accessor.update_fields(
            session,
            customer,
            name=facts.customer_name,
            business_name=facts.business_name,
        )
        commitment_id = None
        if facts.commitment and facts.commitment_date:
            commitment = await commitments_accessor.create(
                session,
                customer_id=updated.id,
                description=facts.commitment,
                promised_at=facts.commitment_date,
                origin="agent",
            )
            commitment_id = str(commitment.id) if commitment else None
        return {
            "customer_found": True,
            "commitment_id": commitment_id,
            "promised_at": facts.commitment_date.isoformat()
            if facts.commitment_date
            else None,
        }


@workflows.activity()
async def dispatch_reminder(payload: dict[str, Any]) -> dict[str, Any]:
    import os

    import httpx
    from db.accessors import commitments as commitments_accessor
    from db.engine import get_session_maker

    commitment_id = payload["commitment_id"]
    text = payload["message"]
    webhook = os.environ.get(REMINDER_WEBHOOK_URL_ENV, "").strip()
    if webhook:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                webhook,
                json={"text": text},
                headers={
                    "Authorization": f"Bearer {os.environ.get(REMINDER_API_TOKEN_ENV, '')}"
                },
            )
            response.raise_for_status()
    async with get_session_maker()() as session:
        commitment = await commitments_accessor.get(session, UUID(commitment_id))
        if commitment is not None:
            await commitments_accessor.mark_reminded(session, commitment)
    return {"ok": True, "notified": bool(webhook)}


@workflows.workflow.define(name="whatsapp_crm_agente")
class WhatsAppCrmAgente:
    @workflows.workflow.entrypoint
    async def run(self, message: WhatsAppMessageIn) -> AgentResult:
        payload = message.model_dump(mode="json")
        recorded = await record_message(payload)

        notes: list[str] = []
        if not recorded["recorded"]:
            notes.append("mensagem duplicada; nada a fazer")
            return AgentResult(
                customer_id=recorded["customer_id"],
                customer_upserted=False,
                commitment_created=False,
                reminder_scheduled=False,
                notes=notes,
            )

        extraction = await extract_facts(payload)
        applied = await apply_extraction(recorded["customer_id"], extraction)

        reminder_scheduled = False
        if applied.get("commitment_id"):
            promised_at = datetime.fromisoformat(applied["promised_at"])
            now = workflows.workflow.now()
            await workflows.workflow.sleep(max(promised_at - now, timedelta(0)))
            commitment = await load_commitment(applied["commitment_id"])
            if commitment is not None:
                result = await dispatch_reminder(
                    {
                        "commitment_id": applied["commitment_id"],
                        "message": (
                            f"Lembrete: {commitment['customer_label']} prometeu "
                            f"'{commitment['description']}' para {applied['promised_at']}."
                        ),
                    }
                )
                reminder_scheduled = bool(result.get("ok"))
                notes.append(f"lembrete: {result}")
        else:
            notes.append("nenhum compromisso detectado")

        return AgentResult(
            customer_id=recorded["customer_id"],
            customer_upserted=bool(applied.get("customer_found")),
            commitment_created=bool(applied.get("commitment_id")),
            commitment_id=applied.get("commitment_id"),
            reminder_scheduled=reminder_scheduled,
            notes=notes,
        )


@workflows.activity()
async def load_commitment(commitment_id: str) -> dict[str, Any] | None:
    from db.accessors import commitments as commitments_accessor
    from db.accessors import customers as customers_accessor
    from db.engine import get_session_maker

    async with get_session_maker()() as session:
        commitment = await commitments_accessor.get(session, UUID(commitment_id))
        if commitment is None or commitment.status != commitments_accessor.PENDING:
            return None
        customer = await customers_accessor.get(session, commitment.customer_id)
        label = (
            customer.name or customer.business_name or customer.phone
            if customer
            else ""
        )
        return {"description": commitment.description, "customer_label": label}
