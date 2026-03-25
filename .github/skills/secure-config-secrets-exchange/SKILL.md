---
name: secure-config-secrets-exchange
description: "Use when: handling credentials, .env, settings.py, secret management, auth hardening, logging safety, or security review for Exchange/NTLM setup. Keywords: seguridad, credenciales, secretos, .env, NTLM, hardening."
---

# Secure Config and Secrets for Exchange

## Goal
Protect credentials and reduce security risk while keeping local development usable.

## Required practices
- Read secrets from environment variables or .env only.
- Never hardcode username, password, tokens, or private URLs in source.
- Keep .env out of git and logs.
- Redact secret values from exceptions and debug output.
- Use least-privilege mailbox/account whenever possible.

## Validation checklist
1. Confirm settings module supports env overrides for all sensitive fields.
2. Confirm logs show account alias only, never passwords.
3. Confirm SSL verification setting is explicit and documented.
4. Confirm fallback defaults are safe and non-production where needed.
5. Confirm errors are actionable without exposing secrets.

## Anti-patterns
- Printing loaded config dictionary directly.
- Committing sample values that look like real credentials.
- Mixing secret parsing with business logic.

## Done criteria
- Sensitive config is centralized.
- No plaintext secrets in tracked files.
- Security review notes are included in PR summary.
