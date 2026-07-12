from django.urls import include, path

from . import views
from .workspace_final import views as final_workspace_views

app_name = "sls_ai_core"

urlpatterns = [
    path("api/context-search/", final_workspace_views.api_context_search, name="api_context_search"),
    path("api/sessions/<uuid:session_id>/", final_workspace_views.api_session, name="api_session"),
    path("api/provider-health/", final_workspace_views.api_provider_health, name="api_provider_health"),
    path("legal/", include("sls_ai_core.legal_intelligence.urls")),
    path("documents/", views.document_intelligence_home, name="document_intelligence_home"),
    path("documents/upload/", views.document_intelligence_upload, name="document_intelligence_upload"),
    path("documents/<uuid:analysis_id>/review/", views.document_intelligence_review, name="document_intelligence_review"),
    path("documents/<uuid:analysis_id>/build/", views.document_intelligence_build, name="document_intelligence_build"),
    path("documents/drafts/<uuid:draft_id>/save/", views.document_intelligence_save, name="document_intelligence_save"),
    path("", final_workspace_views.workspace, name="workspace"),
    path("api/run/", final_workspace_views.api_run, name="api_run"),
    path("api/health/", views.api_health, name="api_health"),
    path("api/requests/<uuid:request_id>/", views.api_request_detail, name="api_request_detail"),
    path("api/proposals/<uuid:proposal_id>/approve/", views.proposal_approve, name="proposal_approve"),
    path("api/proposals/<uuid:proposal_id>/reject/", views.proposal_reject, name="proposal_reject"),
    path("api/proposals/<uuid:proposal_id>/execute/", views.proposal_execute, name="proposal_execute"),
]
