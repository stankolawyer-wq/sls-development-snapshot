"""Finalize SLS Document Platform UI and archive obsolete public UI assets."""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Archive obsolete Scenario Designer/Wizard UI assets after Sprint 5.5D verification."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        candidates = [
            root / "sls_document_engine" / "templates" / "sls_document_engine" / "scenario_designer.html",
            root / "sls_document_engine" / "templates" / "sls_document_engine" / "scenario_wizard_prototype.html",
            root / "sls_document_engine" / "static" / "sls_document_engine" / "scenario_wizard_prototype.js",
            root / "sls_document_engine" / "static" / "sls_document_engine" / "scenario_wizard_prototype.css",
        ]
        existing = [path for path in candidates if path.exists()]
        self.stdout.write("Legacy UI assets:")
        for path in existing:
            self.stdout.write(f"- {path.relative_to(root)}")
        if not options["apply"]:
            self.stdout.write("Dry run only. Re-run with --apply after full acceptance testing.")
            return
        if not existing:
            self.stdout.write(self.style.SUCCESS("Nothing to archive."))
            return
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_root = root / "sls_document_engine" / "_legacy_ui_archive" / stamp
        for path in existing:
            relative = path.relative_to(root / "sls_document_engine")
            target = archive_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(target))
        self.stdout.write(self.style.SUCCESS(f"Legacy UI archived: {archive_root}"))
