# Test checklist — Sprint 5.3 Universal File Platform

## Installation

1. Replace files from the package, preserving folders.
2. Run `python manage.py migrate`.
3. Run `python manage.py sync_sls_files` once to register existing files.
4. Start `python manage.py runserver`.

## Court-case documents

- Open an existing PDF.
- Open a DOCX and confirm PDF preview through LibreOffice.
- Upload and open JPG/PNG.
- Upload and open MP4; test play, pause and seeking.
- Upload and open MP3/WAV.
- Open TXT/CSV/JSON.
- Open an unsupported format and confirm download remains available.

## Client dossier documents

Repeat the same checks from the Client Documents admin.

## Versions

- Replace a file in an existing document and save.
- Confirm a new version is created, rather than overwriting history.
- Open each historical version.
- Restore an older version.
- Confirm restoration creates a new version and does not delete newer ones.

## Existing document workflow regression

- Generate an advocate request.
- Preview PDF.
- Download DOCX.
- Open version history.
- Generate a case cover and service cover.
- Confirm `/document-platform/`, `/document-studio/`, `/sls-viewer/` and `/document-engine/definitions/` still work.

## Security

- A path outside configured SLS roots must not open.
- All File Platform routes require authentication.
- Restore is restricted to staff users.
