"""Service layer for Exchange mailbox operations used by MCP tools."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from exchangelib import (
    Account,
    Configuration,
    Credentials,
    DELEGATE,
    HTMLBody,
    Mailbox,
    Message,
)
from exchangelib.protocol import BaseProtocol, NoVerifyHTTPAdapter

from config.settings import (
    DEFAULT_MAILBOX_ID,
    MAILBOX_PROFILES,
)

log = logging.getLogger(__name__)
DEFAULT_HTTP_ADAPTER_CLS = BaseProtocol.HTTP_ADAPTER_CLS


def _resolve_mailbox_profile(mailbox_id: Optional[str] = None) -> Dict[str, Any]:
    """Resolve mailbox profile by id, fallback to default configured mailbox."""
    profile_id = mailbox_id or DEFAULT_MAILBOX_ID
    profile = MAILBOX_PROFILES.get(profile_id)
    if profile:
        return profile
    return MAILBOX_PROFILES[DEFAULT_MAILBOX_ID]


def list_mailboxes_public() -> List[Dict[str, str]]:
    """Return mailbox profiles without exposing sensitive data."""
    items: List[Dict[str, str]] = []
    for mailbox_id, profile in MAILBOX_PROFILES.items():
        items.append(
            {
                "id": mailbox_id,
                "label": str(profile.get("label", mailbox_id)),
                "exchange_email": str(profile.get("exchange_email", "")),
                "exchange_user": str(profile.get("exchange_user", "")),
            }
        )
    return items


def mailbox_context(mailbox_id: Optional[str] = None) -> Dict[str, str]:
    """Return public context for selected mailbox profile."""
    profile = _resolve_mailbox_profile(mailbox_id)
    return {
        "mailbox_id": str(profile.get("id", DEFAULT_MAILBOX_ID)),
        "label": str(profile.get("label", "")),
        "exchange_email": str(profile.get("exchange_email", "")),
        "exchange_user": str(profile.get("exchange_user", "")),
    }


def get_account(mailbox_id: Optional[str] = None) -> Account:
    """Create and return an authenticated Exchange account for selected mailbox."""
    profile = _resolve_mailbox_profile(mailbox_id)
    verify_ssl = bool(profile.get("exchange_verify_ssl", True))

    if not verify_ssl:
        BaseProtocol.HTTP_ADAPTER_CLS = NoVerifyHTTPAdapter
    else:
        BaseProtocol.HTTP_ADAPTER_CLS = DEFAULT_HTTP_ADAPTER_CLS

    creds = Credentials(
        username=str(profile.get("exchange_user", "")),
        password=str(profile.get("exchange_password", "")),
    )
    config = Configuration(
        server=str(profile.get("exchange_server", "")),
        credentials=creds,
        auth_type=str(profile.get("exchange_auth", "NTLM")),
    )

    return Account(
        primary_smtp_address=str(profile.get("exchange_email", "")),
        config=config,
        autodiscover=False,
        access_type=DELEGATE,
    )


def fetch_inbox(max_items: int, mailbox_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return latest inbox emails as normalized dictionaries."""
    account = get_account(mailbox_id)
    emails: List[Dict[str, Any]] = []

    inbox_items = (
        account.inbox.all()
        .order_by("-datetime_received")
        .only(
            "id",
            "changekey",
            "subject",
            "sender",
            "datetime_received",
            "is_read",
            "has_attachments",
        )[:max_items]
    )

    for item in inbox_items:
        emails.append(
            {
                "id": item.id,
                "changekey": item.changekey,
                "asunto": item.subject or "(sin asunto)",
                "remitente": str(item.sender) if item.sender else "Desconocido",
                "fecha": item.datetime_received.isoformat() if item.datetime_received else "",
                "leido": item.is_read,
                "tiene_adjuntos": item.has_attachments,
            }
        )

    return emails


def fetch_email(email_id: str, changekey: str, mailbox_id: Optional[str] = None) -> Dict[str, Any]:
    """Return a full email by id/changekey with normalized fields."""
    account = get_account(mailbox_id)
    item = account.inbox.get(id=email_id, changekey=changekey)

    to_recipients = [str(r) for r in item.to_recipients] if item.to_recipients else []

    attachments: List[Dict[str, Any]] = []
    if item.attachments:
        for att in item.attachments:
            attachments.append(
                {
                    "nombre": att.name,
                    "tipo": type(att).__name__,
                    "tamaño": getattr(att, "size", None),
                }
            )

    body_text = item.text_body or ""
    if not body_text and item.body:
        body_text = str(item.body)

    return {
        "id": email_id,
        "asunto": item.subject or "(sin asunto)",
        "remitente": str(item.sender) if item.sender else "",
        "remitente_email": item.sender.email_address if item.sender else "",
        "destinatarios": to_recipients,
        "fecha": item.datetime_received.isoformat() if item.datetime_received else "",
        "cuerpo": body_text[:8000],
        "adjuntos": attachments,
    }


def create_draft(
    destinatario: str,
    asunto: str,
    cuerpo: str,
    en_respuesta_a_id: Optional[str] = None,
    mailbox_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Save a message in Exchange drafts."""
    account = get_account(mailbox_id)

    msg = Message(
        account=account,
        folder=account.drafts,
        subject=asunto,
        body=HTMLBody(cuerpo) if "<" in cuerpo else cuerpo,
        to_recipients=[Mailbox(email_address=destinatario)],
    )
    msg.save()

    return {
        "ok": True,
        "mensaje": "Borrador guardado correctamente en Exchange.",
        "asunto": asunto,
        "destinatario": destinatario,
        "draft_id": msg.id,
        "en_respuesta_a_id": en_respuesta_a_id,
    }


def send_mail(
    destinatario: str,
    asunto: str,
    cuerpo: str,
    mailbox_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Send a message through Exchange."""
    account = get_account(mailbox_id)

    msg = Message(
        account=account,
        subject=asunto,
        body=HTMLBody(cuerpo) if "<" in cuerpo else cuerpo,
        to_recipients=[Mailbox(email_address=destinatario)],
    )
    msg.send()

    return {
        "ok": True,
        "mensaje": f"Correo enviado correctamente a {destinatario}.",
    }


def search_inbox(query: str, max_items: int = 20, mailbox_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """Search inbox emails by subject."""
    account = get_account(mailbox_id)

    results = (
        account.inbox.filter(subject__contains=query)
        .order_by("-datetime_received")
        .only("id", "changekey", "subject", "sender", "datetime_received")[:max_items]
    )

    emails: List[Dict[str, Any]] = []
    for item in results:
        emails.append(
            {
                "id": item.id,
                "changekey": item.changekey,
                "asunto": item.subject or "(sin asunto)",
                "remitente": str(item.sender) if item.sender else "",
                "fecha": item.datetime_received.isoformat() if item.datetime_received else "",
            }
        )
    return emails


def inbox_total_count(mailbox_id: Optional[str] = None) -> int:
    """Return total inbox messages for startup connectivity check."""
    return get_account(mailbox_id).inbox.total_count
