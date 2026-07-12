import tempfile
from pathlib import Path
from unittest.mock import Mock

from django.test import SimpleTestCase
from docx import Document

from sls_ai_core.document_intelligence.document_platform_compat import (
    save_to_document_platform,
)


class StableRepository:
    def __init__(self, root: Path):
        self.root = root
        self.saved_definition = None

    def scenario_root(self):
        return self.root

    def save(self, definition, old_code=""):
        self.saved_definition = definition
        path = self.root / f"{definition['code']}.json"
        path.write_text("{}", encoding="utf-8")
        return path


class DocumentPlatformCompatibilityTests(SimpleTestCase):
    def test_stable_repository_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "marked.docx"
            document = Document()
            document.add_paragraph("{{ case.number }}")
            document.save(source)

            repository = StableRepository(root / "document_scenarios")
            result = save_to_document_platform(
                repository=repository,
                marked_template_path=source,
                scenario_definition={
                    "code": "civil.claim",
                    "document": {
                        "id": "civil.claim",
                        "title": "Позов",
                        "template": "old/path.docx",
                        "status": "draft",
                    },
                },
                scenario_code="civil.claim",
            )

            target = (
                root / "document_scenarios"
                / "civil.claim"
                / "template.docx"
            )
            self.assertTrue(target.exists())
            self.assertEqual(
                repository.saved_definition["document"]["template"],
                "civil.claim/template.docx",
            )
            self.assertEqual(
                result["scenario_code"],
                "civil.claim",
            )
