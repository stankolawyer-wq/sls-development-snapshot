import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase
from docx import Document

from sls_ai_core.document_intelligence.canonical_save import (
    atomic_save_scenario,
)


class RepositoryStub:
    def __init__(self, root):
        self._root = Path(root)

    def scenario_root(self):
        self._root.mkdir(parents=True, exist_ok=True)
        return self._root

    def normalize_code(self, value):
        return value


class AtomicCanonicalSaveTests(SimpleTestCase):
    def _definition(self):
        return {
            "code": "civil.claim",
            "schema": "1.0",
            "document": {
                "id": "civil.claim",
                "title": "Позовна заява",
                "template": "civil.claim/template.docx",
                "status": "draft",
            },
            "sources": {
                "allowed": ["case", "client"],
                "required": False,
            },
            "groups": [{
                "key": "group_1",
                "title": "Дані",
                "fields": [{
                    "key": "case.number",
                    "name": "case.number",
                    "marker": "{{case.number}}",
                    "label": "Номер справи",
                    "type": "text",
                    "required": True,
                    "editable": True,
                    "validation": {},
                    "autofill": ["case.number"],
                    "visible_if": "",
                    "readonly_when_autofilled": False,
                }],
            }],
            "render": {
                "computed": [],
                "scalars": {
                    "{{case.number}}": {
                        "field": "case.number",
                        "required": True,
                    }
                },
                "blocks": [],
                "conditionals": [],
            },
            "validation": {"rules": []},
        }

    def test_writes_both_files_as_one_scenario(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            marked = root / "marked.docx"
            doc = Document()
            doc.add_paragraph("{{case.number}}")
            doc.save(marked)

            repository = RepositoryStub(root / "document_scenarios")

            with patch(
                "sls_ai_core.document_intelligence.canonical_save.get_scenarios",
                return_value={"civil.claim": self._definition()},
            ):
                result = atomic_save_scenario(
                    repository=repository,
                    marked_template_path=marked,
                    scenario_definition=self._definition(),
                    scenario_code="civil.claim",
                )

            folder = root / "document_scenarios" / "civil.claim"
            self.assertTrue((folder / "scenario.json").exists())
            self.assertTrue((folder / "template.docx").exists())
            payload = json.loads(
                (folder / "scenario.json").read_text(encoding="utf-8")
            )
            self.assertEqual(payload["code"], "civil.claim")
            self.assertEqual(
                payload["groups"][0]["fields"][0]["key"],
                "case.number",
            )
            self.assertEqual(
                result["scenario_path"],
                str(folder / "scenario.json"),
            )

    def test_runtime_failure_rolls_back_previous_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scenarios = root / "document_scenarios"
            old = scenarios / "civil.claim"
            old.mkdir(parents=True)
            (old / "scenario.json").write_text(
                '{"old": true}',
                encoding="utf-8",
            )
            old_doc = Document()
            old_doc.add_paragraph("OLD")
            old_doc.save(old / "template.docx")

            marked = root / "marked.docx"
            new_doc = Document()
            new_doc.add_paragraph("NEW")
            new_doc.save(marked)

            repository = RepositoryStub(scenarios)

            with patch(
                "sls_ai_core.document_intelligence.canonical_save.get_scenarios",
                return_value={},
            ):
                with self.assertRaises(Exception):
                    atomic_save_scenario(
                        repository=repository,
                        marked_template_path=marked,
                        scenario_definition=self._definition(),
                        scenario_code="civil.claim",
                    )

            self.assertEqual(
                json.loads(
                    (old / "scenario.json").read_text(encoding="utf-8")
                ),
                {"old": True},
            )
