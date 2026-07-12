# Package 3 architecture

Feature UI
→ case search
→ controlled SLS context
→ knowledge retrieval
→ AI provider through existing provider registry
→ strict structured result
→ stored legal analysis
→ action proposals
→ approval
→ execution
→ audit

The package extends the existing `sls_ai_core`; it does not create a parallel AI
gateway. Knowledge retrieval is local lexical retrieval in version 1.0 and can
later be upgraded to embeddings without changing the Legal Intelligence API.

Write actions are restricted to registered tools and require explicit approval.
