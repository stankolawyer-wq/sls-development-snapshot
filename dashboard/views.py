from django.http import JsonResponse
from django.shortcuts import render

from services.dashboard_service import DashboardService
from services.global_search_service import GlobalSearchService


def dashboard_home(request):
    return render(request, "dashboard/home.html", DashboardService.build_context())


def dashboard_stats_api(request):
    """Легкий JSON endpoint для майбутнього автооновлення Dashboard."""
    context = DashboardService.build_context()
    return JsonResponse({
        "new_intakes_count": context["new_intakes_count"],
        "active_cases_count": context["active_cases_count"],
        "today_hearings_count": context["today_hearings_count"],
        "today_tasks_count": context["today_tasks_count"],
        "overdue_tasks_count": context["overdue_tasks_count"],
        "total_paid": str(context["total_paid"]),
        "total_debt": str(context["total_debt"]),
        "paid_today": str(context["paid_today"]),
        "paid_month": str(context["paid_month"]),
    })


def global_search(request):
    query = request.GET.get("q", "").strip()
    context = {
        "system_name": "SLS – Stanko Legal System",
        "system_version": "Enterprise Sprint 5.3 · Global Search",
        "query": query,
        "search": GlobalSearchService.search(query),
    }
    return render(request, "dashboard/global_search.html", context)


def global_search_api(request):
    query = request.GET.get("q", "").strip()
    data = GlobalSearchService.search(query, limit_per_group=5)
    return JsonResponse(data)
