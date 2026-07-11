# SLS Document Workspace — Unified UI

## Що це

Це основний щоденний інтерфейс для створення документів. Він не замінює
Scenario Designer, а відділяє роботу адвоката від адміністративного налаштування.

Новий маршрут:

```text
/document-engine/workspace/
```

## Робочий процес

1. Обрати тип документа.
2. Обрати справу, клієнта, договір або разову послугу.
3. SLS автоматично:
   - знаходить `scenario.json`;
   - знаходить `template.docx`;
   - отримує дані з CRM;
   - заповнює Smart Form.
4. Користувач доповнює відсутні поля.
5. Відкриває Preview або зберігає фінальний DOCX.

У робочому Workspace немає:
- ручного вибору DOCX;
- marker/mapping/transform;
- діагностичних кроків;
- переходу через старий Designer.

## Файли

Нові:
- `sls_document_engine/workspace_views.py`
- `sls_document_engine/templates/sls_document_engine/document_workspace.html`
- `sls_document_engine/static/sls_document_engine/document_workspace.js`
- `sls_document_engine/static/sls_document_engine/document_workspace.css`

Оновлений:
- `sls_document_engine/urls.py`

## Впровадження

Скопіювати папку `sls_document_engine` з архіву у корінь CRM із заміною.

Потім:

```powershell
python manage.py check
python manage.py check_sls_document_platform --strict
python manage.py check_sls_document_engine --strict
python manage.py runserver
```

Відкрити:

```text
http://127.0.0.1:8000/document-engine/workspace/
```

Міграції не потрібні.

## Додавання нового сценарію

Адміністратор відкриває:

```text
/document-engine/scenario-designer/new/
```

і один раз:

1. задає назву та код;
2. завантажує DOCX;
3. Scanner знаходить маркери;
4. налаштовує mappings;
5. створює Smart Form;
6. зберігає сценарій;
7. перевіряє strict gate.

Після цього сценарій автоматично з'являється у Workspace. Користувачеві не
потрібно знати шлях до DOCX або відкривати Designer.

## Які документи підтримуються

Workspace працює для будь-якого документа SLS, для якого створено канонічну пару:

```text
document_scenarios/<scenario_code>/
    scenario.json
    template.docx
```

Це можуть бути позови, відзиви, заяви, клопотання, адвокатські запити,
апеляційні скарги, договори, листи та інші DOCX-документи. Новий тип документа
не потребує нового Python view: додається новий сценарій і DOCX-шаблон.
