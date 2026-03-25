"""
Configuración central del proyecto.
Edita este archivo con tus credenciales de Exchange.
"""

import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def _env(*keys: str, default: str = "") -> str:
	"""Devuelve la primera variable de entorno no vacía encontrada."""
	for key in keys:
		value = os.getenv(key)
		if value is not None and str(value).strip() != "":
			return str(value).strip()
	return default


def _normalize_exchange_server(value: str) -> str:
	"""Admite host puro o URL completa y devuelve solo el host para exchangelib."""
	raw = (value or "").strip()
	if not raw:
		return "mail.huayicompressor.es"
	if raw.startswith("http://") or raw.startswith("https://"):
		parsed = urlparse(raw)
		if parsed.hostname:
			return parsed.hostname
	return raw.rstrip("/")


def _build_exchange_user() -> str:
	"""Construye usuario NTLM aceptando DOMAIN\\user o dominio + usuario."""
	user = _env("EXCHANGE_USER", "usuario_exchange")
	domain = _env("EXCHANGE_DOMAIN", "dominio_exchange")

	if "\\" in user:
		return user
	if user and domain:
		domain_short = domain.split(".")[0]
		return f"{domain_short}\\{user}"
	return user


def _build_exchange_email() -> str:
	"""Permite fijar EXCHANGE_EMAIL o derivarlo desde el usuario para pruebas."""
	email = _env("EXCHANGE_EMAIL", "exchange_email")
	if email:
		return email

	user = _env("EXCHANGE_USER", "usuario_exchange")
	alias = user.split("\\")[-1] if user else "tu_usuario"
	mail_domain = _env("MAIL_DOMAIN", default="huayicompressor.es")
	return f"{alias}@{mail_domain}"

# ── Exchange 2019 On-Premises ────────────────────────────────────────────────
EXCHANGE_SERVER   = _normalize_exchange_server(_env("EXCHANGE_SERVER", "webservice_exchange", default="mail.huayicompressor.es"))
EXCHANGE_USER     = _build_exchange_user()   # ej: HUAYI\jlopez
EXCHANGE_PASSWORD = _env("EXCHANGE_PASSWORD", "password_exchange", default="tu_password")
EXCHANGE_EMAIL    = _build_exchange_email()

# NTLM es el estándar para Exchange on-prem con dominio Windows
EXCHANGE_AUTH     = _env("EXCHANGE_AUTH", default="NTLM")

# Ponlo en False si el certificado es autofirmado y da error SSL
EXCHANGE_VERIFY_SSL = _env("EXCHANGE_VERIFY_SSL", default="True").lower() in ("1", "true", "yes", "si", "on")

# ── Ollama ───────────────────────────────────────────────────────────────────
OLLAMA_BASE_URL = _env("OLLAMA_BASE_URL", default="http://localhost:11434")
OLLAMA_MODEL    = _env("OLLAMA_MODEL", default="llama3.1:8b")  # Cambia según el modelo que tengas

# ── MCP Server ───────────────────────────────────────────────────────────────
MCP_HOST = _env("MCP_HOST", default="127.0.0.1")
MCP_PORT = int(_env("MCP_PORT", default="8765"))

# ── App Streamlit ────────────────────────────────────────────────────────────
# Número de correos a mostrar en la bandeja de entrada
INBOX_MAX_EMAILS = int(_env("INBOX_MAX_EMAILS", default="30"))
