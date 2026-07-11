from django.urls import path
from . import views
from . import designer_views
from . import wizard_api
from . import workspace_views

app_name = "sls_document_engine"

urlpatterns = [
    path("workspace/", workspace_views.document_workspace, name="workspace"),
    path("workspace/api/scenarios/<str:scenario_code>/", workspace_views.workspace_scenario, name="workspace_scenario"),
    path("workspace/api/source-search/", workspace_views.workspace_source_search, name="workspace_source_search"),
    path("workspace/api/autofill/", workspace_views.workspace_autofill, name="workspace_autofill"),
    path("workspace/api/preview/", workspace_views.workspace_preview, name="workspace_preview"),
    path("workspace/api/generate/", workspace_views.workspace_generate, name="workspace_generate"),

    path("definitions/", views.definitions_manifest, name="definitions"),
    path("definitions/<str:scenario_code>/", views.definition_detail, name="definition_detail"),

    path("scenario-wizard-prototype/", designer_views.scenario_wizard_prototype, name="scenario_wizard_prototype"),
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
    path("scenario-designer/", designer_views.designer_home, name="designer_home"),
    path("scenario-designer/new/", designer_views.designer_create, name="designer_create"),
    path("scenario-designer/<str:scenario_code>/", designer_views.designer_edit, name="designer_edit"),
    path("scenario-designer/<str:scenario_code>/duplicate/", designer_views.designer_duplicate, name="designer_duplicate"),
    path("scenario-designer/<str:scenario_code>/delete/", designer_views.designer_delete, name="designer_delete"),
    path("scenario-designer/<str:scenario_code>/restore/<str:version_id>/", designer_views.designer_restore, name="designer_restore"),
    path("scenario-designer/<str:scenario_code>/export/", designer_views.designer_export, name="designer_export"),
    path("scenario-designer/<str:scenario_code>/markers/", designer_views.designer_scan_template, name="designer_markers"),
    path("scenario-designer/<str:scenario_code>/mapping-plan/", designer_views.designer_mapping_plan, name="designer_mapping_plan"),

    path("", views.view_document, name="view"),
    path("raw/", views.raw_document, name="raw"),
    path("pdf/", views.pdf_document, name="pdf"),
    path("print/", views.print_document, name="print"),
    path("download/", views.download_document, name="download"),
]
