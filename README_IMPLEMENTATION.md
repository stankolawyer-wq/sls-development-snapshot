# SLS Document Platform — Canonical Repository Fix

## Exact cause

The repository root was correct:

```text
document_scenarios/
```

The scenarios were correct:

```text
advocate_request/template.docx
civil.statement_absence_hearing/template.docx
```

The DOCX files were physically present in:

```text
document_scenarios/<scenario_code>/template.docx
```

But `ScenarioRepository.locate_template()` searched first in:

```text
document_scenarios/templates/<scenario_code>/template.docx
```

Therefore Platform Diagnostics reported both templates as missing.

## Fixed

- added `canonical_template(code)`;
- canonical read path is now `document_scenarios/<code>/template.docx`;
- uploaded DOCX files are now written to canonical storage;
- locally generated DOCX templates are copied to canonical storage;
- old `document_scenarios/templates/` and Studio locations remain read-only fallbacks;
- no scenario JSON or DOCX needs to be moved again.

## Replace

```text
sls_document_engine/scenario_repository.py
```

## Verify

```powershell
python manage.py check

python manage.py shell -c "from sls_document_engine.scenario_repository import scenario_repository; print('ADV =', scenario_repository.canonical_template('advocate_request'), scenario_repository.canonical_template('advocate_request').exists()); print('CIVIL =', scenario_repository.canonical_template('civil.statement_absence_hearing'), scenario_repository.canonical_template('civil.statement_absence_hearing').exists())"

python manage.py check_sls_document_platform --strict
python manage.py check_sls_document_engine --strict
```

Expected:

```text
ADV = ...\document_scenarios\advocate_request\template.docx True
CIVIL = ...\document_scenarios\civil.statement_absence_hearing\template.docx True
Missing templates: 0
Ready for generation: 2
Ready for preview: 2
Platform ready for Sprint 5.5C.
```
