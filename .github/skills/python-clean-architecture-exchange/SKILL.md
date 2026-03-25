---
name: python-clean-architecture-exchange
description: "Use when: refactor Python backend, split modules by responsibility, define clear boundaries between app/config/mcp_server, reduce coupling, improve maintainability and testability for Exchange integrations. Keywords: arquitectura, estructura, responsabilidad, refactor, modularizar."
---

# Python Clean Architecture for Exchange

## Goal
Keep each file with one clear responsibility and predictable dependencies.

## Principles
- One module, one reason to change.
- Isolate transport layer from business logic.
- Keep config loading separate from runtime logic.
- Avoid circular imports and hidden side effects.
- Prefer explicit function inputs over global state.

## Recommended boundaries
- app/: UI or presentation orchestration only.
- config/: environment parsing, validation, defaults.
- mcp_server/: protocol transport and tool registration only.
- service layer (future): Exchange business use cases.
- adapters layer (future): exchangelib and external APIs.

## Refactor checklist
1. Move data access calls to dedicated service helpers.
2. Keep tool handlers thin: parse input, call service, format output.
3. Validate and normalize data at module edges.
4. Add type hints and return contracts for all public functions.
5. Ensure logs are useful but do not leak secrets.

## Done criteria
- File responsibilities are documented in module docstrings.
- No business logic duplicated across app and mcp_server.
- Public functions have clear, typed interfaces.
