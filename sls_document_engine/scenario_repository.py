"""Filesystem-backed repository for portable SLS scenario definitions."""
from __future__ import annotations

import copy
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from django.conf import settings

from .scenario_engine import ScenarioError, get_scenario, get_scenarios, validate_scenario
from .docx_marker_service import build_marker_report, scan_docx_markers

CODE_RE = re.compile(r"^[a-z][a-z0-9_.-]{1,119}$")
VERSION_RE = re.compile(r"[0-9TZ]+")


class ScenarioRepository:
    """Single persistence boundary for Scenario Designer assets."""

    def scenario_root(self) -> Path:
        root = Path(getattr(settings, "SLS_SCENARIO_DESIGNER_ROOT", Path(settings.BASE_DIR) / "document_scenarios"))
        root.mkdir(parents=True, exist_ok=True)
        return root.resolve()

    def template_root(self) -> Path:
        """Legacy template root retained only for backward-compatible reads."""
        root = self.scenario_root() / "templates"
        return root.resolve()

    def canonical_template(self, code: str) -> Path:
        """Return the single canonical DOCX path for a scenario."""
        code = self.normalize_code(code)
        return self._safe_under(
            self.scenario_root() / code / "template.docx",
            self.scenario_root(),
        )

    def history_root(self) -> Path:
        root = self.scenario_root() / ".designer_history"
        root.mkdir(parents=True, exist_ok=True)
        return root.resolve()

    @staticmethod
    def _safe_under(path: Path, root: Path) -> Path:
        path = path.resolve()
        root = root.resolve()
        if path != root and root not in path.parents:
            raise ScenarioError("Недопустимий шлях сценарію")
        return path

    @staticmethod
    def normalize_code(value: str) -> str:
        code = (value or "").strip().lower().replace(" ", "_")
        if not CODE_RE.fullmatch(code):
            raise ScenarioError("Код має починатися з латинської літери та містити лише a-z, 0-9, '.', '_' або '-'.")
        return code

    def scenario_file(self, code: str) -> Path:
        code = self.normalize_code(code)
        return self._safe_under(self.scenario_root() / f"{code}.json", self.scenario_root())

    def find_path(self, code: str) -> Path | None:
        code = self.normalize_code(code)
        candidates: list[Path] = []
        for suffix in (".json", ".yaml", ".yml"):
            candidates.extend(self.scenario_root().rglob(f"{code}{suffix}"))
        engine_root = Path(__file__).resolve().parent / "scenarios"
        for suffix in (".json", ".yaml", ".yml"):
            candidates.extend(engine_root.rglob(f"{code}{suffix}"))
        return sorted(candidates, key=lambda p: ("document_scenarios" not in str(p), len(str(p))))[0] if candidates else None

    def list_manifest(self) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        scenarios = get_scenarios()
        for code, scenario in sorted(scenarios.items(), key=lambda item: (item[1].get("title") or item[0]).lower()):
            path = self.find_path(code)
            document = scenario.get("document", {}) or {}
            result.append({
                "code": code,
                "title": scenario.get("title") or document.get("title") or code,
                "category": scenario.get("category") or document.get("category", ""),
                "version": document.get("version", "1.0"),
                "status": document.get("status", "active"),
                "template": document.get("template", ""),
                "field_count": sum(len(group.get("fields", [])) for group in scenario.get("groups", [])),
                "editable": bool(path),
                "path": str(path or ""),
            })
        return result

    def load(self, code: str) -> dict[str, Any]:
        return copy.deepcopy(get_scenario(self.normalize_code(code)))

    def _snapshot_path(self, code: str) -> Path:
        folder = self._safe_under(self.history_root() / self.normalize_code(code), self.history_root())
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        return folder / f"{stamp}.json"

    def _save_snapshot(self, code: str, payload: Mapping[str, Any]) -> Path:
        path = self._snapshot_path(code)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    def list_versions(self, code: str) -> list[dict[str, str]]:
        folder = self.history_root() / self.normalize_code(code)
        if not folder.exists():
            return []
        result = []
        for path in sorted(folder.glob("*.json"), reverse=True):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                title = payload.get("document", {}).get("title", code)
            except (OSError, json.JSONDecodeError, TypeError):
                title = code
            result.append({"id": path.stem, "title": title, "created": path.stem})
        return result

    def save(self, definition: Mapping[str, Any], old_code: str = "", create_snapshot: bool = True) -> Path:
        code = self.normalize_code(str(definition.get("code", "")))
        normalized = json.loads(json.dumps(definition, ensure_ascii=False, default=str))
        errors = [issue for issue in validate_scenario(normalized) if issue.level == "error"]
        if errors:
            raise ScenarioError("; ".join(f"{issue.path}: {issue.message}" for issue in errors))

        target = self.scenario_file(code)
        if create_snapshot and target.exists():
            try:
                self._save_snapshot(code, json.loads(target.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError, TypeError):
                pass

        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(json.dumps(normalized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(target)

        if old_code and self.normalize_code(old_code) != code:
            old_path = self.find_path(old_code)
            if old_path and self.scenario_root() in old_path.resolve().parents:
                old_path.unlink(missing_ok=True)
        return target

    def restore(self, code: str, version_id: str) -> Path:
        code = self.normalize_code(code)
        if not VERSION_RE.fullmatch(version_id or ""):
            raise ScenarioError("Некоректний ідентифікатор версії")
        path = self._safe_under(self.history_root() / code / f"{version_id}.json", self.history_root())
        if not path.exists():
            raise ScenarioError("Версію не знайдено")
        payload = json.loads(path.read_text(encoding="utf-8"))
        current = self.find_path(code)
        if current and current.exists():
            try:
                self._save_snapshot(code, json.loads(current.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError, TypeError):
                pass
        return self.save(payload, old_code=code, create_snapshot=False)

    def save_uploaded_template(self, upload, code: str, original_name: str | None = None) -> str:
        code = self.normalize_code(code)
        name = Path(original_name or getattr(upload, "name", "template.docx")).name
        if Path(name).suffix.lower() != ".docx":
            raise ScenarioError("Шаблон має бути у форматі DOCX")
        target = self.canonical_template(code)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".docx.uploading")
        with temporary.open("wb") as destination:
            for chunk in upload.chunks():
                destination.write(chunk)
        temporary.replace(target)
        return str(target.relative_to(self.scenario_root())).replace("\\", "/")

    def locate_template(self, template_value: str) -> Path | None:
        """Locate a DOCX, preferring canonical scenario storage.

        Canonical contract:
            document_scenarios/<scenario_code>/template.docx

        Older locations remain read-only fallbacks so existing installations
        can be migrated without breaking document generation.
        """
        value = (template_value or "").replace("\\", "/").lstrip("/")
        if not value:
            return None

        app_root = Path(__file__).resolve().parent.parent
        candidates = [
            # Final canonical storage.
            self.scenario_root() / value,
            # Legacy storage retained for read compatibility only.
            self.template_root() / value,
            app_root / "docx_templates" / value,
            Path(settings.BASE_DIR) / "sls_document_studio" / "docx_templates" / value,
            Path(settings.BASE_DIR) / "sls_document_studio" / "templates_docx" / value,
        ]
        for item in candidates:
            if item.exists() and item.is_file():
                return item.resolve()

        # If JSON contains only a filename, try the canonical scenario folder
        # inferred from no path only when there is exactly one matching file.
        name = Path(value).name
        canonical_matches = [
            item
            for item in self.scenario_root().glob(f"*/{name}")
            if item.is_file() and item.parent.name not in {"templates", ".designer_history"}
        ]
        if len(canonical_matches) == 1:
            return canonical_matches[0].resolve()

        legacy_root = self.template_root()
        legacy_matches = list(legacy_root.rglob(name)) if legacy_root.exists() else []
        return legacy_matches[0].resolve() if len(legacy_matches) == 1 else None

    def marker_report(self, definition: Mapping[str, Any]) -> dict[str, Any]:
        template = self.locate_template(str(definition.get("document", {}).get("template", "")))
        return build_marker_report(definition, template)

    def duplicate(self, code: str, new_code: str, new_title: str) -> Path:
        source = self.load(code)
        source["code"] = self.normalize_code(new_code)
        source.setdefault("document", {})["id"] = source["code"]
        source["document"]["title"] = new_title.strip() or source["code"]
        source["document"]["output_title"] = source["document"]["title"]
        source.setdefault("ui", {})["menu_title"] = source["document"]["title"]

        old_template = self.locate_template(source["document"].get("template", ""))
        if old_template:
            folder = self.template_root() / source["code"]
            folder.mkdir(parents=True, exist_ok=True)
            new_template = folder / "template.docx"
            shutil.copy2(old_template, new_template)
            source["document"]["template"] = str(new_template.relative_to(self.template_root())).replace("\\", "/")
        return self.save(source, create_snapshot=False)

    def delete(self, code: str) -> None:
        path = self.find_path(code)
        if not path:
            raise ScenarioError("Сценарій не знайдено")
        if self.scenario_root() not in path.resolve().parents:
            raise ScenarioError("Вбудований сценарій не видаляється. Спочатку збережіть його копію у document_scenarios.")
        try:
            self._save_snapshot(code, json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError, TypeError):
            pass
        path.unlink(missing_ok=True)


scenario_repository = ScenarioRepository()

# Compatibility functions for incremental migration.
scenario_root = scenario_repository.scenario_root
template_root = scenario_repository.template_root
history_root = scenario_repository.history_root
normalize_code = scenario_repository.normalize_code
scenario_file = scenario_repository.scenario_file
designer_manifest = scenario_repository.list_manifest
find_scenario_path = scenario_repository.find_path
load_for_designer = scenario_repository.load
list_designer_versions = scenario_repository.list_versions
restore_designer_version = scenario_repository.restore
save_definition = scenario_repository.save
save_uploaded_template = scenario_repository.save_uploaded_template
locate_template = scenario_repository.locate_template
definition_marker_report = scenario_repository.marker_report
duplicate_definition = scenario_repository.duplicate
delete_definition = scenario_repository.delete
