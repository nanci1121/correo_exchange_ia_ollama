"""Modern web server for Exchange AI Draft.

Responsibilities:
- Serve frontend assets.
- Expose HTTP API for inbox, email detail, drafts, send, and AI generation.
- Delegate mailbox operations to mcp_server.exchange_service.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config.settings import DEFAULT_MAILBOX_ID, INBOX_MAX_EMAILS, OLLAMA_BASE_URL, OLLAMA_MODEL
from mcp_server.exchange_service import (
    create_draft,
    fetch_email,
    fetch_inbox,
    list_mailboxes_public,
    mailbox_context,
    search_inbox,
    send_mail,
)


class DraftRequest(BaseModel):
    destinatario: str = Field(min_length=3)
    asunto: str = Field(min_length=1)
    cuerpo: str = Field(min_length=1)
    en_respuesta_a_id: Optional[str] = None
    mailbox_id: Optional[str] = None


class SendRequest(BaseModel):
    destinatario: str = Field(min_length=3)
    asunto: str = Field(min_length=1)
    cuerpo: str = Field(min_length=1)
    mailbox_id: Optional[str] = None


class GenerateRequest(BaseModel):
    remitente: str = ""
    asunto: str = ""
    fecha: str = ""
    cuerpo: str = ""
    instrucciones: str = ""


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Exchange AI Draft Web", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _build_prompt(payload: GenerateRequest) -> str:
    extra = f"Instrucciones adicionales: {payload.instrucciones}\n" if payload.instrucciones else ""
    return (
        "Eres un asistente profesional de correo electronico.\n"
        "Tu tarea es redactar una respuesta profesional al siguiente correo.\n"
        "Escribe SOLO el cuerpo del correo, sin asunto ni encabezados.\n"
        "Usa el mismo idioma que el correo original.\n"
        f"{extra}\n"
        "CORREO ORIGINAL:\n"
        f"De: {payload.remitente}\n"
        f"Asunto: {payload.asunto}\n"
        f"Fecha: {payload.fecha}\n\n"
        f"{payload.cuerpo}\n\n"
        "RESPUESTA:"
    )


@app.get("/")
def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {"ok": True, "service": "exchange-ai-draft-web"}


@app.get("/api/mailbox")
def api_mailbox_context(
    mailbox_id: str = Query(default=DEFAULT_MAILBOX_ID),
) -> Dict[str, str]:
    """Return public identity for selected Exchange mailbox."""
    return mailbox_context(mailbox_id)


@app.get("/api/mailboxes")
def api_mailboxes() -> Dict[str, Any]:
    """Return available mailbox profiles and default mailbox id."""
    return {
        "default_mailbox_id": DEFAULT_MAILBOX_ID,
        "items": list_mailboxes_public(),
    }


@app.get("/api/ai/status")
def ai_status() -> Dict[str, Any]:
    """Return Ollama availability and configured model."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        response.raise_for_status()
        models = [m.get("name", "") for m in response.json().get("models", [])]
        return {
            "ok": True,
            "base_url": OLLAMA_BASE_URL,
            "model": OLLAMA_MODEL,
            "model_available": OLLAMA_MODEL in models,
        }
    except Exception as exc:
        return {
            "ok": False,
            "base_url": OLLAMA_BASE_URL,
            "model": OLLAMA_MODEL,
            "model_available": False,
            "error": str(exc),
        }


@app.get("/api/inbox")
def api_inbox(
    max_items: int = Query(default=INBOX_MAX_EMAILS, ge=1, le=100),
    query: str = Query(default=""),
    mailbox_id: str = Query(default=DEFAULT_MAILBOX_ID),
) -> List[Dict[str, Any]]:
    try:
        if query.strip():
            return search_inbox(query=query.strip(), max_items=max_items, mailbox_id=mailbox_id)
        return fetch_inbox(max_items=max_items, mailbox_id=mailbox_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/email")
def api_email(
    email_id: str = Query(min_length=1),
    changekey: str = Query(min_length=1),
    mailbox_id: str = Query(default=DEFAULT_MAILBOX_ID),
) -> Dict[str, Any]:
    try:
        return fetch_email(email_id=email_id, changekey=changekey, mailbox_id=mailbox_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/draft")
def api_draft(payload: DraftRequest) -> Dict[str, Any]:
    try:
        return create_draft(
            destinatario=payload.destinatario,
            asunto=payload.asunto,
            cuerpo=payload.cuerpo,
            en_respuesta_a_id=payload.en_respuesta_a_id,
            mailbox_id=payload.mailbox_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/send")
def api_send(payload: SendRequest) -> Dict[str, Any]:
    try:
        return send_mail(
            destinatario=payload.destinatario,
            asunto=payload.asunto,
            cuerpo=payload.cuerpo,
            mailbox_id=payload.mailbox_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/generate")
def api_generate(payload: GenerateRequest) -> Dict[str, str]:
    prompt = _build_prompt(payload)
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=120,
        )
        response.raise_for_status()
        generated = response.json().get("response", "").strip()
        return {"text": generated}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo generar borrador: {exc}") from exc
