# Test Checklist — SLS Document Platform / Scenario Engine

1. Запустити сервер: `python manage.py runserver`.
2. Відкрити `/document-platform/`.
3. Перевірити, що `/document-studio/` також відкривається.
4. Перевірити Dashboard: кнопка веде на SLS Document Platform.
5. Відкрити судову справу в адмінці: кнопка Document Platform працює.
6. Відкрити разову послугу в адмінці: кнопка Document Platform працює.
7. У `/document-platform/` знайти джерело SLS.
8. Запустити сценарій «Адвокатський запит».
9. Перевірити автозаповнення клієнта, договору, вихідного номера.
10. Згенерувати preview DOCX.
11. Перевірити Viewer/PDF/Download.
12. Згенерувати фінальний DOCX.
13. Перевірити, що документ зберігається у правильну папку.
14. Переконатися, що старий шлях `/document-studio/` не зламано.
