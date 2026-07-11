SLS Sprint 5.3 — Universal File Platform

1. Stop the Django server.
2. Copy all folders/files from this package into the root of `06_Код CRM`, allowing replacement.
3. Do NOT replace or delete db.sqlite3.
4. Run:

   python manage.py migrate
   python manage.py sync_sls_files
   python manage.py runserver

`sync_sls_files` may take time because it calculates SHA-256 and creates an immutable v1 snapshot for every existing court-case and client-dossier file.

New files are versioned automatically when saved. Existing public viewer URLs remain compatible.
