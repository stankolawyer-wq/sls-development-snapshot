from django.apps import apps
from django.db.models.signals import post_save
from django.dispatch import receiver

from .services import ensure_asset_for_instance, ensure_asset_for_path


@receiver(post_save, sender="documents.Document")
def register_case_document(sender, instance, **kwargs):
    ensure_asset_for_instance(instance)


@receiver(post_save, sender="client_documents.ClientDocument")
def register_client_document(sender, instance, **kwargs):
    ensure_asset_for_instance(instance)


def _register_output(instance):
    path = getattr(instance, "output_path", "")
    if path:
        try:
            ensure_asset_for_path(path, title=getattr(instance, "title", "") or "Згенерований документ", source_label=str(instance))
        except (FileNotFoundError, OSError):
            pass


# Historical generator models are optional but, when installed, their outputs
# are versioned through the same platform.
try:
    GeneratedDocument = apps.get_model("document_generation", "GeneratedDocument")
    DocumentBuild = apps.get_model("document_generation", "DocumentBuild")
    post_save.connect(lambda sender, instance, **kwargs: _register_output(instance), sender=GeneratedDocument, weak=False)
    post_save.connect(lambda sender, instance, **kwargs: _register_output(instance), sender=DocumentBuild, weak=False)
except LookupError:
    pass
