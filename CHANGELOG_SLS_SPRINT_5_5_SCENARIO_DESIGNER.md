# Sprint 5.5 — SLS Scenario Designer

## Реалізовано
- staff-only Scenario Designer на `/document-engine/scenario-designer/`;
- візуальний паспорт документа, sources, Smart Form groups/fields, render mappings, metadata, workflow, storage і history;
- створення `scenario.json` без ручного написання JSON;
- завантаження DOCX у `document_scenarios/templates/<code>/template.docx`;
- редагування чинних сценаріїв, включно з bundled `advocate_request` (при збереженні створюється project override);
- дублювання, експорт і видалення project scenarios;
- DOCX marker scanner і звіт: unmapped markers / mappings without DOCX marker;
- валідація Scenario Engine перед збереженням;
- чинні Scenario Engine, Template Engine, Viewer та File Platform не змінюють поведінку.

## Без міграцій БД
Сценарії залишаються файловими assets і придатні для Git review.
