# Sprint 5.5D — Scenario Editor Marker Count Fix

## Причина

Django template містив:

```django
{{ marker_report.summary.unique_markers|default:marker_report.summary.total }}
```

У marker report немає ключа `total`, тому Django під час рендерингу
викидав `VariableDoesNotExist`.

## Виправлення

- marker count обчислюється у `documents_views.py`;
- підтримуються ключі `unique`, `unique_markers`, `total`;
- є fallback на довжину списку markers;
- шаблон використовує лише готове `{{ marker_count }}`.

## Замінити

```text
sls_document_engine/documents_views.py
sls_document_engine/templates/sls_document_engine/documents_scenario_editor.html
```

## Перевірка

```powershell
python manage.py check
python manage.py check_sls_document_platform --strict
python manage.py check_sls_document_engine --strict
python manage.py runserver
```

Після цього відкрити:

```text
/document-engine/documents/library/civil.statement_absence_hearing/edit/
```
