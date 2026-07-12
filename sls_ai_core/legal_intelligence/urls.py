from django.urls import path

from . import views

app_name = "sls_ai_legal"

urlpatterns = [
    path("", views.legal_workspace, name="workspace"),
    path("api/cases/", views.api_case_search, name="case_search"),
    path("api/analyze-case/", views.api_analyze_case, name="analyze_case"),
    path("api/analyze-evidence/", views.api_analyze_evidence, name="analyze_evidence"),
    path("analyses/<uuid:analysis_id>/", views.legal_analysis_detail, name="analysis_detail"),
    path("proposals/<uuid:proposal_id>/approve/", views.legal_proposal_approve, name="proposal_approve"),
    path("proposals/<uuid:proposal_id>/reject/", views.legal_proposal_reject, name="proposal_reject"),
    path("proposals/<uuid:proposal_id>/execute/", views.legal_proposal_execute, name="proposal_execute"),
]
