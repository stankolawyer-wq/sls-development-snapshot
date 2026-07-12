from __future__ import annotations

import copy
import shutil
from pathlib import Path
from typing import Any


class DocumentPlatformCompatibilityError(RuntimeError):
    pass


def _canonical_target(repository, scenario_code: str) -> Path:
    if hasattr(repository, "canonical_template"):
        target = repository.canonical_template(scenario_code)
    else:
        root = repository.scenario_root()
        target = Path(root) / scenario_code / "template.docx"

    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _save_definition(repository, definition: dict[str, Any], scenario_code: str):
    if hasattr(repository, "save_draft"):
        return repository.save_draft(
            definition,
            old_code=scenario_code,
        )
    if hasattr(repository, "save"):
        return repository.save(
            definition,
            old_code=scenario_code,
        )
    raise DocumentPlatformCompatibilityError(
        "ScenarioRepository не має сумісного методу save() або save_draft()."
    )


def save_to_document_platform(
    *,
    repository,
    marked_template_path: str | Path,
    scenario_definition: dict[str, Any],
    scenario_code: str,
) -> dict[str, Any]:
    """Save an AI-generated scenario using the actual repository contract.

    Supports both:
    - newer repository: save_template_path() + save_draft();
    - stable repository: scenario_root()/canonical_template() + save().
    """
    source = Path(marked_template_path)
    if not source.exists() or source.suffix.lower() != ".docx":
        raise DocumentPlatformCompatibilityError(
            "Marked DOCX не знайдено або має неправильний формат."
        )

    definition = copy.deepcopy(scenario_definition)
    definition["code"] = scenario_code
    definition.setdefault("document", {})
    definition["document"]["id"] = scenario_code
    definition["document"]["template"] = f"{scenario_code}/template.docx"
    definition["document"]["status"] = "draft"

    if hasattr(repository, "save_template_path"):
        repository.save_template_path(
            source,
            scenario_code,
            "template.docx",
        )
        template_path = _canonical_target(repository, scenario_code)
    else:
        template_path = _canonical_target(repository, scenario_code)
        temporary = template_path.with_suffix(".docx.copying")
        shutil.copy2(source, temporary)
        temporary.replace(template_path)

    scenario_path = _save_definition(
        repository,
        definition,
        scenario_code,
    )

    return {
        "scenario_path": str(scenario_path),
        "template_path": str(template_path),
        "scenario_code": scenario_code,
    }
