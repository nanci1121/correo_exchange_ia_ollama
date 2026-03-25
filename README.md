# Exchange AI Draft
Gestión de correos Exchange 2019 con generación de borradores mediante IA local (Ollama).

## Estructura
```
exchange_ai_draft/
├── .env                      ← Credenciales locales (no versionar)
├── .gitignore
├── config/
│   └── settings.py           ← Carga/normaliza configuración y secretos
├── mcp_server/
│   ├── exchange_service.py   ← Lógica Exchange (servicio)
│   └── exchange_mcp.py       ← Transporte MCP + registro de tools
├── app/
│   ├── app.py                ← App Streamlit (legacy)
│   ├── web_server.py         ← API + servidor web moderno (FastAPI)
│   └── static/               ← Frontend HTML/CSS/JS
├── tests/
│   ├── test_exchange_service.py
│   ├── test_mcp_tools.py
│   └── test_settings.py
└── requirements.txt
```

## Instalación

### 1. Dependencias Python
```bash
python -m venv .venv
.venv\\Scripts\\python.exe -m pip install -r requirements.txt
```

### 2. Ollama + modelo (llama3.1:8b o qwen2.5:7b)
```bash
# Instalar Ollama desde https://ollama.com
ollama pull llama3.1:8b
ollama serve
```

Atajo en este proyecto (VS Code Task):
1. `start-ollama`
2. `pull-ollama-model`

### 3. Configurar credenciales
Rellena `.env` (ejemplo real del proyecto):
```env
usuario_exchange=7766
password_exchange=tu_password
dominio_exchange=cc.local
webservice_exchange=https://mail.huayicompressor.es
```

Opcional: múltiples buzones seleccionables en la app
```env
EXCHANGE_MAILBOXES_JSON=[{"id":"principal","label":"Principal","exchange_email":"alberto.pruebas@huayicompressor.es","exchange_user":"CC\\7766","exchange_password":"tu_password","exchange_server":"mail.huayicompressor.es","exchange_auth":"NTLM","exchange_verify_ssl":true},{"id":"shared","label":"Buzon compartido","exchange_email":"shared@huayicompressor.es","exchange_user":"CC\\7766","exchange_password":"tu_password","exchange_server":"mail.huayicompressor.es"}]
EXCHANGE_ACTIVE_MAILBOX=principal
```

`config/settings.py` lee `.env` automáticamente y construye usuario NTLM (`DOMINIO\\usuario`).

Si el certificado SSL da error, cambia:
```env
EXCHANGE_VERIFY_SSL=False
```

## Arranque

Necesitas **dos terminales**:

### Terminal 1 — MCP Server
```bash
cd exchange_ai_draft
.venv\\Scripts\\python.exe mcp_server\\exchange_mcp.py
```
Verás algo como:
```
INFO Conexión OK — 142 correos en bandeja de entrada
INFO Arrancando MCP Server en 127.0.0.1:8765
```

### Terminal 2 — App Streamlit
```bash
cd exchange_ai_draft
.venv\\Scripts\\python.exe -m streamlit run app\\app.py
```
Abre el navegador en: http://localhost:8501

### Alternativa recomendada — Web moderna (FastAPI + HTML/CSS/JS)
```bash
cd exchange_ai_draft
.venv\\Scripts\\python.exe -m uvicorn app.web_server:app --host 127.0.0.1 --port 9080 --reload
```
Abre el navegador en: http://127.0.0.1:9080

La cabecera muestra estado de IA en vivo:
1. `IA: lista` si Ollama y modelo estan disponibles
2. `IA: revisar Ollama` si falta servicio/modelo

La bandeja incluye selector de buzón para cambiar entre perfiles de `EXCHANGE_MAILBOXES_JSON`.

## Tests y validación

### Pipeline local (comando único)
Modo estricto (espera conteo exacto):
```bash
.venv\\Scripts\\python.exe tools\\quality_check.py --inbox-items 32 --expected-count 32
```

Modo tolerante (producción interna, acepta minimo):
```bash
.venv\\Scripts\\python.exe tools\\quality_check.py --inbox-items 32 --min-count 1
```

Estos comandos ejecutan:
1. Tests unitarios (`tests/`)
2. Smoke test real contra Exchange con `get_inbox(32)`

Tambien puedes lanzarlo desde VS Code Task: `quality-check` o `quality-check-tolerant`.

### Ejecutar tests unitarios
```bash
.venv\\Scripts\\python.exe -m unittest discover -s tests -v
```

### Smoke test MCP + Exchange
```bash
.venv\\Scripts\\python.exe -c "import json; from mcp_server.exchange_mcp import get_inbox; d=json.loads(get_inbox(32)); print('COUNT='+str(len(d)) if isinstance(d,list) else d)"
```

## Flujo de uso
1. La app muestra tu bandeja de entrada de Exchange
2. Haz clic en un correo para abrirlo
3. Pulsa **Generar borrador con IA** → Ollama genera una respuesta
4. Edita el borrador a tu gusto
5. Guarda como borrador en Exchange o envía directamente

## Solución de problemas

| Error | Solución |
|-------|----------|
| `SSLError` | Pon `EXCHANGE_VERIFY_SSL = False` en settings.py |
| `NTLMAuthenticationFailed` | Verifica usuario/contraseña en settings.py |
| `Cannot connect to MCP` | Asegúrate de que el MCP Server está corriendo |
| `Cannot connect to Ollama` | Ejecuta `ollama serve` en otra terminal |
| Respuesta lenta de IA | Normal con CPU — llama3.1:8b tarda ~30-60s sin GPU |
