"""Enterprise dynamic Smart Form built entirely from scenario metadata."""
from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from django import forms
from django.core.exceptions import ValidationError

from .scenario_engine import get_scenario, iter_fields
from .context_provider import SOURCE_TYPE_CHOICES


class RepeaterJSONField(forms.JSONField):
    default_error_messages = {"invalid": "Некоректні дані повторюваного блоку."}

    def __init__(self, *args, item_schema=None, **kwargs):
        self.item_schema = item_schema or []
        kwargs.setdefault("widget", forms.HiddenInput())
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)

    def clean(self, value):
        if value in (None, ""):
            return []
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except Exception as exc:
                raise ValidationError(self.error_messages["invalid"]) from exc
        if not isinstance(value, list):
            raise ValidationError(self.error_messages["invalid"])
        cleaned = []
        for index, item in enumerate(value, 1):
            if not isinstance(item, dict):
                raise ValidationError(f"Рядок {index}: очікувався об'єкт.")
            row = {}
            for meta in self.item_schema:
                key = meta.get("key") or meta.get("name")
                raw = item.get(key, "")
                if meta.get("required") and str(raw).strip() == "":
                    raise ValidationError(f"Рядок {index}: поле «{meta.get('label', key)}» обов'язкове.")
                row[key] = raw
            cleaned.append(row)
        return cleaned


class StudioSearchForm(forms.Form):
    object_type = forms.ChoiceField(
        choices=SOURCE_TYPE_CHOICES,
        label="Джерело даних SLS",
        required=False,
    )
    q = forms.CharField(
        label="Пошук у SLS",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "ПІБ, телефон, № договору, № досьє, № справи, предмет..."}),
    )


def _choices(meta: dict) -> list[tuple[str, str]]:
    result = []
    for item in meta.get("choices", []):
        if isinstance(item, dict):
            result.append((str(item.get("value", "")), str(item.get("label", item.get("value", "")))))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            result.append((str(item[0]), str(item[1])))
        else:
            result.append((str(item), str(item)))
    return result


def _attrs(meta: dict, css: str = "studio-input") -> dict:
    attrs = {
        "class": css,
        "data-field-key": meta.get("key", meta.get("name", "")),
        "data-source": ", ".join(meta.get("autofill", [])) or meta.get("source", "manual"),
        "data-visible-if": meta.get("visible_if", ""),
    }
    if meta.get("placeholder"):
        attrs["placeholder"] = meta["placeholder"]
    if meta.get("readonly"):
        attrs["readonly"] = "readonly"
    return attrs


