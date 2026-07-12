from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from sls_ai_core.document_intelligence.canonical_save import (
    atomic_save_scenario,
)
from sls_ai_core.models import AIDocumentScenarioDraft
from sls_document_engine.scenario_repository import scenario_repository


class Command(BaseCommand):
    help = (
        "Repair an orphan AI scenario folder by atomically writing "
        "scenario.json and template.docx from the latest AI draft."
    )

    def add_arguments(self, parser):
        parser.add_argument("--code", required=True)

    def handle(self, *args, **options):
        code = scenario_repository.normalize_code(options["code"])
        draft = (
            AIDocumentScenarioDraft.objects
            .filter(scenario_code=code)
            .order_by("-updated_at")
            .first()
        )
        if draft is None:
            raise CommandError(
                f"AI draft for scenario «{code}» was not found."
            )
        if not draft.marked_template:
            raise CommandError(
                f"AI draft «{code}» has no marked template."
            )

        try:
            result = atomic_save_scenario(
                repository=scenario_repository,
                marked_template_path=draft.marked_template.path,
                scenario_definition=draft.scenario_json,
                scenario_code=code,
            )
        except Exception as exc:
            raise CommandError(str(exc)) from exc

        draft.status = "saved"
        draft.canonical_scenario_path = result["scenario_path"]
        draft.save(
            update_fields=(
                "status",
                "canonical_scenario_path",
                "updated_at",
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"[OK] {code}\n"
                f"scenario: {result['scenario_path']}\n"
                f"template: {result['template_path']}"
            )
        )
