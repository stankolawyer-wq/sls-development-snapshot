# Sprint 5.5E — SLS Enterprise Formatting

## Standard

```text
4632.4800000000 -> 4 632,48 грн
12000.00        -> 12 000 грн
0.00            -> 0 грн
89.0000         -> 89 %
10.5000         -> 10,5 %
11:30:47        -> 11:30
2026-07-12      -> 12.07.2026
```

Formatting changes presentation only. Database values are not modified.

## Install

Copy into the CRM root:

```text
dashboard/templatetags/__init__.py
dashboard/templatetags/sls_format.py
dashboard/tests_formatting.py
tools/apply_sls_enterprise_formatting.ps1
```

Run:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\apply_sls_enterprise_formatting.ps1
```

## Verify

```powershell
python manage.py check
python manage.py test dashboard.tests_formatting
python manage.py runserver
```

Check Dashboard:

- court costs have no long decimal tail;
- money has at most two kopeck digits;
- whole hryvnias do not show `,00`;
- percentages have no insignificant zeroes;
- all times are `HH:MM`, e.g. `11:30`;
- the browser clock has no seconds.

## Git

```bash
git add .
git commit -m "Sprint 5.5E Enterprise formatting"
git push origin main
```
