# Sprint 5.1 — Enterprise Scenario Engine

## Реалізовано

- повністю декларативне завантаження JSON/YAML сценаріїв;
- нормалізація та валідація схеми;
- 20+ типів полів Smart Form;
- автозаповнення через canonical data paths;
- fallback-ланцюжки джерел;
- `readonly_when_autofilled`;
- серверна валідація, regex та `required_if`;
- умовні групи/поля `visible_if`;
- повторювані блоки `repeater`;
- декларативні computed fields, scalar markers і block transforms;
- `lines`, `numbered_list`, `conditional_items`, `repeater`;
- адвокатський запит перенесено на повний scenario JSON без окремої Python-форми;
- сумісність із URL, Viewer, Template Engine і поточними DOCX-шаблонами збережено.

Міграції бази даних не потрібні.
