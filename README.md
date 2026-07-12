# SLS Document Platform — Canonical Template Recovery

Причина помилки:

- `scenario.json` залишилися у канонічному сховищі;
- `template.docx` для двох сценаріїв відсутні;
- Render Engine знаходить legacy fallback, тому його strict check проходить;
- Platform acceptance перевіряє саме canonical storage і правильно падає.

## Запуск

1. Зупинити Django.
2. Розпакувати цей пакет у будь-яку тимчасову папку.
3. У PowerShell перейти в корінь CRM:

```powershell
cd "D:\DCRM Law firm of Yuriy Stanko\06_Код CRM"
```

4. Запустити:

```powershell
powershell -ExecutionPolicy Bypass -File "ШЛЯХ_ДО_СКРИПТА\restore_canonical_templates.ps1" -ProjectRoot (Get-Location).Path
```

Якщо скрипт лежить у корені CRM:

```powershell
powershell -ExecutionPolicy Bypass -File .\restore_canonical_templates.ps1
```

Скрипт шукає у такому порядку:

1. `document_scenarios_backup_*\<scenario_code>\template.docx`;
2. інші канонічні backup-копії;
3. `sls_legacy_scenario_files_*`;
4. старі відомі назви DOCX.

Він не видаляє backup і перед заміною чинного target робить додаткову safety-копію.

## Після відновлення

```powershell
python manage.py check
python manage.py check_sls_document_platform --strict
python manage.py check_sls_document_engine --strict
```

Очікувано:

```text
Missing templates: 0
Ready for generation: 2
Platform ready for Sprint 5.5C.
```
