from django.urls import path

from . import views

urlpatterns = [
    path("", views.scenario_home, name="sls_db_home"),
    path("start/", views.scenario_start, name="sls_db_start"),
    path("start/<int:scenario_id>/", views.scenario_start, name="sls_db_start_scenario"),
    path("build/<int:build_id>/", views.build_detail, name="sls_db_build_detail"),
    path("build/<int:build_id>/print/", views.build_print, name="sls_db_build_print"),
]
