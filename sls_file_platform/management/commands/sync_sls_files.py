from pathlib import Path

from django.core.management.base import BaseCommand

from client_documents.models import ClientDocument
from documents.models import Document
from sls_file_platform.services import ensure_asset_for_instance, ensure_asset_for_path


class Command(BaseCommand):
    help = "Register existing SLS case/client/generated files and create initial immutable versions."

    def handle(self, *args, **options):
        created = skipped = errors = 0
        for queryset, label in ((Document.objects.all(), "case"), (ClientDocument.objects.all(), "client")):
            for obj in queryset.iterator():
                try:
                    asset = ensure_asset_for_instance(obj, reason="Початкова міграція Sprint 5.3")
                    if asset:
                        created += 1
                    else:
                        skipped += 1
                except Exception as exc:
                    errors += 1
                    self.stderr.write(f"{label} #{obj.pk}: {exc}")

        try:
            from document_generation.models import GeneratedDocument, DocumentBuild
            for obj in GeneratedDocument.objects.exclude(output_path="").iterator():
                try:
                    ensure_asset_for_path(obj.output_path, title=obj.title, source_label=str(obj))
                    created += 1
                except Exception:
                    skipped += 1
            for obj in DocumentBuild.objects.exclude(output_path="").iterator():
                try:
                    ensure_asset_for_path(obj.output_path, title=obj.title, source_label=str(obj))
                    created += 1
                except Exception:
                    skipped += 1
        except Exception as exc:
            self.stderr.write(f"Generated documents: {exc}")

        self.stdout.write(self.style.SUCCESS(f"SLS File Platform sync complete: registered={created}, skipped={skipped}, errors={errors}"))
