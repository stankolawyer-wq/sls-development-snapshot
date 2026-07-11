# SLS Sprint 5.2B — Enterprise Metadata Engine

## Мета

Перетворити scenario JSON/YAML на повний `Document Definition`, який декларативно керує не лише полями Smart Form, а й джерелами, output, workflow, storage, permissions, history та майбутнім AI-layer.

## Реалізовано

1. Новий `sls_document_engine/metadata_engine.py`.
2. Metadata schema version `1.0` із валідацією.
3. Автоматична нормалізація старих сценаріїв Sprint 5.0/5.1 до повного definition contract.
4. Метадані документа:
   - identity/version/category/language/jurisdiction/status/author/tags;
   - source policy і priority;
   - output formats, PDF, Viewer, Print, download policy;
   - storage policy та preview folder;
   - workflow actions;
   - role/action permissions;
   - history contract;
   - AI contract;
   - UI metadata.
5. Генерація назви вихідного файлу з підтримкою canonical dotted keys.
6. Папка збереження тепер визначається metadata зі збереженням існуючих defaults SLS.
7. Workflow-кнопки Smart Form керуються metadata.
8. PDF/Viewer/Print/Download у результаті керуються metadata.
9. Доступ до сценарію може обмежуватися групами Django без нового Python-коду.
10. Machine-readable API:
    - `/document-engine/definitions/`
    - `/document-engine/definitions/<scenario_code>/`
11. Еталонний сценарій `advocate_request` переведено на schema 1.0.
12. Додано практичну документацію `document_scenarios/METADATA_SCHEMA_V1.md`.

## Сумісність

- Міграції БД не потрібні.
- Старі URL не змінені.
- Старі сценарії продовжують працювати через безпечні defaults.
- Поточні Template Engine, DOCX, PDF та Viewer не замінюються.

## Межі спринту

`history` та `ai` у Sprint 5.2B є стабільним metadata contract. Повноцінні сервіси version history та AI реалізуються окремими спринтами й не потребуватимуть зміни формату сценаріїв.
