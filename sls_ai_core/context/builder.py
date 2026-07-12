from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from django.apps import apps
from django.core.exceptions import ObjectDoesNotExist

from .serializers import model_snapshot


class AIContextError(RuntimeError):
    pass


@dataclass
class ContextAdapter:
    scope: str
    model_labels: tuple[str, ...]
    preferred_fields: tuple[str, ...] = ()

    def resolve_model(self):
        for label in self.model_labels:
            try:
                model = apps.get_model(label)
            except LookupError:
                continue
            if model is not None:
                return model
        return None

    def build(self, object_id: Any) -> dict[str, Any]:
        model = self.resolve_model()
        if model is None:
            raise AIContextError(
                f"Для scope «{self.scope}» не знайдено сумісну модель SLS."
            )
        try:
            instance = model._default_manager.get(pk=object_id)
        except (ObjectDoesNotExist, ValueError, TypeError) as exc:
            raise AIContextError(
                f"Об’єкт {self.scope} з ID {object_id} не знайдено."
            ) from exc
        include = set(self.preferred_fields) if self.preferred_fields else None
        return model_snapshot(instance, include_fields=include)


class ContextBuilder:
    def __init__(self) -> None:
        self._adapters: dict[str, ContextAdapter] = {
            "case": ContextAdapter(
                scope="case",
                model_labels=("cases.Case",),
            ),
            "client": ContextAdapter(
                scope="client",
                model_labels=("clients.Client",),
            ),
            "document": ContextAdapter(
                scope="document",
                model_labels=("documents.Document", "client_documents.ClientDocument"),
            ),
            "contract": ContextAdapter(
                scope="contract",
                model_labels=("contracts.Contract",),
            ),
            "service": ContextAdapter(
                scope="service",
                model_labels=("legal_services.LegalService",),
            ),
        }

    def register(self, adapter: ContextAdapter) -> None:
        self._adapters[adapter.scope] = adapter

    def build(
        self,
        *,
        scope: str = "none",
        object_ids: list[Any] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        scope = (scope or "none").strip()
        object_ids = object_ids or []
        if scope == "none":
            return {
                "scope": "none",
                "objects": [],
                "facts": extra or {},
                "missing": [],
                "meta": {"external_transfer_allowed": False},
            }
        try:
            adapter = self._adapters[scope]
        except KeyError as exc:
            raise AIContextError(f"Непідтримуваний AI context scope: {scope}") from exc

        objects = []
        missing = []
        for object_id in object_ids:
            try:
                objects.append(adapter.build(object_id))
            except AIContextError as exc:
                missing.append({"id": object_id, "error": str(exc)})

        return {
            "scope": scope,
            "objects": objects,
            "facts": extra or {},
            "missing": missing,
            "meta": {
                "source": "SLS",
                "object_count": len(objects),
                "missing_count": len(missing),
                "external_transfer_allowed": False,
            },
        }

    def scopes(self) -> list[str]:
        return ["none"] + sorted(self._adapters)


context_builder = ContextBuilder()
