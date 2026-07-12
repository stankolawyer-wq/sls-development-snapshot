import tempfile
from pathlib import Path

from django.test import TestCase
from docx import Document

from sls_ai_core.document_intelligence.builders import quality
from sls_ai_core.document_intelligence.pipeline import document_intelligence_pipeline


class DocumentIntelligenceAcceptanceFixTests(TestCase):
    def test_zero_variables_is_blocked_and_zero_score(self):
        result = quality({
            "variables": [],
            "warnings": ["Mock warning"],
        })
        self.assertFalse(result["ready_for_draft"])
        self.assertEqual(result["score"], 0.0)
        self.assertTrue(result["blocking_issues"])

    def test_mock_detects_case_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "test.docx"
            document = Document()
            document.add_paragraph("Справа № 444/2147/26")
            document.save(source)

            analysis = document_intelligence_pipeline.analyze(
                source,
                "mock",
            )
            markers = {
                item["marker"] for item in analysis.get("variables", [])
            }
            self.assertIn("case.number", markers)
            self.assertTrue(
                analysis["_quality_audit"]["ready_for_draft"]
            )
