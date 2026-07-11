# SLS Document Viewer

- Додано універсальний переглядач `/document-studio/viewer/?path=...` для DOCX/PDF.
- Додано PDF preview із того самого DOCX через LibreOffice, якщо конвертер доступний.
- Додано друк через `/document-studio/print/?path=...`.
- Додано безпечне завантаження DOCX через існуючий `/document-studio/download/` з перевіркою SLS-шляхів.
- Preview після генерації адвокатського запиту більше не є окремим HTML-документом: SLS показує результат того самого DOCX.
- Старий `/document-builder/` не відновлюється; Document Studio залишається основною точкою генерації.

## Важливо
Для точного PDF preview/друку на Windows бажано встановити LibreOffice або задати змінну середовища `SLS_LIBREOFFICE_PATH` зі шляхом до `soffice.exe`.
