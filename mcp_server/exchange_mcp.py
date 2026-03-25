"""
MCP Server para Exchange 2019 On-Premises — huayicompressor.es
==============================================================
Herramientas expuestas:
  get_inbox      → Bandeja de entrada (lista resumida)
  get_email      → Correo completo por ID
  save_draft     → Guarda borrador en Exchange
  send_email     → Envía correo real
  search_emails  → Busca por texto en asunto/cuerpo

Arrancar:
  python exchange_mcp.py

Requiere:
  pip install fastmcp exchangelib urllib3
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any, Callable, Optional

import fastmcp

sys.path.append(str(Path(__file__).parent.parent))
from config.settings import EXCHANGE_EMAIL, EXCHANGE_SERVER, INBOX_MAX_EMAILS, MCP_HOST, MCP_PORT
from mcp_server.exchange_service import (
    create_draft,
    fetch_email,
    fetch_inbox,
    inbox_total_count,
    search_inbox,
    send_mail,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

def _run_tool(name: str, func: Callable[..., Any], *args: Any, **kwargs: Any) -> str:
    """Execute service call and normalize JSON result/error payloads."""
    try:
        payload = func(*args, **kwargs)
        return json.dumps(payload, ensure_ascii=False, indent=2)
    except Exception as exc:
        log.error("%s error: %s", name, exc)
        return json.dumps({"error": str(exc)}, ensure_ascii=False)


# ── MCP ───────────────────────────────────────────────────────────────────────
mcp = fastmcp.FastMCP("Exchange MCP — huayicompressor.es")


@mcp.tool()
def get_inbox(max_items: int = INBOX_MAX_EMAILS) -> str:
    """
    Devuelve los últimos correos de la bandeja de entrada.
    Retorna JSON con: id, asunto, remitente, fecha, leído, tiene_adjuntos.
    """
    result = _run_tool("get_inbox", fetch_inbox, max_items)
    if '"error"' not in result:
        try:
            count = len(json.loads(result))
            log.info("get_inbox -> %s correos devueltos", count)
        except Exception:
            pass
    return result


@mcp.tool()
def get_email(email_id: str, changekey: str) -> str:
    """
    Devuelve el contenido completo de un correo por su ID.
    Retorna JSON con: asunto, remitente, destinatarios, fecha, cuerpo_texto, adjuntos.
    """
    result = _run_tool("get_email", fetch_email, email_id, changekey)
    if '"error"' not in result:
        try:
            asunto = json.loads(result).get("asunto", "")[:60]
            log.info("get_email -> asunto: %s", asunto)
        except Exception:
            pass
    return result


@mcp.tool()
def save_draft(
    destinatario: str,
    asunto: str,
    cuerpo: str,
    en_respuesta_a_id: Optional[str] = None,
) -> str:
    """
    Guarda un borrador en la carpeta Borradores de Exchange.
    Parámetros:
      destinatario       — email del destinatario (ej: cliente@empresa.com)
      asunto             — asunto del correo
      cuerpo             — texto del correo (puede incluir HTML)
      en_respuesta_a_id  — ID del correo original (opcional, para contexto)
    """
    result = _run_tool(
        "save_draft",
        create_draft,
        destinatario,
        asunto,
        cuerpo,
        en_respuesta_a_id=en_respuesta_a_id,
    )
    if '"error"' not in result:
        log.info("save_draft -> borrador guardado para %s", destinatario)
    return result


@mcp.tool()
def send_email(
    destinatario: str,
    asunto: str,
    cuerpo: str,
) -> str:
    """
    Envía un correo real desde Exchange.
    ¡Úsalo solo cuando el usuario confirme explícitamente el envío!
    """
    result = _run_tool("send_email", send_mail, destinatario, asunto, cuerpo)
    if '"error"' not in result:
        log.info("send_email -> enviado a %s", destinatario)
    return result


@mcp.tool()
def search_emails(query: str, max_items: int = 20) -> str:
    """
    Busca correos en la bandeja de entrada que contengan el texto indicado
    en el asunto o en el cuerpo.
    """
    result = _run_tool("search_emails", search_inbox, query, max_items)
    if '"error"' not in result:
        try:
            count = len(json.loads(result))
            log.info("search_emails '%s' -> %s resultados", query, count)
        except Exception:
            pass
    return result


# ── Arranque ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    log.info(f"Arrancando MCP Server en {MCP_HOST}:{MCP_PORT}")
    log.info(f"Exchange: {EXCHANGE_SERVER} | Cuenta: {EXCHANGE_EMAIL}")

    # Verificar conexión al arrancar
    try:
        count = inbox_total_count()
        log.info(f"Conexion OK - {count} correos en bandeja de entrada")
    except Exception as e:
        log.error(f"No se pudo conectar a Exchange: {e}")
        log.error("Revisa las credenciales en config/settings.py")
        sys.exit(1)

    mcp.run(transport="sse", host=MCP_HOST, port=MCP_PORT)
