from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="sls_document_studio_home"),
    path("start/<str:scenario_code>/", views.start, name="sls_document_studio_start"),
    path("viewer/", views.viewer, name="sls_document_studio_viewer"),
    path("pdf/", views.pdf_preview, name="sls_document_studio_pdf"),
    path("print/", views.print_document, name="sls_document_studio_print"),
    path("download/", views.download_generated, name="sls_document_studio_download"),
]
