# SLS Document Platform — Sprint 5.0 Scenario Engine

## Зміни
- Перейменовано видимий інтерфейс Document Studio на **SLS Document Platform**.
- Додано сумісний маршрут `/document-platform/`.
- Старий маршрут `/document-studio/` залишено як compatibility route, щоб не зламати існуючі посилання.
- Додано `sls_document_engine/scenario_engine.py` — єдиний Scenario Engine.
- Сценарії тепер можуть зберігатися як JSON у:
  - `sls_document_engine/scenarios/*.json`;
  - `document_scenarios/*.json`.
- Додано перший JSON-сценарій `advocate_request.json`.
- `DynamicStudioForm`, `context_provider`, `sls_document_studio.views` переведено на новий Scenario Engine.
- Template Engine отримав базовий generic-mode: для майбутніх сценаріїв може замінювати маркери з `scenario.markers` без окремого Python-рендера.
- Посилання в Dashboard, картці справи та разовій послузі переведені на `/document-platform/`.

## Принцип
Новий документ у майбутньому має додаватися через:
1. DOCX-шаблон;
2. JSON-сценарій;
3. карту маркерів;
без зміни ядра Document Engine.
