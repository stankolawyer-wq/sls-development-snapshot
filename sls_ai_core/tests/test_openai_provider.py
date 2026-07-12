import os
from unittest.mock import patch

from django.test import SimpleTestCase

from sls_ai_core.providers.openai_provider import (
    OpenAIResponsesProvider,
    _extract_output_text,
)


class OpenAIProviderTests(SimpleTestCase):
    def test_extract_output_text(self):
        payload = {
            "output": [{
                "type": "message",
                "content": [{
                    "type": "output_text",
                    "text": "Відповідь",
                }],
            }],
        }
        self.assertEqual(
            _extract_output_text(payload),
            "Відповідь",
        )

    @patch.dict(os.environ, {}, clear=True)
    def test_health_without_key_and_model(self):
        provider = OpenAIResponsesProvider(model_name="")
        health = provider.health()
        self.assertFalse(health["ok"])
        self.assertFalse(health["key_configured"])
