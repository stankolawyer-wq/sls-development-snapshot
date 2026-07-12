from django.test import SimpleTestCase

from sls_ai_core.legal_intelligence.schemas import (
    CASE_ANALYSIS_SCHEMA,
    EVIDENCE_MATRIX_SCHEMA,
)


def assert_strict_schema(node, path="root"):
    if isinstance(node, dict):
        if node.get("type") == "array":
            assert "items" in node, f"Array schema missing items at {path}"
        if node.get("type") == "object":
            assert (
                node.get("additionalProperties") is False
            ), f"Object schema must set additionalProperties=False at {path}"

            properties = node.get("properties", {})
            required = set(node.get("required", []))
            missing = set(properties) - required
            assert not missing, (
                f"Strict object must require every property at {path}: "
                f"{sorted(missing)}"
            )

        for key, value in node.items():
            assert_strict_schema(value, f"{path}.{key}")

    elif isinstance(node, list):
        for index, value in enumerate(node):
            assert_strict_schema(value, f"{path}[{index}]")


class StrictLegalObjectSchemaTests(SimpleTestCase):
    def test_case_schema_is_strict_recursively(self):
        assert_strict_schema(CASE_ANALYSIS_SCHEMA)

    def test_evidence_schema_is_strict_recursively(self):
        assert_strict_schema(EVIDENCE_MATRIX_SCHEMA)

    def test_action_payload_contract(self):
        payload = (
            CASE_ANALYSIS_SCHEMA["properties"]
            ["next_actions"]["items"]["properties"]["payload"]
        )
        self.assertFalse(payload["additionalProperties"])
        self.assertEqual(
            set(payload["required"]),
            {"case_id", "title", "description"},
        )
