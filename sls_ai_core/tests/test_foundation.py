from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from sls_ai_core.context.builder import context_builder
from sls_ai_core.instructions.registry import instruction_registry
from sls_ai_core.models import AIRequest
from sls_ai_core.providers import provider_registry
from sls_ai_core.providers import mock_provider  # noqa: F401
from sls_ai_core.services.gateway import ai_gateway
from sls_ai_core.tools.registry import tool_registry


class FoundationRegistryTests(TestCase):
    def test_registries(self):
        instruction_registry.autodiscover_defaults()
        tool_registry.autodiscover_defaults()
        self.assertIn("mock", provider_registry.codes())
        self.assertGreaterEqual(len(instruction_registry.all()), 2)
        self.assertGreaterEqual(len(tool_registry.all()), 1)
        self.assertIn("case", context_builder.scopes())


class GatewayTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_superuser(
            username="ai-admin",
            email="ai@example.com",
            password="test-pass",
        )

    def test_mock_gateway_logs_request(self):
        response = ai_gateway.run(
            user=self.user,
            feature_code="foundation.test",
            instruction_code="foundation.echo",
            messages=[{"role": "user", "content": "Перевірка"}],
            context_scope="none",
        )
        self.assertEqual(response.request.status, AIRequest.STATUS_SUCCEEDED)
        self.assertEqual(response.provider, "mock")
        self.assertIn("Mock Provider", response.content)


class WorkspaceTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_superuser(
            username="workspace-admin",
            email="workspace@example.com",
            password="test-pass",
        )
        self.client.force_login(self.user)

    def test_workspace_opens(self):
        response = self.client.get(reverse("sls_ai_core:workspace"))
        self.assertEqual(response.status_code, 200)

    def test_health_api(self):
        response = self.client.get(reverse("sls_ai_core:api_health"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])

    def test_run_api(self):
        response = self.client.post(
            reverse("sls_ai_core:api_run"),
            data='{"prompt":"Тест","context_scope":"none"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
