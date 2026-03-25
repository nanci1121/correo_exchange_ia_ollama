"""
App Streamlit — Gestión de correos Exchange con IA local (Ollama)
=================================================================
Flujo:
  1. Conecta al MCP Server (Exchange)
  2. Muestra la bandeja de entrada
  3. El usuario selecciona un correo
  4. La IA genera un borrador de respuesta
  5. El usuario edita y guarda el borrador en Exchange

Arrancar:
  streamlit run app.py

Requiere que el MCP Server esté corriendo:
  python mcp_server/exchange_mcp.py
"""

import json
import requests
import streamlit as st
from datetime import datetime
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config.settings import (
    MCP_HOST,
    MCP_PORT,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    INBOX_MAX_EMAILS,
)

# ── Helpers MCP ───────────────────────────────────────────────────────────────

MCP_BASE = f"http://{MCP_HOST}:{MCP_PORT}"

def mcp_call(tool: str, params: dict) -> dict:
    """Llama a una herramienta del MCP Server."""
    try:
        r = requests.post(
            f"{MCP_BASE}/call/{tool}",
            json=params,
            timeout=30,
        )
        r.raise_for_status()
        raw = r.json()
        # FastMCP devuelve {"result": "...json string..."}
        content = raw.get("result", raw)
        if isinstance(content, str):
            return json.loads(content)
        return content
    except requests.exceptions.ConnectionError:
        return {"error": "No se puede conectar al MCP Server. ¿Está arrancado?"}
    except Exception as e:
        return {"error": str(e)}


# ── Helpers Ollama ────────────────────────────────────────────────────────────

def generar_borrador(correo: dict, instrucciones: str = "") -> str:
    """Envía el correo a Ollama y recibe un borrador de respuesta."""
    prompt = f"""Eres un asistente profesional de correo electrónico.
Tu tarea es redactar una respuesta profesional al siguiente correo.
Escribe SOLO el cuerpo del correo, sin asunto ni encabezados.
Usa el mismo idioma que el correo original.
{"Instrucciones adicionales: " + instrucciones if instrucciones else ""}

CORREO ORIGINAL:
De: {correo.get('remitente', '')}
Asunto: {correo.get('asunto', '')}
Fecha: {correo.get('fecha', '')}

{correo.get('cuerpo', '')}

RESPUESTA:"""

    try:
        r = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model":  OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
            },
            timeout=120,
        )
        r.raise_for_status()
        return r.json().get("response", "").strip()
    except requests.exceptions.ConnectionError:
        return "ERROR: No se puede conectar a Ollama. ¿Está corriendo? → ollama serve"
    except Exception as e:
        return f"ERROR generando borrador: {e}"


def formatear_fecha(iso_str: str) -> str:
    """Convierte fecha ISO a formato legible."""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return iso_str


# ── UI ────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Exchange AI Draft",
    page_icon="📧",
    layout="wide",
)

