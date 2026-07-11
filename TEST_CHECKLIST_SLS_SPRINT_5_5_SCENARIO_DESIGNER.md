# Test checklist — Sprint 5.5 Scenario Designer

1. `python manage.py check`
2. Запустити сервер і відкрити `/document-engine/scenario-designer/` під staff/superuser.
3. Відкрити `advocate_request`; перевірити groups, fields, computed, scalars, blocks.
4. Натиснути `Перевірити`; переконатися, що виведено marker report.
5. Зберегти без змін; перевірити створення/оновлення `document_scenarios/advocate_request.json`.
6. Відкрити `/document-platform/` і згенерувати адвокатський запит.
7. Створити новий сценарій, завантажити DOCX, додати групу і поля, scalar mapping, зберегти.
8. Перевірити появу нового сценарію у Document Platform без Python-коду.
9. Дублювати сценарій і експортувати JSON.
10. Перевірити, що non-staff користувач не має доступу до Designer.