def _build_field(meta: dict, initial: Any, was_autofilled: bool) -> forms.Field:
    field_type = meta.get("type", "text")
    required = bool(meta.get("required", False))
    label = meta.get("label", meta.get("key", ""))
    validation = meta.get("validation", {}) or {}
    attrs = _attrs(meta)
    if was_autofilled and meta.get("readonly_when_autofilled"):
        attrs["readonly"] = "readonly"

    common = {
        "label": label,
        "required": required,
        "help_text": meta.get("help_text", ""),
        "initial": initial,
    }
    if field_type in {"textarea", "richtext", "address", "attachments"}:
        attrs["rows"] = meta.get("rows", 5 if field_type != "richtext" else 8)
        if field_type == "richtext":
            attrs["class"] += " studio-richtext"
        return forms.CharField(widget=forms.Textarea(attrs=attrs), **common)
    if field_type == "date":
        attrs["type"] = "date"
        return forms.DateField(widget=forms.DateInput(attrs=attrs, format="%Y-%m-%d"), input_formats=["%Y-%m-%d"], **common)
    if field_type == "datetime":
        attrs["type"] = "datetime-local"
        return forms.DateTimeField(widget=forms.DateTimeInput(attrs=attrs, format="%Y-%m-%dT%H:%M"), input_formats=["%Y-%m-%dT%H:%M"], **common)
    if field_type in {"boolean", "checkbox"}:
        return forms.BooleanField(widget=forms.CheckboxInput(attrs=_attrs(meta, "studio-checkbox")), required=False, label=label, initial=bool(initial), help_text=common["help_text"])
    if field_type == "email":
        return forms.EmailField(widget=forms.EmailInput(attrs=attrs), **common)
    if field_type == "number":
        return forms.DecimalField(widget=forms.NumberInput(attrs=attrs), min_value=validation.get("min"), max_value=validation.get("max"), decimal_places=validation.get("decimal_places"), **common)
    if field_type == "money":
        attrs["step"] = validation.get("step", "0.01")
        return forms.DecimalField(widget=forms.NumberInput(attrs=attrs), min_value=validation.get("min", 0), decimal_places=2, max_digits=16, **common)
    if field_type == "select":
        return forms.ChoiceField(widget=forms.Select(attrs=attrs), choices=[("", "— Оберіть —"), *_choices(meta)], **common)
    if field_type == "multiselect":
        return forms.MultipleChoiceField(widget=forms.SelectMultiple(attrs=attrs), choices=_choices(meta), **common)
    if field_type == "file":
        return forms.FileField(widget=forms.ClearableFileInput(attrs=attrs), **common)
    if field_type == "repeater":
        return RepeaterJSONField(item_schema=meta.get("fields", []), label=label, required=required, initial=initial or [], help_text=common["help_text"])
    if field_type == "static_block":
        return forms.CharField(widget=forms.HiddenInput(), required=False, initial=initial or meta.get("value", ""), label=label)
    if field_type == "hidden":
        return forms.CharField(widget=forms.HiddenInput(), required=required, initial=initial, label=label)

    # Semantic types currently use a normal input, while their data source and
    # presentation are declared in metadata. They can later get autocomplete
    # widgets without changing scenario files.
    widget_cls = forms.TextInput
    if field_type == "phone":
        attrs["inputmode"] = "tel"
    return forms.CharField(widget=widget_cls(attrs=attrs), min_length=validation.get("min_length"), max_length=validation.get("max_length"), **common)


class DynamicStudioForm(forms.Form):
    def __init__(self, *args, scenario_code=None, initial_data=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.scenario_code = scenario_code
        self.scenario = get_scenario(scenario_code)
        initial_data = initial_data or {}
        self.field_meta: dict[str, dict] = {}

        for meta in iter_fields(self.scenario):
            name = meta["key"]
            declared_default = meta.get("default", meta.get("initial", ""))
            if declared_default == "today":
                from django.utils import timezone
                declared_default = timezone.localdate().strftime("%Y-%m-%d") if meta.get("type") == "date" else timezone.localdate().strftime("%d.%m.%Y")
            initial = initial_data.get(name, declared_default)
            was_autofilled = name in initial_data and initial_data.get(name) not in (None, "", [], {})
            form_field = _build_field(meta, initial, was_autofilled)
            form_field._sls_meta = meta  # template-only metadata
            self.fields[name] = form_field
            self.field_meta[name] = meta

    def clean(self):
        cleaned = super().clean()
        # Regex and cross-field rules are scenario data, not Python forms.
        for name, meta in self.field_meta.items():
            value = cleaned.get(name)
            validation = meta.get("validation", {}) or {}
            regex = validation.get("regex")
            if regex and value not in (None, "") and not re.fullmatch(regex, str(value)):
                self.add_error(name, validation.get("message", "Значення не відповідає формату."))
        for rule in self.scenario.get("validation", {}).get("rules", []):
            if rule.get("type") == "required_if":
                target = rule.get("field")
                depends = rule.get("depends_on")
                expected = rule.get("equals", True)
                if cleaned.get(depends) == expected and cleaned.get(target) in (None, "", [], {}):
                    self.add_error(target, rule.get("message", "Поле обов'язкове за обраної умови."))
        return cleaned

    def grouped_fields(self):
        groups = []
        for group in self.scenario.get("groups", []):
            fields = []
            for meta in group.get("fields", []):
                field = self[meta["key"]]
                fields.append({"field": field, "meta": meta, "is_repeater": meta.get("type") == "repeater", "is_hidden": meta.get("type") in {"hidden", "static_block"}, "schema_json": json.dumps(meta.get("fields", []), ensure_ascii=False)})
            groups.append({
                "key": group["key"],
                "title": group["title"],
                "description": group.get("description", ""),
                "visible_if": group.get("visible_if", ""),
                "fields": fields,
            })
        return groups
