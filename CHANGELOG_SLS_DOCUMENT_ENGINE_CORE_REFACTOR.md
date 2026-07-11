# Changelog — SLS Document Engine Core Refactor

## Added
- New canonical app `sls_document_engine`.
- Central Template Engine, DOCX Generator, PDF Generator, Viewer Service, Print Service.
- Compatibility wrappers for old document modules.
- Optional canonical route `/document-engine/`.

## Changed
- `sls_document_studio.template_engine` delegates to `sls_document_engine.template_engine`.
- `sls_document_studio.document_viewer` delegates to `sls_document_engine` services.
- `sls_document_viewer.engine` delegates to `sls_document_engine.viewer_service`.
- `sls_document_viewer.views` delegates to `sls_document_engine.views`.

## Not changed
- No DB migrations.
- No user-facing route removal.
- No changes to document templates.
- No changes to Universal Cover Engine.
