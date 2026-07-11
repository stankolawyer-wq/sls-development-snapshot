# CHANGELOG — SLS Template Engine Style Fix

## Мета
Виправити ситуацію, коли частина підставленого тексту після генерації DOCX/PDF відображається не у Times New Roman.

## Зміни
- Оновлено `sls_document_studio/template_engine.py`.
- Додано примусове встановлення Times New Roman для динамічно вставлених run-фрагментів.
- Додано підтримку `w:ascii`, `w:hAnsi`, `w:eastAsia`, `w:cs`, щоб український текст не переходив у Calibri/Arial після конвертації через LibreOffice.
- Покращено заміну маркерів, розбитих Word на кілька runs.
- Додано обробку headers/footers для маркерів.
- Збережено bold/italic/underline/size з run, у якому стояв маркер.

## Не змінює
- Моделі бази даних.
- Міграції.
- URL-и.
- Viewer.
- PDF Generator.
