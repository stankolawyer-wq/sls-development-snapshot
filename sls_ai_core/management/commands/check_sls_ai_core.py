from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from sls_ai_core.context.builder import context_builder
from sls_ai_core.instructions.registry import instruction_registry
from sls_ai_core.providers import provider_registry
from sls_ai_core.providers import mock_provider  # noqa: F401
from sls_ai_core.services.gateway import ai_gateway
from sls_ai_core.tools.registry import tool_registry


class Command(BaseCommand):
    help = "Acceptance check for SLS AI Core Enterprise Foundation."

    def add_arguments(self, parser):
        parser.add_argument("--strict", action="store_true")

    def handle(self, *args, **options):
        failures = []
        instruction_registry.autodiscover_defaults()
        tool_registry.autodiscover_defaults()

        checks = {
            "app_loaded": apps.is_installed("sls_ai_core"),
            "mock_provider_registered": "mock" in provider_registry.codes(),
            "instructions_registered": len(instruction_registry.all()) >= 2,
            "tools_registered": len(tool_registry.all()) >= 1,
            "context_scopes": all(
                scope in context_builder.scopes()
                for scope in ("none", "case", "client", "document")
            ),
        }

        table_names = set(connection.introspection.table_names())
        required_tables = {
            "sls_ai_core_aiproviderprofile",
            "sls_ai_core_airequest",
            "sls_ai_core_aiactionproposal",
            "sls_ai_core_aiworkspacesession",
            "sls_ai_core_aiworkspacemessage",
        }
        checks["database_tables"] = required_tables.issubset(table_names)

        try:
            health = ai_gateway.health("mock")
            checks["provider_health"] = bool(health.get("ok"))
        except Exception as exc:
            checks["provider_health"] = False
            failures.append(f"provider_health: {exc}")

        self.stdout.write("SLS AI Core — Enterprise Foundation 1.0")
        for name, passed in checks.items():
            marker = self.style.SUCCESS("[OK]") if passed else self.style.ERROR("[FAIL]")
            self.stdout.write(f"{marker} {name}")
            if not passed:
                failures.append(name)

        self.stdout.write(f"Providers: {', '.join(provider_registry.codes())}")
        self.stdout.write(f"Instructions: {len(instruction_registry.all())}")
        self.stdout.write(f"Tools: {len(tool_registry.all())}")
        self.stdout.write(f"Context scopes: {', '.join(context_builder.scopes())}")

        if failures:
            self.stdout.write(self.style.ERROR("AI Core Foundation is not ready."))
            if options["strict"]:
                raise CommandError("; ".join(failures))
        else:
            self.stdout.write(self.style.SUCCESS("AI Core Foundation is ready."))
