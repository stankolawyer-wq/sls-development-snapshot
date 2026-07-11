"""Compatibility entry point for SLS Document Platform definitions."""
from .scenario_engine import SCENARIOS, get_scenario, get_scenarios, scenario_manifest
from .metadata_engine import definition_manifest, normalize_metadata, validate_metadata

__all__ = [
    "SCENARIOS",
    "get_scenario",
    "get_scenarios",
    "scenario_manifest",
    "definition_manifest",
    "normalize_metadata",
    "validate_metadata",
]
