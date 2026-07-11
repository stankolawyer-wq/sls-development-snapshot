"""Run SLS Document Platform acceptance diagnostics."""
from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from sls_document_engine.platform_diagnostics import build_platform_diagnostics


class Command(BaseCommand):
    help = "Run Sprint 5.5B platform diagnostics and readiness acceptance checks."

    def add_arguments(self, parser):
        parser.add_argument(
            "--json",
            action="store_true",
            dest="as_json",
            help="Print the full report as JSON.",
        )
        parser.add_argument(
            "--strict",
            action="store_true",
            help="Return a non-zero exit code when the platform is not ready for 5.5C.",
        )

    def handle(self, *args, **options):
        report = build_platform_diagnostics()

        if options["as_json"]:
            self.stdout.write(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            summary = report["summary"]
            self.stdout.write(self.style.MIGRATE_HEADING("SLS Document Platform — Sprint 5.5B Acceptance"))
            self.stdout.write(f"Scenarios: {summary['total_scenarios']}")
            self.stdout.write(f"Ready for 5.5C: {summary['ready_for_5_5c']}")
            self.stdout.write(f"Ready for generation: {summary['ready_for_generation']}")
            self.stdout.write(f"Ready for preview: {summary['ready_for_preview']}")
            self.stdout.write(f"Missing templates: {summary['missing_templates']}")
            self.stdout.write(f"Invalid DOCX: {summary['invalid_docx']}")
            self.stdout.write(f"Scenarios with errors: {summary['scenarios_with_errors']}")
            self.stdout.write(f"Scenarios with unmapped markers: {summary['scenarios_with_unmapped']}")
            self.stdout.write(f"Diagnostic failures: {summary['diagnostic_failures']}")

            for item in report["scenarios"]:
                marker = "OK" if item["ready_for_5_5c"] else "FAIL"
                self.stdout.write(
                    f"[{marker}] {item['code']} — "
                    f"errors={item['errors']}, warnings={item['warnings']}, "
                    f"unmapped={item['unmapped']}, invalid={item['invalid']}"
                )

            if report["failures"]:
                self.stdout.write(self.style.ERROR("Diagnostic exceptions:"))
                for failure in report["failures"]:
                    self.stdout.write(
                        self.style.ERROR(
                            f"- {failure['code']}: {failure['message']}"
                        )
                    )

            if report["platform_ready_for_5_5c"]:
                self.stdout.write(self.style.SUCCESS("Platform ready for Sprint 5.5C."))
            else:
                self.stdout.write(self.style.WARNING("Platform is not fully ready for Sprint 5.5C."))

        if options["strict"] and not report["platform_ready_for_5_5c"]:
            raise CommandError("SLS Document Platform acceptance gate failed.")
