from collections import OrderedDict

from django import forms

from .models import DocumentScenario
from .scenario_engine import get_source_choices


class ScenarioSourceForm(forms.Form):
    scenario = forms.ModelChoiceField(
        queryset=DocumentScenario.objects.filter(is_active=True),
        label="Сценарій документа",
        required=False,
    )
    object_type = forms.ChoiceField(
        choices=get_source_choices(),
        label="Що шукати в SLS",
        required=False,
    )
    q = forms.CharField(
        label="Пошук договору / досьє / послуги / судової справи",
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "ПІБ, № договору, № досьє, № справи, предмет, телефон...",
            "class": "slsdb-input",
        }),
    )
    object_id = forms.IntegerField(label="ID джерела", required=False, widget=forms.HiddenInput())


class DynamicScenarioForm(forms.Form):
    """Динамічна анкета сценарію.

    Сценарій описує, які дані питати. Форма лише відображає поля у групах і
    підставляє початкові значення з SLS. Тому нові документи додаються через
    новий сценарій, а не через переробку архітектури.
    """

    def __init__(self, *args, scenario=None, initial_data=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.scenario = scenario
        self.field_meta = {}
        self.group_labels = OrderedDict()
        initial_data = initial_data or {}
        for field in scenario.field_schema or []:
            key = field.get("key")
            if not key:
                continue
            label = field.get("label") or key
            required = bool(field.get("required", False))
            help_text = field.get("help", "")
            field_type = field.get("type", "text")
            initial = initial_data.get(key, field.get("default", ""))
            css_class = "slsdb-input"
            group = field.get("group") or "main"
            group_label = field.get("group_label") or "Основні дані"
            self.group_labels.setdefault(group, group_label)
            self.field_meta[key] = {
                "group": group,
                "group_label": group_label,
                "width": field.get("width") or ("full" if field_type == "textarea" else "half"),
                "source": field.get("default_from") or "",
            }
            if field_type == "textarea":
                self.fields[key] = forms.CharField(
                    label=label,
                    required=required,
                    help_text=help_text,
                    initial=initial,
                    widget=forms.Textarea(attrs={"rows": field.get("rows", 4), "class": css_class}),
                )
            elif field_type == "date":
                self.fields[key] = forms.CharField(
                    label=label,
                    required=required,
                    help_text=help_text,
                    initial=initial,
                    widget=forms.TextInput(attrs={"placeholder": "наприклад: 08 липня 2026 року", "class": css_class}),
                )
            elif field_type == "checkbox":
                self.fields[key] = forms.BooleanField(label=label, required=False, help_text=help_text, initial=bool(initial))
            else:
                self.fields[key] = forms.CharField(
                    label=label,
                    required=required,
                    help_text=help_text,
                    initial=initial,
                    widget=forms.TextInput(attrs={"class": css_class}),
                )

    def grouped_fields(self):
        groups = OrderedDict()
        for bf in self:
            meta = self.field_meta.get(bf.name, {})
            group = meta.get("group", "main")
            group_label = meta.get("group_label") or self.group_labels.get(group, "Основні дані")
            groups.setdefault(group, {"label": group_label, "fields": []})
            groups[group]["fields"].append({"field": bf, "meta": meta})
        return groups.values()
