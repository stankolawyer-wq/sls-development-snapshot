# Final SLS AI Platform architecture

SLS UI
→ Final Workspace / Document Intelligence / Legal Intelligence
→ AI Gateway
→ Provider Profile
→ Mock or OpenAI Responses API
→ structured result where required
→ audit
→ approval for write actions

## Context UX

The user sees and selects:
- dossier/case label;
- client name;
- document name;
- contract or service label.

The database primary key is retained only in the hidden selected-context object.

## OpenAI integration

- Responses endpoint.
- Structured Outputs through `text.format` JSON Schema.
- `store=false`.
- account-specific model validation through the Models endpoint.
- environment-only secret.
