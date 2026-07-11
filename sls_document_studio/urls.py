from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="sls_document_engine:documents_home", permanent=False), name="sls_document_studio_home"),
    path("legacy/", RedirectView.as_view(pattern_name="sls_document_engine:documents_home", permanent=False), name="sls_document_studio_legacy_home"),
    path("start/<str:scenario_code>/", RedirectView.as_view(pattern_name="sls_document_engine:workspace", permanent=False), name="sls_document_studio_start"),
    path("viewer/", views.viewer, name="sls_document_studio_viewer"),
    path("pdf/", views.pdf_preview, name="sls_document_studio_pdf"),
    path("print/", views.print_document, name="sls_document_studio_print"),
    path("download/", views.download_generated, name="sls_document_studio_download"),
]