# CSS mínimo
st.markdown("""
<style>
.email-card {
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 6px;
    cursor: pointer;
    background: #fafafa;
}
.email-card:hover { background: #f0f4ff; }
.email-unread { border-left: 4px solid #4A90D9; }
.badge-unread {
    background: #4A90D9;
    color: white;
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 10px;
}
.badge-adjunto { font-size: 12px; color: #888; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📧 Exchange AI Draft")
    st.caption(f"Servidor: mail.huayicompressor.es")
    st.caption(f"Modelo IA: {OLLAMA_MODEL}")

    st.divider()

    max_emails = st.slider("Correos a mostrar", 10, 100, INBOX_MAX_EMAILS, step=10)
    buscar_texto = st.text_input("🔍 Buscar en bandeja", placeholder="Escribe para buscar...")

    st.divider()

    if st.button("🔄 Recargar bandeja", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    # Estado MCP
    mcp_status = requests.get(f"{MCP_BASE}/health", timeout=3) if True else None
    try:
        requests.get(f"{MCP_BASE}/", timeout=2)
        st.success("MCP Server ✅")
    except Exception:
        st.error("MCP Server ❌ no conectado")

    # Estado Ollama
    try:
        requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        st.success(f"Ollama ✅")
    except Exception:
        st.warning("Ollama ⚠️ no detectado")


# ── Estado de sesión ──────────────────────────────────────────────────────────
if "correo_seleccionado" not in st.session_state:
    st.session_state.correo_seleccionado = None
if "borrador_texto" not in st.session_state:
    st.session_state.borrador_texto = ""
if "vista" not in st.session_state:
    st.session_state.vista = "bandeja"   # bandeja | detalle | borrador


# ── VISTA: BANDEJA DE ENTRADA ─────────────────────────────────────────────────
if st.session_state.vista == "bandeja":
    st.header("📥 Bandeja de entrada")

    with st.spinner("Cargando correos desde Exchange..."):
        if buscar_texto:
            data = mcp_call("search_emails", {"query": buscar_texto, "max_items": max_emails})
        else:
            data = mcp_call("get_inbox", {"max_items": max_emails})

    if "error" in data if isinstance(data, dict) else False:
        st.error(f"Error: {data['error']}")
        st.info("Asegúrate de que el MCP Server está arrancado:\n```\npython mcp_server/exchange_mcp.py\n```")
        st.stop()

    emails = data if isinstance(data, list) else []

    if not emails:
        st.info("No hay correos en la bandeja de entrada.")
    else:
        st.caption(f"{len(emails)} correos encontrados")

        for i, email in enumerate(emails):
            leido = email.get("leido", True)
            adjunto = "📎 " if email.get("tiene_adjuntos") else ""
            fecha = formatear_fecha(email.get("fecha", ""))
            remitente = email.get("remitente", "")
            asunto = email.get("asunto", "(sin asunto)")

            col1, col2 = st.columns([4, 1])
            with col1:
                label = f"{'📩' if not leido else '📧'} **{asunto}**"
                if st.button(
                    label,
                    key=f"email_{i}",
                    use_container_width=True,
                    help=f"De: {remitente}",
                ):
                    with st.spinner("Cargando correo completo..."):
                        detalle = mcp_call("get_email", {
                            "email_id":  email["id"],
                            "changekey": email["changekey"],
                        })
                    if "error" not in detalle:
                        st.session_state.correo_seleccionado = detalle
                        st.session_state.vista = "detalle"
                        st.rerun()
                    else:
                        st.error(f"Error: {detalle['error']}")

            with col2:
                st.caption(f"{adjunto}{fecha}")

            if i < len(emails) - 1:
                st.divider()


# ── VISTA: DETALLE DEL CORREO ─────────────────────────────────────────────────
elif st.session_state.vista == "detalle":
    correo = st.session_state.correo_seleccionado

    col_back, col_title = st.columns([1, 6])
    with col_back:
        if st.button("← Volver"):
            st.session_state.vista = "bandeja"
            st.rerun()
    with col_title:
        st.header(correo.get("asunto", "Sin asunto"))

    # Metadatos
    col1, col2, col3 = st.columns(3)
    col1.metric("De", correo.get("remitente", ""))
    col2.metric("Fecha", formatear_fecha(correo.get("fecha", "")))
    adjuntos = correo.get("adjuntos", [])
    col3.metric("Adjuntos", len(adjuntos))

    if adjuntos:
        with st.expander(f"📎 {len(adjuntos)} adjunto(s)"):
            for a in adjuntos:
                st.write(f"• {a['nombre']} ({a.get('tipo', '')})")

    st.divider()

    # Cuerpo del correo
    st.subheader("Contenido del correo")
    with st.container(height=300):
        cuerpo = correo.get("cuerpo", "")
        st.text(cuerpo if cuerpo else "(correo sin contenido de texto)")

    st.divider()

    # Generar borrador con IA
    st.subheader("🤖 Generar borrador de respuesta")

    instrucciones = st.text_input(
        "Instrucciones adicionales para la IA (opcional)",
        placeholder="Ej: responde en inglés, sé breve, pide más información sobre el plazo...",
    )

    col_gen, col_edit = st.columns([1, 1])
    with col_gen:
        if st.button("✨ Generar borrador con IA", type="primary", use_container_width=True):
            with st.spinner(f"Generando borrador con {OLLAMA_MODEL}... (puede tardar 30-60s)"):
                borrador = generar_borrador(correo, instrucciones)
            st.session_state.borrador_texto = borrador
            st.session_state.vista = "borrador"
            st.rerun()

    with col_edit:
        if st.button("✏️ Escribir respuesta manualmente", use_container_width=True):
            remitente_email = correo.get("remitente_email", "")
            asunto_orig = correo.get("asunto", "")
            st.session_state.borrador_texto = ""
            st.session_state.vista = "borrador"
            st.rerun()


# ── VISTA: BORRADOR ───────────────────────────────────────────────────────────
elif st.session_state.vista == "borrador":
    correo = st.session_state.correo_seleccionado

    col_back, col_title = st.columns([1, 6])
    with col_back:
        if st.button("← Volver al correo"):
            st.session_state.vista = "detalle"
            st.rerun()
    with col_title:
        st.header("✏️ Borrador de respuesta")

    # Campos del borrador
    asunto_resp = st.text_input(
        "Asunto",
        value=f"RE: {correo.get('asunto', '')}",
    )
    destinatario = st.text_input(
        "Para",
        value=correo.get("remitente_email", ""),
    )

    st.caption("Cuerpo del mensaje (editable):")
    cuerpo_editado = st.text_area(
        "Cuerpo",
        value=st.session_state.borrador_texto,
        height=350,
        label_visibility="collapsed",
    )

    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        if st.button("💾 Guardar borrador en Exchange", type="primary", use_container_width=True):
            if not destinatario:
                st.error("Indica un destinatario.")
            elif not cuerpo_editado.strip():
                st.error("El borrador está vacío.")
            else:
                with st.spinner("Guardando borrador en Exchange..."):
                    resultado = mcp_call("save_draft", {
                        "destinatario":      destinatario,
                        "asunto":            asunto_resp,
                        "cuerpo":            cuerpo_editado,
                        "en_respuesta_a_id": correo.get("id"),
                    })
                if resultado.get("ok"):
                    st.success("✅ Borrador guardado en tu carpeta Borradores de Exchange.")
                else:
                    st.error(f"Error: {resultado.get('error', 'Desconocido')}")

    with col2:
        if st.button("📤 Enviar ahora", use_container_width=True):
            if not destinatario:
                st.error("Indica un destinatario.")
            else:
                confirmar = st.checkbox("Confirmo que quiero enviar este correo ahora")
                if confirmar:
                    with st.spinner("Enviando..."):
                        resultado = mcp_call("send_email", {
                            "destinatario": destinatario,
                            "asunto":       asunto_resp,
                            "cuerpo":       cuerpo_editado,
                        })
                    if resultado.get("ok"):
                        st.success("✅ Correo enviado.")
                        st.session_state.vista = "bandeja"
                        st.rerun()
                    else:
                        st.error(f"Error: {resultado.get('error', 'Desconocido')}")

    with col3:
        if st.button("🔄 Regenerar IA", use_container_width=True):
            with st.spinner("Regenerando..."):
                nuevo = generar_borrador(correo)
            st.session_state.borrador_texto = nuevo
            st.rerun()
