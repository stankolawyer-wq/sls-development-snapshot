from django.test import SimpleTestCase

from sls_ai_core.legal_intelligence.mock_analyzer import analyze_case


class RoleStageSeparationTests(SimpleTestCase):
    def test_role_and_stage_are_separate(self):
        result = analyze_case({
            "case": {
                "_id": 25,
                "_model": "cases.case",
                "_label": "Судова справа 0222-1",
                "status": "vidpovidach",
                "stage": "first_instance",
                "procedural_role_display": "Відповідач",
                "stage_display": "Перша інстанція",
            },
            "case_semantics": {
                "procedural_role": {
                    "code": "vidpovidach",
                    "display": "Відповідач",
                },
                "stage": {
                    "code": "first_instance",
                    "display": "Перша інстанція",
                },
            },
            "related": {
                "hearings": [],
                "documents": [],
            },
            "sources": ["case: SLS database"],
        })

        self.assertEqual(result["procedural_role"], "Відповідач")
        self.assertEqual(result["current_stage"], "Перша інстанція")
        self.assertNotEqual(
            result["current_stage"],
            result["procedural_role"],
        )
