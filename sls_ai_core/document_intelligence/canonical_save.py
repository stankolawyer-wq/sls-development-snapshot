from __future__ import annotations

import copy
import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from docx import Document

from sls_document_engine.scenario_engine import (
    ScenarioError,
    get_scenarios,
    validate_scenario,
)


class CanonicalScenarioSaveError(RuntimeError):
    pass


def _validate_docx(path: Path) -> None:
    if not path.is_file() or path.suffix.lower() != ".docx":
        raise CanonicalScenarioSaveError(
            "Marked template.docx відсутній або має неправильний формат."
        )
    try:
        Document(str(path))
    except Exception as exc:
        raise CanonicalScenarioSaveError(
            f"Marked DOCX пошкоджений: {exc}"
        ) from exc


def _prepare_definition(
    repository,
    definition: Mapping[str, Any],
    scenario_code: str,
) -> dict[str, Any]:
    code = repository.normalize_code(scenario_code)
    payload = copy.deepcopy(dict(definition))
    payload["code"] = code
    payload.setdefault("schema", "1.0")

    document = payload.setdefault("document", {})
    document["id"] = code
    document["template"] = f"{code}/template.docx"
    document["status"] = "draft"
    if not str(document.get("title") or "").strip():
        raise CanonicalScenarioSaveError("Назва документа обов'язкова.")

    payload.setdefault(
        "sources",
        {
            "allowed": ["case", "client"],
            "required": False,
            "priority": ["case", "client", "manual"],
            "allow_manual": True,
        },
    )
    if not (payload.get("sources") or {}).get("allowed"):
        payload["sources"]["allowed"] = ["case", "client"]

    payload.setdefault("groups", [])
    payload.setdefault(
        "render",
        {
            "computed": [],
            "scalars": {},
            "blocks": [],
            "conditionals": [],
        },
    )
    payload.setdefault("validation", {"rules": []})

    errors = [
        issue for issue in validate_scenario(payload)
        if issue.level == "error"
    ]
    if errors:
        raise CanonicalScenarioSaveError(
            "Scenario validation failed: "
            + "; ".join(
                f"{issue.path}: {issue.message}"
                for issue in errors
            )
        )
    return payload


def _backup_dir(root: Path, code: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = root / ".ai_import_backups" / code
    folder.mkdir(parents=True, exist_ok=True)
    return folder / stamp


def atomic_save_scenario(
    *,
    repository,
    marked_template_path: str | Path,
    scenario_definition: Mapping[str, Any],
    scenario_code: str,
) -> dict[str, str]:
    """Atomically commit scenario.json and template.docx as one unit.

    Runtime never sees a half-written scenario. Existing target is restored if
    validation, filesystem commit, or runtime registration fails.
    """
    source_template = Path(marked_template_path).resolve()
    _validate_docx(source_template)

    code = repository.normalize_code(scenario_code)
    root = Path(repository.scenario_root()).resolve()
    target = root / code
    stage = root / f".ai_stage_{code}_{uuid.uuid4().hex}"
    backup = _backup_dir(root, code)
    payload = _prepare_definition(
        repository,
        scenario_definition,
        code,
    )

    stage.mkdir(parents=True, exist_ok=False)
    target_moved = False

    try:
        staged_template = stage / "template.docx"
        staged_scenario = stage / "scenario.json"

        shutil.copy2(source_template, staged_template)
        _validate_docx(staged_template)
        staged_scenario.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # Re-read before commit to catch encoding/serialization errors.
        reloaded = json.loads(staged_scenario.read_text(encoding="utf-8"))
        errors = [
            issue for issue in validate_scenario(reloaded)
            if issue.level == "error"
        ]
        if errors:
            raise CanonicalScenarioSaveError(
                "Staged scenario validation failed: "
                + "; ".join(
                    f"{issue.path}: {issue.message}"
                    for issue in errors
                )
            )

        if target.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            target.rename(backup)
            target_moved = True

        stage.rename(target)

        # Runtime registration is part of the transaction.
        runtime = get_scenarios().get(code)
        if runtime is None:
            raise CanonicalScenarioSaveError(
                "Scenario files were written, but runtime registration failed."
            )
        if not (target / "scenario.json").is_file():
            raise CanonicalScenarioSaveError(
                "Canonical scenario.json was not created."
            )
        if not (target / "template.docx").is_file():
            raise CanonicalScenarioSaveError(
                "Canonical template.docx was not created."
            )

        return {
            "scenario_code": code,
            "scenario_path": str(target / "scenario.json"),
            "template_path": str(target / "template.docx"),
            "backup_path": str(backup) if target_moved else "",
        }

    except Exception:
        # Remove incomplete newly committed target.
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)

        # Restore exact previous state.
        if target_moved and backup.exists():
            backup.rename(target)

        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
        raise

    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
