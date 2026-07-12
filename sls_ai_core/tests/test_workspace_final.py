from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from sls_ai_core.models import AIProviderProfile


class FinalWorkspaceTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_superuser(
            username="final-ai-admin",
            email="final-ai@example.com",
            password="test-pass",
        )
        self.client.force_login(self.user)

    def test_workspace_route(self):
        response = self.client.get(reverse("sls_ai_core:workspace"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "AI Assistant")
        self.assertNotContains(response, "ID об’єкта")

    def test_context_search_route(self):
        response = self.client.get(
            reverse("sls_ai_core:api_context_search"),
            {"scope": "none", "q": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"], [])

    def test_external_provider_requires_confirmation(self):
        AIProviderProfile.objects.create(
            code="openai",
            title="OpenAI",
            provider_type="openai",
            model_name="test-model",
            enabled=True,
        )
        response = self.client.post(
            reverse("sls_ai_core:api_run"),
            data={
                "prompt": "test",
                "provider_code": "openai",
                "context_scope": "none",
                "context_object": None,
                "external_transfer_confirmed": False,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["code"],
            "external_transfer_not_confirmed",
        )
