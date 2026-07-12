from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.urls import NoReverseMatch, reverse

from sls_ai_core.legal_intelligence.pipeline import legal_intelligence_pipeline
from sls_ai_core.providers import provider_registry


class Command(BaseCommand):
    help = "Acceptance check for SLS AI Legal Intelligence Enterprise 1.0."

    def add_arguments(self, parser):
        parser.add_argument("--strict", action="store_true")

    def handle(self, *args, **options):
        tables = set(connection.introspection.table_names())

        try:
            workspace_url = reverse(
                "sls_ai_core:sls_ai_legal:workspace"
            )
            namespace_ok = workspace_url == "/ai/legal/"
        except NoReverseMatch:
            namespace_ok = False

        checks = {
            "app_loaded": apps.is_installed("sls_ai_core"),
            "pipeline": legal_intelligence_pipeline is not None,
            "mock_provider": "mock" in provider_registry.codes(),
            "knowledge_table": "sls_ai_core_aiknowledgechunk" in tables,
            "analysis_table": "sls_ai_core_ailegalanalysis" in tables,
            "nested_namespace": namespace_ok,
        }

        failures = []
        self.stdout.write("SLS AI Legal Intelligence — Enterprise 1.0")
        for name, passed in checks.items():
            marker = (
                self.style.SUCCESS("[OK]")
                if passed
                else self.style.ERROR("[FAIL]")
            )
            self.stdout.write(f"{marker} {name}")
            if not passed:
                failures.append(name)

        if failures and options["strict"]:
            raise CommandError("; ".join(failures))

        self.stdout.write(
            self.style.SUCCESS("Legal Intelligence is ready.")
            if not failures
            else self.style.ERROR("Legal Intelligence is not ready.")
        )
