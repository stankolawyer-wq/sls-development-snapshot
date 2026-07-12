from django.test import SimpleTestCase

from sls_ai_core.document_intelligence.builders import (
    scenario,
    smart_form,
)


class FinalScenarioBuilderTests(SimpleTestCase):
    def test_dotted_marker_is_preserved_as_field_key(self):
        variables = [{
            "marker": "case.number",
            "label": "Номер справи",
            "field_type": "text",
            "source_type": "sls",
            "source_path": "case.number",
            "required": True,
            "confidence": 0.95,
        }]
        groups = smart_form(variables)
        field = groups[0]["fields"][0]

        self.assertEqual(field["key"], "case.number")
        self.assertEqual(field["name"], "case.number")
        self.assertEqual(field["marker"], "{{case.number}}")
        self.assertEqual(field["autofill"], ["case.number"])

        definition = scenario(
            "civil.claim",
            "Позовна заява",
            "civil",
            {"variables": variables, "document": {}},
            groups,
        )
        self.assertEqual(
            definition["render"]["scalars"]["{{case.number}}"]["field"],
            "case.number",
        )
