from django.urls import path

from . import views

app_name = "sls_file_platform"

urlpatterns = [
    path("<uuid:asset_id>/", views.view_file, name="view"),
    path("<uuid:asset_id>/raw/", views.raw_file, name="raw"),
    path("<uuid:asset_id>/pdf/", views.pdf_file, name="pdf"),
    path("<uuid:asset_id>/download/", views.download_file, name="download"),
    path("<uuid:asset_id>/print/", views.print_file, name="print"),
    path("<uuid:asset_id>/restore/<int:version_number>/", views.restore_file_version, name="restore"),
]
