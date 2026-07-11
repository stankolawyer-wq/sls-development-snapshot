"""Compatibility adapter for Enterprise Scenario Wizard validation."""
from __future__ import annotations

from typing import Any, Mapping

from .enterprise_validation import validate_enterprise_scenario


def validate_wizard_definition(
    definition: Mapping[str, Any],
    marker_report: Mapping[str, Any],
    *,
    final: bool = False,
) -> dict[str, Any]:
    """Preserve the Stage 2.2D API while delegating to Stage 2.3A."""
    mode = "generation" if final else "draft"
    result = validate_enterprise_scenario(definition, marker_report, mode=mode)
    # Stage 2.2D frontend expects ``final`` and ``summary``; both remain stable.
    result["final"] = final
    return result
