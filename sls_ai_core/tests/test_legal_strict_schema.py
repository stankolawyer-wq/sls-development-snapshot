from django.test import SimpleTestCase

from sls_ai_core.legal_intelligence.schemas import (
    CASE_ANALYSIS_SCHEMA,
    EVIDENCE_MATRIX_SCHEMA,
)


def assert_arrays_have_items(node, path="root"):
    if isinstance(node, dict):
        if node.get("type") == "array":
            assert "items" in node, f"Array schema missing items at {path}"
        for key, value in node.items():
            assert_arrays_have_items(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            assert_arrays_have_items(value, f"{path}[{index}]")


class StrictLegalSchemaTests(SimpleTestCase):
    def test_case_schema_arrays(self):
        assert_arrays_have_items(CASE_ANALYSIS_SCHEMA)

    def test_evidence_schema_arrays(self):
        assert_arrays_have_items(EVIDENCE_MATRIX_SCHEMA)

    def test_role_and_stage_preserved(self):
        props = CASE_ANALYSIS_SCHEMA["properties"]
        self.assertIn("procedural_role", props)
        self.assertIn("current_stage", props)
