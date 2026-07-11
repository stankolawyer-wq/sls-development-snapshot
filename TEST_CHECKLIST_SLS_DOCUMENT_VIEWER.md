# Test checklist — SLS Document Viewer

1. Замінити файли з ZIP.
2. Запустити `python manage.py runserver`.
3. Відкрити `/document-studio/`.
4. Обрати джерело SLS і сценарій `Адвокатський запит`.
5. Заповнити поля і натиснути `Створити preview DOCX`.
6. Перевірити кнопку `Відкрити preview`.
7. Перевірити кнопку `Завантажити DOCX`.
8. Перевірити кнопку `Друк`.
9. Натиснути `Згенерувати фінальний DOCX` і повторити пункти 6–8.
10. Якщо PDF preview не показується, перевірити наявність LibreOffice або `SLS_LIBREOFFICE_PATH`.
