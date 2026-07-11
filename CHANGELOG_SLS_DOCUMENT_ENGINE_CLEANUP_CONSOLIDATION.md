# SLS Document Engine Cleanup & Consolidation

## Мета
Прибрати дублювання між `sls_document_studio`, `sls_document_viewer` та `sls_document_engine` без зміни поведінки для користувача.

## Що змінено
- Канонічний реєстр сценаріїв перенесено у `sls_document_engine.scenarios`.
- Канонічні форми перенесено у `sls_document_engine.forms`.
- Контекст SLS / пошук / автозаповнення / генерація DOCX перенесені у `sls_document_engine.context_provider`.
- `sls_document_studio.scenarios`, `forms`, `studio_engine` залишені як compatibility wrappers.
- `sls_document_studio.views` переведено на імпорти з `sls_document_engine`.
- `viewer_service.cached_pdf_path()` скорочує назви PDF-cache файлів, щоб не створювати наддовгі Windows-шляхи.
- Виправлено синтаксичну помилку/дублювання в `template_engine.py` навколо `elif contract_number`.

## Що НЕ змінюється
- URL `/document-studio/` залишається.
- URL `/sls-viewer/` залишається.
- Viewer працює як раніше.
- Адвокатський запит генерується як раніше.
- Міграції не потрібні.
