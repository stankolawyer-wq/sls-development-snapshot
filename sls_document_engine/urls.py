from django.urls import path
from django.views.generic import RedirectView

from . import documents_views, views, wizard_api, workspace_views

app_name = "sls_document_engine"

urlpatterns = [
    # Final public product.
    path("documents/", documents_views.documents_home, name="documents_home"),
    path("documents/create/", documents_views.documents_create, name="documents_create"),
    path("documents/library/", documents_views.documents_library, name="documents_library"),
    path("documents/library/<str:scenario_code>/edit/", documents_views.documents_scenario_editor, name="documents_scenario_editor"),
    path("documents/library/<str:scenario_code>/fields/", documents_views.documents_fields_editor, name="documents_fields_editor"),
    path("documents/library/<str:scenario_code>/template/", documents_views.documents_replace_template, name="documents_replace_template"),
    path("documents/library/<str:scenario_code>/mapping/", documents_views.documents_mapping_inspector, name="documents_mapping_inspector"),
    path("documents/library/<str:scenario_code>/context/", documents_views.documents_context_inspector, name="documents_context_inspector"),
    path("documents/library/<str:scenario_code>/explain/", documents_views.documents_explain_field, name="documents_explain_field"),
    path("documents/library/<str:scenario_code>/archive/", documents_views.documents_archive_scenario, name="documents_archive_scenario"),
    path("documents/library/<str:scenario_code>/duplicate/", documents_views.documents_duplicate_scenario, name="documents_duplicate_scenario"),
    path("documents/builder/", documents_views.documents_builder, name="documents_builder"),
    path("documents/builder/analyze/", documents_views.builder_analyze, name="builder_analyze"),
    path("documents/builder/save/", documents_views.builder_save, name="builder_save"),
    path("documents/generated/", documents_views.documents_generated, name="documents_generated"),
    path("documents/settings/", documents_views.documents_settings, name="documents_settings"),

    # Daily generation workspace.
    path("workspace/", workspace_views.document_workspace, name="workspace"),
    path("workspace/api/scenarios/<str:scenario_code>/", workspace_views.workspace_scenario, name="workspace_scenario"),
    path("workspace/api/source-search/", workspace_views.workspace_source_search, name="workspace_source_search"),
    path("workspace/api/autofill/", workspace_views.workspace_autofill, name="workspace_autofill"),
    path("workspace/api/preview/", workspace_views.workspace_preview, name="workspace_preview"),
    path("workspace/api/generate/", workspace_views.workspace_generate, name="workspace_generate"),

    # Compatibility: former Scenario Designer URLs now open the integrated UI.
    path("scenario-designer/", RedirectView.as_view(pattern_name="sls_document_engine:documents_library", permanent=False), name="designer_home"),
    path("scenario-designer/new/", RedirectView.as_view(pattern_name="sls_document_engine:documents_builder", permanent=False), name="designer_create"),
    path("scenario-designer/<str:scenario_code>/", documents_views.documents_scenario_editor, name="designer_edit"),

    # Existing machine APIs retained for compatibility/diagnostics.
    path("scenario-wizard-prototype/", RedirectView.as_view(pattern_name="sls_document_engine:documents_settings", permanent=False), name="scenario_wizard_prototype"),
    path("scenario-wizard/api/bootstrap/", wizard_api.wizard_bootstrap, name="wizard_bootstrap"),
    path("scenario-wizard/api/validate/", wizard_api.wizard_validate, name="wizard_validate"),
    path("scenario-wizard/api/validation-report/", wizard_api.wizard_validation_report, name="wizard_validation_report"),
    path("scenario-wizard/api/preview-context/", wizard_api.wizard_preview_context, name="wizard_preview_context"),
    path("scenario-wizard/api/preview-docx/", wizard_api.wizard_preview_docx, name="wizard_preview_docx"),
    path("scenario-wizard/api/readiness-report/", wizard_api.wizard_readiness_report, name="wizard_readiness_report"),
    path("scenario-wizard/api/platform-diagnostics/", wizard_api.wizard_platform_diagnostics, name="wizard_platform_diagnostics"),
    path("scenario-wizard/api/source-search/", wizard_api.wizard_source_search, name="wizard_source_search"),
    path("scenario-wizard/api/save-draft/", wizard_api.wizard_save_draft, name="wizard_save_draft"),
    path("scenario-wizard/api/save/", wizard_api.wizard_save, name="wizard_save"),
    path("scenario-wizard/api/upload-template/", wizard_api.wizard_upload_template, name="wizard_upload_template"),

    # Viewer/download contracts.
    path("definitions/", views.definitions_manifest, name="definitions"),
    path("definitions/<str:scenario_code>/", views.definition_detail, name="definition_detail"),
    path("", views.view_document, name="view"),
    path("raw/", views.raw_document, name="raw"),
    path("pdf/", views.pdf_document, name="pdf"),
    path("print/", views.print_document, name="print"),
    path("download/", views.download_document, name="download"),
]
