from decimal import Decimal, InvalidOperation

from django.contrib import admin
from django.core.exceptions import FieldDoesNotExist, FieldError
from django.db import models
from django.db.models import Q
from django.utils.text import smart_split


TEXT_FIELD_CLASSES = (
    models.CharField,
    models.TextField,
    models.EmailField,
    models.SlugField,
    models.URLField,
    models.FileField,
)

NUMBER_FIELD_CLASSES = (
    models.IntegerField,
    models.PositiveIntegerField,
    models.PositiveSmallIntegerField,
    models.BigIntegerField,
    models.SmallIntegerField,
    models.AutoField,
    models.BigAutoField,
    models.DecimalField,
    models.FloatField,
)


def _normalize_search_field(field_name):
    if not field_name:
        return ""
    if field_name[0] in ("^", "=", "@"):
        return field_name[1:]
    return field_name


def _resolve_model_field(model, field_path):
    """Return final Django field for model path like client__last_name.

    Invalid paths are ignored by returning None. This prevents FieldError in
    admin search when a field was renamed in another module.
    """
    current_model = model
    parts = [part for part in field_path.split("__") if part]
    if not parts:
        return None, ""

    for index, part in enumerate(parts):
        try:
            field = current_model._meta.get_field(part)
        except FieldDoesNotExist:
            return None, ""

        is_last = index == len(parts) - 1
        if is_last:
            return field, "__".join(parts)

        if getattr(field, "remote_field", None) and field.remote_field and field.remote_field.model:
            current_model = field.remote_field.model
        else:
            return None, ""

    return None, ""


class UniversalSearchAdminMixin:
    """Safe, uniform search for SLS admin modules.

    The standard Django admin search is strict: one renamed field in
    search_fields can break the whole changelist with FieldError. This mixin
    validates each search path, skips invalid paths, and searches text fields
    with icontains while searching numeric fields by exact numeric value.
    """

    def get_search_results(self, request, queryset, search_term):
        search_term = (search_term or "").strip()
        if not search_term:
            return queryset, False

        search_fields = getattr(self, "search_fields", ()) or ()
        if not search_fields:
            return queryset, False

        q_object = Q()
        terms = [search_term]
        try:
            terms += [part.strip('"') for part in smart_split(search_term) if part.strip('"')]
        except Exception:
            pass

        unique_terms = []
        for term in terms:
            if term and term not in unique_terms:
                unique_terms.append(term)

        digits_only = "".join(ch for ch in search_term if ch.isdigit())
        decimal_value = None
        numeric_value = None
        if digits_only:
            try:
                numeric_value = int(digits_only)
            except ValueError:
                numeric_value = None
        try:
            decimal_value = Decimal(search_term.replace(" ", "").replace(",", "."))
        except (InvalidOperation, ValueError):
            decimal_value = None

        for raw_field in search_fields:
            field_path = _normalize_search_field(raw_field)
            field, resolved_path = _resolve_model_field(self.model, field_path)
            if not field:
                continue

            if isinstance(field, TEXT_FIELD_CLASSES):
                for term in unique_terms:
                    q_object |= Q(**{f"{resolved_path}__icontains": term})
                continue

            if isinstance(field, NUMBER_FIELD_CLASSES):
                value = decimal_value if isinstance(field, (models.DecimalField, models.FloatField)) else numeric_value
                if value is not None:
                    q_object |= Q(**{f"{resolved_path}__exact": value})
                continue

            # Dates and booleans are intentionally not searched here. They are
            # better handled by filters/date_hierarchy and should not break search.

        if not q_object:
            return queryset.none(), False

        try:
            return queryset.filter(q_object), True
        except FieldError:
            return queryset.none(), False


class UniversalSearchModelAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    pass
