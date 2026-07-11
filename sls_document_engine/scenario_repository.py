"""Canonical filesystem repository for SLS scenario definitions.

SLS 5.5B Final Refactoring.
Every active scenario lives only in::

    document_scenarios/<scenario_code>/scenario.json
    document_scenarios/<scenario_code>/template.docx

Legacy locations are migration inputs only and are never used at runtime.
"""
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
from .docx_marker_service import build_marker_report

CODE_RE = re.compile(r"^[a-z][a-z0-9_.-]{1,119}$")
VERSION_RE = re.compile(r"[0-9TZ]+")


class ScenarioRepository:
    def scenario_root(self) -> Path:
        root = Path(getattr(settings, "SLS_SCENARIO_DESIGNER_ROOT", Path(settings.BASE_DIR) / "document_scenarios"))
        root.mkdir(parents=True, exist_ok=True)
        return root.resolve()

    def scenario_dir(self, code: str) -> Path:
        code = self.normalize_code(code)
        path = self.scenario_root() / code
        path.mkdir(parents=True, exist_ok=True)
        return self._safe_under(path, self.scenario_root())

    def template_root(self) -> Path:
        """Compatibility alias: templates now live inside each scenario folder."""
        return self.scenario_root()

    def history_root(self) -> Path:
        root = self.scenario_root() / ".designer_history"
        root.mkdir(parents=True, exist_ok=True)
        return root.resolve()

    @staticmethod
    def _safe_under(path: Path, root: Path) -> Path:
        path = path.resolve(); root = root.resolve()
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
        return self.scenario_dir(code) / "scenario.json"

    def canonical_template(self, code: str) -> Path:
        return self.scenario_dir(code) / "template.docx"

    def find_path(self, code: str) -> Path | None:
        code = self.normalize_code(code)
        folder = self.scenario_root() / code
        for name in ("scenario.json", "scenario.yaml", "scenario.yml"):
            path = folder / name
            if path.is_file(): return path.resolve()
        return None

    def list_manifest(self) -> list[dict[str, Any]]:
        result=[]
        for code, scenario in sorted(get_scenarios().items(), key=lambda item: (item[1].get("title") or item[0]).lower()):
            path=self.find_path(code); document=scenario.get("document", {}) or {}
            result.append({
                "code": code,
                "title": scenario.get("title") or document.get("title") or code,
                "category": scenario.get("category") or document.get("category", ""),
                "version": document.get("version", "1.0"),
                "status": document.get("status", "active"),
                "template": document.get("template", ""),
                "field_count": sum(len(g.get("fields", [])) for g in scenario.get("groups", [])),
                "editable": bool(path), "path": str(path or ""),
            })
        return result

    def load(self, code: str) -> dict[str, Any]:
        return copy.deepcopy(get_scenario(self.normalize_code(code)))

    def _snapshot_path(self, code: str) -> Path:
        folder=self._safe_under(self.history_root()/self.normalize_code(code), self.history_root())
        folder.mkdir(parents=True, exist_ok=True)
        stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        return folder/f"{stamp}.json"

    def _save_snapshot(self, code: str, payload: Mapping[str, Any]) -> Path:
        path=self._snapshot_path(code)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        return path

    def list_versions(self, code: str) -> list[dict[str, str]]:
        folder=self.history_root()/self.normalize_code(code)
        if not folder.exists(): return []
        result=[]
        for path in sorted(folder.glob("*.json"), reverse=True):
            try: title=json.loads(path.read_text(encoding="utf-8")).get("document",{}).get("title",code)
            except Exception: title=code
            result.append({"id":path.stem,"title":title,"created":path.stem})
        return result

    def _normalize_for_storage(self, definition: Mapping[str, Any]) -> dict[str, Any]:
        normalized=json.loads(json.dumps(definition, ensure_ascii=False, default=str))
        code=self.normalize_code(str(normalized.get("code", "")))
        normalized["code"]=code
        document=normalized.setdefault("document", {})
        document["id"]=str(document.get("id") or code)
        document["template"]=f"{code}/template.docx"
        for key in ("metadata","definition","title","description","category","template","output_title","source_types"):
            normalized.pop(key, None)
        return normalized

    def save(self, definition: Mapping[str, Any], old_code: str = "", create_snapshot: bool = True) -> Path:
        normalized=self._normalize_for_storage(definition); code=normalized["code"]
        errors=[i for i in validate_scenario(normalized) if i.level=="error"]
        if errors: raise ScenarioError("; ".join(f"{i.path}: {i.message}" for i in errors))
        target=self.scenario_file(code)
        if create_snapshot and target.exists():
            try: self._save_snapshot(code, json.loads(target.read_text(encoding="utf-8")))
            except Exception: pass
        temporary=target.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(normalized, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        temporary.replace(target)
        if old_code and self.normalize_code(old_code)!=code:
            old_dir=self.scenario_root()/self.normalize_code(old_code)
            if old_dir.exists(): shutil.rmtree(old_dir)
        return target

    def save_draft(self, definition: Mapping[str, Any], old_code: str = "") -> Path:
        normalized=self._normalize_for_storage(definition); code=normalized["code"]
        document=normalized.setdefault("document", {})
        if not str(document.get("title") or "").strip(): raise ScenarioError("Назва документа обов'язкова навіть для чернетки")
        document["status"]="draft"
        normalized.setdefault("schema","1.0")
        normalized.setdefault("sources", {"allowed":["case"],"required":False,"priority":["case","manual"],"allow_manual":True})
        normalized.setdefault("groups",[])
        normalized.setdefault("render", {"computed":[],"scalars":{},"blocks":[],"conditionals":[]})
        normalized.setdefault("validation", {"rules":[]})
        target=self.scenario_file(code)
        if target.exists():
            try: self._save_snapshot(code, json.loads(target.read_text(encoding="utf-8")))
            except Exception: pass
        tmp=target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(normalized,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); tmp.replace(target)
        if old_code and self.normalize_code(old_code)!=code:
            old_dir=self.scenario_root()/self.normalize_code(old_code)
            if old_dir.exists(): shutil.rmtree(old_dir)
        return target

    def restore(self, code: str, version_id: str) -> Path:
        code=self.normalize_code(code)
        if not VERSION_RE.fullmatch(version_id or ""): raise ScenarioError("Некоректний ідентифікатор версії")
        path=self._safe_under(self.history_root()/code/f"{version_id}.json", self.history_root())
        if not path.exists(): raise ScenarioError("Версію не знайдено")
        payload=json.loads(path.read_text(encoding="utf-8"))
        current=self.find_path(code)
        if current:
            try: self._save_snapshot(code, json.loads(current.read_text(encoding="utf-8")))
            except Exception: pass
        return self.save(payload, old_code=code, create_snapshot=False)

    def save_uploaded_template(self, upload, code: str, original_name: str | None = None) -> str:
        code=self.normalize_code(code)
        name=Path(original_name or getattr(upload,"name","template.docx")).name
        if Path(name).suffix.lower()!=".docx": raise ScenarioError("Шаблон має бути у форматі DOCX")
        target=self.canonical_template(code); tmp=target.with_suffix(".docx.uploading")
        with tmp.open("wb") as dst:
            for chunk in upload.chunks(): dst.write(chunk)
        tmp.replace(target)
        return f"{code}/template.docx"

    def locate_template(self, template_value: str, code: str = "") -> Path | None:
        value=(template_value or "").replace("\\","/").lstrip("/")
        candidate=self.scenario_root()/value
        if candidate.is_file(): return candidate.resolve()
        if code:
            candidate=self.canonical_template(code)
            if candidate.is_file(): return candidate.resolve()
        return None

    def marker_report(self, definition: Mapping[str, Any]) -> dict[str, Any]:
        code=str(definition.get("code") or definition.get("document",{}).get("id") or "")
        template=self.locate_template(str(definition.get("document",{}).get("template", "")), code=code)
        return build_marker_report(definition, template)

    def duplicate(self, code: str, new_code: str, new_title: str) -> Path:
        source=self.load(code); new_code=self.normalize_code(new_code)
        source["code"]=new_code; source.setdefault("document",{})["id"]=new_code
        source["document"]["title"]=new_title.strip() or new_code
        source["document"]["output_title"]=source["document"]["title"]
        source.setdefault("ui",{})["menu_title"]=source["document"]["title"]
        old_template=self.locate_template(str(source["document"].get("template","")), code=code)
        if old_template: shutil.copy2(old_template, self.canonical_template(new_code))
        source["document"]["template"]=f"{new_code}/template.docx"
        return self.save(source, create_snapshot=False)

    def delete(self, code: str) -> None:
        path=self.find_path(code)
        if not path: raise ScenarioError("Сценарій не знайдено")
        try: self._save_snapshot(code, json.loads(path.read_text(encoding="utf-8")))
        except Exception: pass
        shutil.rmtree(self.scenario_root()/self.normalize_code(code), ignore_errors=True)

scenario_repository=ScenarioRepository()
scenario_root=scenario_repository.scenario_root
template_root=scenario_repository.template_root
history_root=scenario_repository.history_root
normalize_code=scenario_repository.normalize_code
scenario_file=scenario_repository.scenario_file
designer_manifest=scenario_repository.list_manifest
find_scenario_path=scenario_repository.find_path
load_for_designer=scenario_repository.load
list_designer_versions=scenario_repository.list_versions
restore_designer_version=scenario_repository.restore
save_definition=scenario_repository.save
save_draft_definition=scenario_repository.save_draft
save_uploaded_template=scenario_repository.save_uploaded_template
locate_template=scenario_repository.locate_template
definition_marker_report=scenario_repository.marker_report
duplicate_definition=scenario_repository.duplicate
delete_definition=scenario_repository.delete
