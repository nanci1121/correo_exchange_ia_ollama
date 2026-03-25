---
name: mcp-exchange-validation
description: "Use when: validating MCP server startup, Exchange connectivity, inbox retrieval, tool smoke tests, and regression checks after config or dependency changes. Keywords: MCP, Exchange, conexion, test, smoke, get_inbox."
---

# MCP Exchange Validation Workflow

## Goal
Verify end-to-end MCP and Exchange behavior after any config or code change.

## Smoke flow
1. Activate or call python from .venv.
2. Start MCP server and validate startup logs.
3. Verify Exchange auth success and inbox count.
4. Execute get_inbox with explicit limit (example: 32).
5. Confirm output format and error handling.

## Expected evidence
- Startup log shows host/port and account identifier.
- Connection log reports inbox total without auth errors.
- get_inbox returns JSON list with requested max_items.
- Failures return structured JSON with error field.

## Troubleshooting map
- Invalid credentials: verify domain\\user format and password source.
- SSL errors: review EXCHANGE_VERIFY_SSL and certificate trust.
- Empty or partial inbox: inspect account permissions and folder selection.
- Transport issues: verify MCP host/port and SSE endpoint.

## Done criteria
- A reproducible test command is documented.
- Connection and functional checks both pass.
- Any temporary debug code is removed.
