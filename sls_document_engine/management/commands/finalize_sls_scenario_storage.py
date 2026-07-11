from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

MARKER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")
SKIP_PARTS = {".designer_history", "_archive"}


def scan_markers(path: Path) -> set[str]:
    result: set[str] = set()
    try:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if not (name.startswith("word/") and name.endswith(".xml")):
                    continue
                payload = archive.read(name)
                try:
                    text = "".join(ElementTree.fromstring(payload).itertext())
                except ElementTree.ParseError:
                    text = re.sub(r"<[^>]+>", "", payload.decode("utf-8", errors="ignore"))
                result.update(MARKER_RE.findall(text))
    except Exception:
        return set()
    return result


def mapped_markers(definition: dict[str, Any]) -> set[str]:
    found: set[str] = set(); render=definition.get("render",{}) or {}
    for marker in (render.get("scalars",{}) or {}):
        match=MARKER_RE.search(str(marker)); found.add(match.group(1) if match else str(marker).strip("{} "))
    for section in ("blocks","conditionals"):
        for item in render.get(section,[]) or []:
            if isinstance(item,dict):
                marker=str(item.get("marker") or ""); match=MARKER_RE.search(marker)
                if marker: found.add(match.group(1) if match else marker.strip("{} "))
    return {x for x in found if x}


def score_template(definition: dict[str, Any], path: Path) -> tuple[int,int,int]:
    expected=mapped_markers(definition); actual=scan_markers(path)
    return (len(expected & actual), -len(actual-expected), -len(expected-actual))


class Command(BaseCommand):
    help = "Consolidate every SLS scenario and DOCX into document_scenarios/<code>/."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Apply migration. Without it, only print the plan.")

    def handle(self, *args, **options):
        base=Path(settings.BASE_DIR); root=base/"document_scenarios"
        seed=base/"sls_document_engine"/"canonical_seed"
        json_sources=[]; docx_sources=[]
        search_roots=[root, base/"sls_document_engine"/"scenarios", base/"sls_document_engine"/"docx_templates", base/"sls_document_engine"/"templates_docx", base/"sls_document_studio"/"docx_templates", base/"sls_document_studio"/"templates_docx", seed]
        for search_root in search_roots:
            if not search_root.exists(): continue
            for p in search_root.rglob("*"):
                if not p.is_file() or any(part in SKIP_PARTS for part in p.parts): continue
                if p.suffix.lower() in {".json",".yaml",".yml"}: json_sources.append(p)
                elif p.suffix.lower()==".docx": docx_sources.append(p)

        definitions={}
        # Priority: canonical folder, current root files, seed, app legacy.
        def priority(p:Path):
            s=str(p).lower()
            if root in p.parents and p.name.startswith("scenario."): return 0
            if p.parent==root: return 1
            if seed in p.parents: return 2
            return 3
        for path in sorted(json_sources,key=priority):
            try:
                if path.suffix.lower()!='.json': continue
                data=json.loads(path.read_text(encoding='utf-8'))
                code=str(data.get('code') or data.get('document',{}).get('id') or path.stem)
                if re.fullmatch(r"[a-z][a-z0-9_.-]{1,119}",code) and code not in definitions:
                    definitions[code]=(data,path)
            except Exception as exc:
                self.stdout.write(self.style.WARNING(f"Skip invalid JSON {path}: {exc}"))

        if not definitions: raise CommandError("No scenario definitions found.")
        plan=[]
        for code,(definition,json_path) in sorted(definitions.items()):
            candidates=[]
            wanted=Path(str(definition.get('document',{}).get('template') or '')).name
            for p in docx_sources:
                name=p.name.lower(); c=code.lower().replace('.','_')
                if wanted and name==wanted.lower(): candidates.append(p)
                elif c in name or code.lower() in str(p).lower(): candidates.append(p)
            # For canonical existing scenario, prefer its template.
            canonical=root/code/'template.docx'
            if canonical.is_file() and canonical not in candidates: candidates.insert(0,canonical)
            if not candidates:
                plan.append((code,json_path,None,None)); continue
            best=max(candidates,key=lambda p: score_template(definition,p))
            plan.append((code,json_path,best,score_template(definition,best)))

        self.stdout.write(self.style.MIGRATE_HEADING("SLS Canonical Storage Migration Plan"))
        for code,j,t,score in plan:
            self.stdout.write(f"- {code}: JSON={j}; DOCX={t or 'NOT FOUND'}; score={score}")
        if not options['apply']:
            self.stdout.write(self.style.WARNING("Dry run only. Re-run with --apply.")); return

        stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
        backup=base/f"document_scenarios_backup_{stamp}"
        legacy=base/f"sls_legacy_scenario_files_{stamp}"
        if root.exists(): shutil.copytree(root,backup)
        legacy.mkdir(parents=True,exist_ok=True)
        report={"backup":str(backup),"legacy":str(legacy),"scenarios":[]}

        # Create canonical data first.
        root.mkdir(parents=True,exist_ok=True)
        for code,json_path,template_path,score in plan:
            if template_path is None: raise CommandError(f"DOCX template not found for {code}")
            data=json.loads(json_path.read_text(encoding='utf-8'))
            data['code']=code; data.setdefault('document',{})['id']=str(data.get('document',{}).get('id') or code)
            data['document']['template']=f"{code}/template.docx"
            for key in ('metadata','definition','title','description','category','template','output_title','source_types'): data.pop(key,None)
            folder=root/code; folder.mkdir(parents=True,exist_ok=True)
            (folder/'scenario.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            shutil.copy2(template_path,folder/'template.docx')
            report['scenarios'].append({"code":code,"json_source":str(json_path),"docx_source":str(template_path),"score":score})

        # Preserve history, remove only legacy active files from root.
        for p in list(root.iterdir()):
            if p.is_dir() and (p.name.startswith('.') or p.name.startswith('_') or p.name in definitions): continue
            target=legacy/'document_scenarios'/p.name
            target.parent.mkdir(parents=True,exist_ok=True); shutil.move(str(p),str(target))
        for p in list(root.iterdir()):
            if p.is_file():
                target=legacy/'document_scenarios'/p.name; target.parent.mkdir(parents=True,exist_ok=True); shutil.move(str(p),str(target))

        # Move app legacy JSON/DOCX out of runtime folders, excluding seed.
        for p in json_sources+docx_sources:
            try:
                if not p.exists() or root in p.parents or seed in p.parents: continue
                rel=p.relative_to(base); target=legacy/rel; target.parent.mkdir(parents=True,exist_ok=True)
                shutil.move(str(p),str(target))
            except Exception as exc:
                self.stdout.write(self.style.WARNING(f"Could not archive {p}: {exc}"))

        (root/'MIGRATION_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        self.stdout.write(self.style.SUCCESS(f"Canonical migration complete. Backup: {backup}"))
        self.stdout.write(self.style.SUCCESS(f"Legacy files archived: {legacy}"))
