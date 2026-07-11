# Sprint 5.5D — Final Audit and Architecture

## Final product surface

`Documents`
- Overview
- Create Document
- Library
- AI-assisted Builder
- Integrated Scenario Editor
- Smart Form Designer
- Mapping / Render Inspector
- Context Inspector
- Generated Documents
- Settings / Diagnostics

## Scenario Designer

The separate Scenario Designer UI is no longer part of the product.
Its public URLs redirect into the integrated Documents module.

No scenario data, templates, snapshots or machine APIs are deleted.

## AI

The release contains an honest AI-assisted workflow:
- marker scanning;
- smart field inference;
- automatic draft scenario;
- automatic mapping and Smart Form;
- deterministic field explanation;
- context/render diagnostics.

A real LLM provider is deliberately not simulated. Plain DOCX semantic
rewriting and legal text generation require a separately configured provider
and will be connected to the future cross-SLS AI core.

## Cleanup

After full acceptance testing:

```powershell
python manage.py finalize_sls_document_platform_ui
python manage.py finalize_sls_document_platform_ui --apply
```

The command archives obsolete Designer/Wizard HTML/JS/CSS assets instead of
destroying them.
