from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import QueryDict
from django.shortcuts import get_object_or_404, redirect, render

from .forms import DynamicScenarioForm, ScenarioSourceForm
from .models import DocumentBuild, DocumentScenario
from .scenario_engine import (
    build_initial_data,
    collect_post_data,
    create_build,
    get_source_object,
    render_preview_html,
    search_source_objects,
    source_object_label,
    source_type_label,
)


def _source_query(object_type=None, object_id=None, q_text=""):
    q = QueryDict(mutable=True)
    if object_type:
        q["object_type"] = object_type
    if object_id:
        q["object_id"] = object_id
    if q_text:
        q["q"] = q_text
    return q.urlencode()


@login_required
def scenario_home(request):
    scenarios = DocumentScenario.objects.filter(is_active=True)
    source_form = ScenarioSourceForm(request.GET or None)

    object_type = request.GET.get("object_type") or "case"
    q = request.GET.get("q", "")
    object_id = request.GET.get("object_id")
    selected_source = get_source_object(object_type, object_id)
    search_results = search_source_objects(object_type, q) if (request.GET or q) else search_source_objects(object_type, "", limit=10)

    source_query = _source_query(object_type, object_id, q) if selected_source else ""

    return render(
        request,
        "document_generation/scenario_home.html",
        {
            "scenarios": scenarios,
            "source_form": source_form,
            "search_results": search_results,
            "selected_source": selected_source,
            "selected_source_label": source_object_label(object_type, selected_source) if selected_source else "",
            "selected_source_type": object_type,
            "selected_source_type_label": source_type_label(object_type),
            "source_query": source_query,
            "current_q": q,
        },
    )


@login_required
def scenario_start(request, scenario_id=None):
    if scenario_id:
        scenario = get_object_or_404(DocumentScenario, pk=scenario_id, is_active=True)
    else:
        selected_id = request.GET.get("scenario") or request.POST.get("scenario")
        scenario = get_object_or_404(DocumentScenario, pk=selected_id, is_active=True) if selected_id else None
        if not scenario:
            return redirect("sls_db_home")

    object_type = request.GET.get("object_type") or request.POST.get("object_type") or scenario.source_type
    object_id = request.GET.get("object_id") or request.POST.get("object_id")
    q = request.GET.get("q", "")
    source_obj = get_source_object(object_type, object_id)
    source_form = ScenarioSourceForm(initial={"object_type": object_type, "q": q, "object_id": object_id})
    search_results = search_source_objects(object_type, q, limit=12) if q else []

    initial_data = build_initial_data(scenario, source_obj)

    if request.method == "POST":
        form = DynamicScenarioForm(request.POST, scenario=scenario, initial_data=initial_data)
        if form.is_valid():
            data = collect_post_data(scenario, request.POST)
            action = request.POST.get("action") or "preview"
            if action == "save_docx":
                build = create_build(scenario, data, source_obj, user=request.user, save_docx=True)
                messages.success(request, f"Документ збережено: {build.output_path}")
                return redirect("sls_db_build_detail", build_id=build.pk)
            preview_html = render_preview_html(scenario, data, source_obj)
            build = create_build(scenario, data, source_obj, user=request.user, save_docx=False)
            return render(
                request,
                "document_generation/scenario_preview.html",
                {
                    "scenario": scenario,
                    "form": form,
                    "data": data,
                    "preview_html": preview_html,
                    "build": build,
                    "object_type": object_type,
                    "object_id": object_id,
                    "source_obj": source_obj,
                    "source_obj_label": source_object_label(object_type, source_obj) if source_obj else "",
                    "source_type_label": source_type_label(object_type),
                },
            )
    else:
        form = DynamicScenarioForm(scenario=scenario, initial_data=initial_data)

    return render(
        request,
        "document_generation/scenario_form.html",
        {
            "scenario": scenario,
            "form": form,
            "source_form": source_form,
            "search_results": search_results,
            "current_q": q,
            "object_type": object_type,
            "object_id": object_id,
            "source_obj": source_obj,
            "source_obj_label": source_object_label(object_type, source_obj) if source_obj else "",
            "source_type_label": source_type_label(object_type),
        },
    )


@login_required
def build_detail(request, build_id):
    build = get_object_or_404(DocumentBuild, pk=build_id)
    return render(request, "document_generation/scenario_preview.html", {"scenario": build.scenario, "preview_html": build.preview_html, "build": build, "readonly": True})


@login_required
def build_print(request, build_id):
    build = get_object_or_404(DocumentBuild, pk=build_id)
    return render(request, "document_generation/scenario_print.html", {"build": build})
