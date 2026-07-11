from django.urls import path
from . import views

app_name = "sls_document_viewer"

urlpatterns = [
    path("", views.view_document, name="view"),
    path("pdf/", views.pdf_document, name="pdf"),
    path("print/", views.print_document, name="print"),
    path("download/", views.download_document, name="download"),
]
