# Test Checklist — SLS Sprint 5.2B Enterprise Metadata Engine

## 1. Запуск

- [ ] `python manage.py runserver` запускається без помилок.
- [ ] Міграції не запитуються.
- [ ] `/document-platform/` відкривається.
- [ ] `/document-studio/` продовжує працювати як compatibility URL.

## 2. Адвокатський запит

- [ ] Сценарій відображається у списку.
- [ ] Пошук справи/договору/досьє/разової послуги працює.
- [ ] Автозаповнення не змінилося.
- [ ] Кнопка preview відображається.
- [ ] Кнопка фінальної генерації відображається.
- [ ] DOCX генерується з еталонного шаблону.
- [ ] PDF створюється.
- [ ] Viewer, Download і Print працюють.
- [ ] Файл зберігається у звичну папку `13_Згенеровані документи`.

## 3. Metadata API

- [ ] Відкрити `/document-engine/definitions/` після входу в SLS.
- [ ] Відповідь містить `schema: 1.0` і definition `advocate_request`.
- [ ] Відкрити `/document-engine/definitions/advocate_request/`.
- [ ] Відповідь містить `metadata`, `groups`, `render`, `validation`.

## 4. Metadata controls

Тест виконувати на копії сценарію або після резервної копії.

- [ ] При видаленні `preview` з `workflow.actions` кнопка preview зникає.
- [ ] При `output.print: false` кнопка друку на сторінці результату зникає.
- [ ] При `output.auto_pdf: false` DOCX генерується без автоматичної PDF-конвертації.
- [ ] При зміні `storage.folder_name` фінальний документ зберігається у визначену підпапку.
- [ ] При `storage.overwrite: false` повторна генерація створює `_v2`, `_v3`, а не перезаписує файл.

## 5. Backward compatibility

- [ ] Старий сценарій без `schema/output/storage/workflow` завантажується з defaults.
- [ ] Template Engine не змінює шрифти/стилі.
- [ ] Обкладинки судової справи та разової послуги працюють.
- [ ] Global Viewer працює для раніше створених DOCX/PDF.

## 6. Негативні тести

- [ ] Непідтримуваний `schema: 9.0` не завантажується й записує помилку в console/log.
- [ ] Абсолютний шлях або `..` у storage metadata відхиляється валідацією.
- [ ] Непідтримуваний output format відхиляється валідацією.
