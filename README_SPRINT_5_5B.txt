SLS Sprint 5.5B — Enterprise Scenario Wizard UI

Замінити папку sls_document_engine з пакета у корені проєкту з об'єднанням/заміною файлів.

Змінено лише frontend:
- designer_form.html
- designer_list.html
- scenario_designer.css
- scenario_designer.js

Backend Sprint 5.5A не змінюється. Міграції не потрібні.

Після заміни:
python manage.py check
python manage.py runserver

Перевірити:
1. /document-engine/scenario-designer/
2. Новий сценарій
3. Редагування advocate_request
4. Усі 7 кроків, Назад/Далі
5. Додавання групи та поля
6. Перевірити і Зберегти сценарій
