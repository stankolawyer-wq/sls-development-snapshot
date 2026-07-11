# SLS Document Engine Refactor — Audit & Migration Plan v1.0

## Мета
Без зміни поведінки для користувача створити єдине ядро Document-напрямку: `sls_document_engine`.
Поточні робочі маршрути `/document-studio/` і `/sls-viewer/` залишаються стабільними.

## Поточний стан
У коді існують кілька document-модулів:
- `document_generation` — історичний модуль генерації документів/обкладинок;
- `sls_document_studio` — сценарії, форми, генерація адвокатського запиту;
- `sls_document_viewer` — глобальний viewer, PDF preview, download, print;
- `document_builder` — legacy cover helper.

Основна проблема: робоча логіка розкладена по різних модулях. Це створює ризик дублювання і майбутніх поломок.

## Прийняте рішення
Створити новий внутрішній модуль:

```text
sls_document_engine/
├── template_engine.py
├── docx_generator.py
├── pdf_generator.py
├── viewer_service.py
├── print_service.py
├── services.py
├── views.py
├── urls.py
└── templates/sls_document_engine/
```

Старі модулі на цьому етапі НЕ видаляються. Вони стають compatibility wrappers.

## Що змінено в цьому пакеті
1. Додано `sls_document_engine` як канонічне ядро.
2. Перенесено стабільний Template Engine у `sls_document_engine.template_engine`.
3. Перенесено глобальний Viewer/PDF service у `sls_document_engine.viewer_service`.
4. Додано фасади:
   - `docx_generator.py`;
   - `pdf_generator.py`;
   - `print_service.py`;
   - `services.py`.
5. `sls_document_studio.template_engine` тепер імпортує з нового ядра.
6. `sls_document_studio.document_viewer` тепер імпортує з нового ядра.
7. `sls_document_viewer.engine` тепер імпортує з нового ядра.
8. `sls_document_viewer.views` тепер делегує у `sls_document_engine.views`.
9. Додано `sls_document_engine` в `INSTALLED_APPS`.
10. Додано необов'язковий маршрут `/document-engine/` для канонічного ядра.

## Що НЕ змінено
- URL `/document-studio/`;
- URL `/sls-viewer/`;
- сценарій адвокатського запиту;
- шаблон адвокатського запиту;
- Universal Cover Engine;
- моделі бази даних;
- міграції.

## Ризики
Мінімальні, тому що старі публічні імпорти і маршрути збережені.

## Тест після впровадження
1. `python manage.py runserver`.
2. Відкрити Dashboard.
3. Згенерувати адвокатський запит через `/document-studio/`.
4. Перевірити DOCX, PDF, Viewer.
5. Згенерувати обкладинку судової справи.
6. Перевірити `/sls-viewer/?path=...`.
7. Перевірити `/document-engine/?path=...` для того самого файлу.

## Наступний етап
Після успішного тесту можна поступово прибирати дублювання з `sls_document_studio` і `sls_document_viewer`, але тільки після freeze цього пакета.
