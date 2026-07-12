from django.test import SimpleTestCase

from sls_ai_core.document_intelligence.mock_analyzer import analyze


class MockAnalyzerPersonValidationTests(SimpleTestCase):
    def test_legal_phrase_is_not_person_name(self):
        result = analyze([{
            "id": "body:1",
            "text": "Позивач обґрунтовує свої вимоги належними доказами.",
        }])
        markers = {
            item["marker"] for item in result.get("variables", [])
        }
        self.assertNotIn("case.claimant_name", markers)

    def test_real_person_name_is_detected(self):
        result = analyze([{
            "id": "body:1",
            "text": "Позивач: Янкович Василь Дмитрович",
        }])
        markers = {
            item["marker"] for item in result.get("variables", [])
        }
        self.assertIn("case.claimant_name", markers)
