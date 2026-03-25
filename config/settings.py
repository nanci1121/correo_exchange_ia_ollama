"""
Configuración central del proyecto.
Edita este archivo con tus credenciales de Exchange.
"""

import json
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


def _to_bool(value: str, default: bool = True) -> bool:
	raw = (value or "").strip().lower()
	if raw == "":
		return default
	return raw in ("1", "true", "yes", "si", "on")


def _build_default_mailbox_profile() -> dict:
	"""Perfil por defecto para compatibilidad con configuración previa."""
	return {
		"id": "default",
		"label": "Buzon principal",
		"exchange_server": EXCHANGE_SERVER,
		"exchange_user": EXCHANGE_USER,
		"exchange_password": EXCHANGE_PASSWORD,
		"exchange_email": EXCHANGE_EMAIL,
		"exchange_auth": EXCHANGE_AUTH,
		"exchange_verify_ssl": EXCHANGE_VERIFY_SSL,
	}


def _normalize_mailbox_profile(raw: dict, idx: int) -> dict:
	"""Normaliza un perfil de buzón leído desde JSON del entorno."""
	mailbox_id = str(raw.get("id") or f"mailbox_{idx + 1}").strip()
	label = str(raw.get("label") or mailbox_id).strip()

	server = _normalize_exchange_server(str(raw.get("exchange_server") or EXCHANGE_SERVER))
	user = str(raw.get("exchange_user") or EXCHANGE_USER).strip()
	password = str(raw.get("exchange_password") or EXCHANGE_PASSWORD).strip()
	email = str(raw.get("exchange_email") or EXCHANGE_EMAIL).strip()
	auth = str(raw.get("exchange_auth") or EXCHANGE_AUTH).strip() or "NTLM"
	verify_ssl_raw = raw.get("exchange_verify_ssl")
	if isinstance(verify_ssl_raw, bool):
		verify_ssl = verify_ssl_raw
	else:
		verify_ssl = _to_bool(str(verify_ssl_raw), default=EXCHANGE_VERIFY_SSL)

	return {
		"id": mailbox_id,
		"label": label,
		"exchange_server": server,
		"exchange_user": user,
		"exchange_password": password,
		"exchange_email": email,
		"exchange_auth": auth,
		"exchange_verify_ssl": verify_ssl,
	}


def _build_mailbox_profiles() -> dict:
	"""Construye perfiles de buzón desde EXCHANGE_MAILBOXES_JSON o fallback único."""
	raw_json = _env("EXCHANGE_MAILBOXES_JSON", default="")
	if not raw_json:
		default_profile = _build_default_mailbox_profile()
		return {default_profile["id"]: default_profile}

	try:
		parsed = json.loads(raw_json)
		if not isinstance(parsed, list) or not parsed:
			raise ValueError("EXCHANGE_MAILBOXES_JSON debe ser lista no vacía")

		profiles = {}
		for idx, item in enumerate(parsed):
			if not isinstance(item, dict):
				continue
			profile = _normalize_mailbox_profile(item, idx)
			profiles[profile["id"]] = profile

		if profiles:
			return profiles
	except Exception:
		pass

	default_profile = _build_default_mailbox_profile()
	return {default_profile["id"]: default_profile}

# ── Exchange 2019 On-Premises ────────────────────────────────────────────────
EXCHANGE_SERVER   = _normalize_exchange_server(_env("EXCHANGE_SERVER", "webservice_exchange", default="mail.huayicompressor.es"))
EXCHANGE_USER     = _build_exchange_user()   # ej: HUAYI\jlopez
EXCHANGE_PASSWORD = _env("EXCHANGE_PASSWORD", "password_exchange", default="tu_password")
EXCHANGE_EMAIL    = _build_exchange_email()

# NTLM es el estándar para Exchange on-prem con dominio Windows
EXCHANGE_AUTH     = _env("EXCHANGE_AUTH", default="NTLM")

# Ponlo en False si el certificado es autofirmado y da error SSL
EXCHANGE_VERIFY_SSL = _env("EXCHANGE_VERIFY_SSL", default="True").lower() in ("1", "true", "yes", "si", "on")

# Perfiles de buzón seleccionables en la app.
# Formato .env:
# EXCHANGE_MAILBOXES_JSON=[{"id":"principal","label":"Principal","exchange_email":"x@empresa.com","exchange_user":"DOM\\user","exchange_password":"..."}]
MAILBOX_PROFILES = _build_mailbox_profiles()
DEFAULT_MAILBOX_ID = _env("EXCHANGE_ACTIVE_MAILBOX", default=next(iter(MAILBOX_PROFILES.keys())))
if DEFAULT_MAILBOX_ID not in MAILBOX_PROFILES:
	DEFAULT_MAILBOX_ID = next(iter(MAILBOX_PROFILES.keys()))

# ── Ollama ───────────────────────────────────────────────────────────────────
OLLAMA_BASE_URL = _env("OLLAMA_BASE_URL", default="http://localhost:11434")
OLLAMA_MODEL    = _env("OLLAMA_MODEL", default="llama3.1:8b")  # Cambia según el modelo que tengas

# ── MCP Server ───────────────────────────────────────────────────────────────
MCP_HOST = _env("MCP_HOST", default="127.0.0.1")
MCP_PORT = int(_env("MCP_PORT", default="8765"))

# ── App Streamlit ────────────────────────────────────────────────────────────
# Número de correos a mostrar en la bandeja de entrada
INBOX_MAX_EMAILS = int(_env("INBOX_MAX_EMAILS", default="30"))
