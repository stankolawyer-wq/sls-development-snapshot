from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


admin.site.site_header = "SLS – Stanko Legal System"
admin.site.site_title = "SLS Admin"
admin.site.index_title = "Панель керування SLS"

urlpatterns = [
    path("", include("dashboard.urls")),
    path("admin/", admin.site.urls),
    # Old Document Builder route intentionally removed.
    # All document generation goes through SLS Document Platform / Enterprise Template Engine.
    path("document-platform/", include("sls_document_studio.urls")),
    # Backward-compatible public route. Do not remove until all internal links are migrated.
    path("document-studio/", include("sls_document_studio.urls")),
    path("sls-viewer/", include("sls_document_viewer.urls")),
    # Canonical internal route for the new SLS Document Engine.
    # Existing public routes remain unchanged through compatibility wrappers.
    path("document-engine/", include("sls_document_engine.urls")),
    path("file-platform/", include("sls_file_platform.urls")),
    path("ai/", include("sls_ai_core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static("/sls-files/", document_root=settings.SLS_ROOT)
    urlpatterns += static("/client-files/", document_root=settings.SLS_CLIENTS_ROOT)
    urlpatterns += static("/document-templates/", document_root=settings.DOCUMENT_TEMPLATES_ROOT)
    urlpatterns += static("/case-files/", document_root=settings.CRM_CASES_ROOT)

