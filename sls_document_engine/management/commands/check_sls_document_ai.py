from django.core.management.base import BaseCommand, CommandError

from sls_document_engine.ai_provider import provider_status
from sls_document_engine.ai_scenario_builder import ANALYSIS_SCHEMA


class Command(BaseCommand):
    help = "Check SLS Enterprise AI Document Builder configuration."

    def add_arguments(self, parser):
        parser.add_argument("--strict", action="store_true")

    def handle(self, *args, **options):
        status = provider_status()
        self.stdout.write("SLS Document Platform — Enterprise AI 1.0")
        self.stdout.write(f"Provider: {status.provider}")
        self.stdout.write(f"Model: {status.model}")
        self.stdout.write(f"Enabled: {status.enabled}")
        self.stdout.write(f"API key configured: {status.key_configured}")
        self.stdout.write(f"Structured schema properties: {len(ANALYSIS_SCHEMA.get('properties', {}))}")
        ready = status.enabled and status.key_configured
        if ready:
            self.stdout.write(self.style.SUCCESS("AI provider is configured."))
        else:
            self.stdout.write(self.style.WARNING("AI provider is not fully configured."))
            if options["strict"]:
                raise CommandError("SLS Enterprise AI acceptance failed.")
