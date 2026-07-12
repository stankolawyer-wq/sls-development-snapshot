from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from sls_document_engine.scenario_engine import (
    get_scenarios,
    validate_scenario,
)
from sls_document_engine.scenario_repository import scenario_repository


class Command(BaseCommand):
    help = "Validate canonical AI-generated document scenarios."

    def add_arguments(self, parser):
        parser.add_argument("--strict", action="store_true")

    def handle(self, *args, **options):
        root = Path(scenario_repository.scenario_root())
        runtime = get_scenarios()
        failures = []

        self.stdout.write("SLS AI canonical scenario audit")

        for folder in sorted(
            item for item in root.iterdir()
            if item.is_dir() and not item.name.startswith((".", "_"))
        ):
            scenario_path = folder / "scenario.json"
            template_path = folder / "template.docx"

            if not scenario_path.exists() and template_path.exists():
                failures.append(
                    f"{folder.name}: orphan template.docx"
                )
                self.stdout.write(
                    self.style.ERROR(
                        f"[FAIL] {folder.name}: scenario.json missing"
                    )
                )
                continue

            if not scenario_path.exists():
                continue

            try:
                payload = json.loads(
                    scenario_path.read_text(encoding="utf-8")
                )
                errors = [
                    issue for issue in validate_scenario(payload)
                    if issue.level == "error"
                ]
            except Exception as exc:
                failures.append(f"{folder.name}: {exc}")
                self.stdout.write(
                    self.style.ERROR(
                        f"[FAIL] {folder.name}: {exc}"
                    )
                )
                continue

            if errors:
                message = "; ".join(
                    f"{issue.path}: {issue.message}"
                    for issue in errors
                )
                failures.append(f"{folder.name}: {message}")
                self.stdout.write(
                    self.style.ERROR(
                        f"[FAIL] {folder.name}: {message}"
                    )
                )
                continue

            if not template_path.exists():
                failures.append(
                    f"{folder.name}: template.docx missing"
                )
                self.stdout.write(
                    self.style.ERROR(
                        f"[FAIL] {folder.name}: template.docx missing"
                    )
                )
                continue

            if folder.name not in runtime:
                failures.append(
                    f"{folder.name}: absent from runtime"
                )
                self.stdout.write(
                    self.style.ERROR(
                        f"[FAIL] {folder.name}: runtime registration failed"
                    )
                )
                continue

            self.stdout.write(
                self.style.SUCCESS(f"[OK] {folder.name}")
            )

        if failures and options["strict"]:
            raise CommandError("; ".join(failures))

        if failures:
            self.stdout.write(
                self.style.ERROR(
                    f"Failures: {len(failures)}"
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "All canonical scenarios are complete and registered."
                )
            )
