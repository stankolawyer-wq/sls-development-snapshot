from django.urls import path

from .views import dashboard_home, dashboard_stats_api, global_search, global_search_api

urlpatterns = [
    path("", dashboard_home, name="dashboard_home"),
    path("search/", global_search, name="global_search"),
    path("api/stats/", dashboard_stats_api, name="dashboard_stats_api"),
    path("api/search/", global_search_api, name="global_search_api"),
]
