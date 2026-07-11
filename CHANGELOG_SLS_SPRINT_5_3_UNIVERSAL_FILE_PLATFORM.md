# SLS Sprint 5.3 — Universal File Platform

## Implemented

- New canonical Django app `sls_file_platform`.
- Universal preview for PDF, office documents, images, video, audio and text files.
- LibreOffice conversion of DOC/DOCX/XLS/XLSX/PPT/PPTX/ODT/ODS/ODP/RTF/CSV to PDF where supported.
- Browser-native image, video and audio players.
- HTTP Range support for video/audio streaming and seeking.
- Safe download fallback for unknown formats.
- File metadata: MIME, extension, size, SHA-256, source and current path.
- Immutable version history with `v1`, `v2`, `v3` numbering.
- Restore of an older version creates a new current version; later versions are never deleted.
- Audit log for create, version, view, download, print and restore operations.
- Integration with court-case documents and client-dossier documents.
- Integration with generated document paths through existing generation models.
- Backfill command for files that already exist in SLS.
- Existing `/sls-viewer/` links remain compatible and now support universal formats.

## Architectural boundary

- Document Platform creates legal documents.
- File Platform registers, versions, previews, streams, downloads and audits every file.
- Existing Document Engine, Scenario Engine, Metadata Engine and Viewer URLs remain operational.

## Database

This sprint adds database models and therefore requires migrations.
