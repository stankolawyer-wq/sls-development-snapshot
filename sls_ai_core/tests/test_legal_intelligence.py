from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse

from sls_ai_core.legal_intelligence.knowledge import lexical_score
from sls_ai_core.models import AIKnowledgeChunk


class KnowledgeTests(SimpleTestCase):
    def test_lexical_score(self):
        self.assertGreater(
            lexical_score(
                "строк апеляційного оскарження",
                "апеляційне оскарження та процесуальний строк",
            ),
            0,
        )


class LegalWorkspaceTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_superuser(
            username="legal-ai-admin",
            email="legal-ai@example.com",
            password="test-pass",
        )
        self.client.force_login(self.user)

    def test_workspace_opens(self):
        response = self.client.get(
            reverse("sls_ai_core:sls_ai_legal:workspace")
        )
        self.assertEqual(response.status_code, 200)

    def test_case_search_api(self):
        response = self.client.get(
            reverse("sls_ai_core:sls_ai_legal:case_search")
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])

    def test_nested_namespace_contract(self):
        self.assertEqual(
            reverse("sls_ai_core:sls_ai_legal:workspace"),
            "/ai/legal/",
        )

    def test_knowledge_model(self):
        item = AIKnowledgeChunk.objects.create(
            title="Test",
            content="Test content",
            source_type="internal",
        )
        self.assertEqual(str(item), "Test")
