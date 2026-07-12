# SLS AI Legal Intelligence — Strict Object Schema Fix

## Причина

OpenAI strict Structured Outputs вимагає для кожного object schema:

```python
"additionalProperties": False
```

`next_actions[].payload` мав `additionalProperties=True`, тому OpenAI відхиляв
`legal_case_analysis`.

## Виправлення

Payload AI-пропозиції тепер має фіксовану структуру:

```json
{
  "case_id": "25",
  "title": "Перевірити матеріали справи",
  "description": "..."
}
```

## Замінити

```text
sls_ai_core/legal_intelligence/schemas.py
sls_ai_core/tests/test_legal_strict_object_schema.py
```

Міграції не потрібні.

## Перевірка

```powershell
python manage.py check
python manage.py test sls_ai_core.tests
python manage.py check_sls_ai_legal_intelligence --strict
python manage.py check_sls_ai_platform --strict
python manage.py runserver
```

Після цього повторити OpenAI-аналіз справи.
