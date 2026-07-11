# SLS Sprint 5.5B — Stage 2.2C HOTFIX

Замініть лише файл:

```text
sls_document_engine/mapping_engine.py
```

Причина виправлення: атрибут dataclass `field` перекривав імпортовану функцію `dataclasses.field`, через що модуль падав під час імпорту з помилкою `TypeError: 'str' object is not callable`.

Після заміни виконайте:

```powershell
python manage.py check
python manage.py runserver
```

Міграції не потрібні.
