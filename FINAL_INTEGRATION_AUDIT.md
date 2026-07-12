# Final integration decisions

- Frozen Document Platform code is not modified.
- AI-generated field keys preserve dotted canonical paths.
- Scenario and template are committed as one filesystem transaction.
- Runtime registration is part of acceptance.
- Existing target folders are backed up and restored on failure.
- Orphan scenario folders are detectable by management command.
- Existing AI drafts can repair previously created orphan folders.
