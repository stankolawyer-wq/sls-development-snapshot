SLS Document Studio — Advocate Request Stable Scenario

Замінити файли у проєкті:
- sls_document_studio/forms.py
- sls_document_studio/scenarios.py
- sls_document_studio/studio_engine.py
- sls_document_studio/template_renderer.py
- sls_document_studio/docx_templates/advocate_request_enterprise.docx

Міграції не потрібні.
Після заміни:
python manage.py runserver

Перевірити:
1. /document-studio/
2. Вибрати джерело: справа/договір/досьє/разова послуга.
3. Сценарій: Адвокатський запит.
4. Перевірити автозаповнення: клієнт, договір, дата, вихідний номер.
5. Заповнити: адресат, адреса, email, обставини, що просимо надати, № ордеру.
6. За потреби поставити галочку "Додати копію договору до додатків".
7. Згенерувати DOCX.
