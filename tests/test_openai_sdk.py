"""Offline compatibility checks for the exact OpenAI SDK pin."""
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from remetheon.ai_engine import AIEngine


class OpenAISDKTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import openai
            import httpx
        except ImportError:
            if os.environ.get("MATHOS_REQUIRE_OPENAI_SDK") == "1":
                raise
            raise unittest.SkipTest("Optional OpenAI SDK is not installed")
        cls.sdk = openai
        cls.httpx = httpx

    def test_installed_version_matches_exact_requirement(self):
        root = Path(__file__).resolve().parents[1]
        requirements = (root / "requirements.txt").read_text().splitlines()
        pins = [line for line in requirements if line.startswith("openai==")]
        self.assertEqual(len(pins), 1)
        self.assertEqual(importlib.metadata.version("openai"), pins[0].split("==")[1])

    def _client(self, answer, requests):
        def handler(request):
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/v1/responses")
            requests.append(json.loads(request.content))
            return self.httpx.Response(200, json={
                "id": "resp_offline", "object": "response",
                "created_at": 0, "status": "completed",
                "model": "offline-test-model",
                "output": [{
                    "id": "msg_offline", "type": "message",
                    "role": "assistant", "status": "completed",
                    "content": [{"type": "output_text", "text": answer,
                                 "annotations": []}],
                }],
                "parallel_tool_calls": False, "tool_choice": "none",
                "tools": [], "temperature": 1.0, "top_p": 1.0,
            })
        return self.sdk.OpenAI(
            api_key="offline-test-key", base_url="https://sdk-test.invalid/v1",
            max_retries=0,
            http_client=self.httpx.Client(transport=self.httpx.MockTransport(handler)),
        )

    def test_ai_engine_uses_responses_without_certifying(self):
        requests = []
        with self._client("  Test reasoning.  ", requests) as client:
            with patch.dict(os.environ, {"OPENAI_API_KEY": "offline-test-key"}):
                with patch("openai.OpenAI", return_value=client):
                    result = AIEngine(model="offline-test-model").solve("2+2")
        self.assertEqual(result["answer"], "Test reasoning.")
        self.assertEqual(result["verification_status"], "unverified")
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0]["model"], "offline-test-model")
        self.assertIn("2+2", requests[0]["input"])

    def test_gap_agent_keeps_bounded_advisory_request(self):
        root = Path(__file__).resolve().parents[1]
        with patch.object(sys, "path", [str(root / "tools"), *sys.path]):
            import mra_x_gap_agent as agent
        priority = list(agent.FAMILIES)
        requests = []
        with self._client(json.dumps({"priority": priority}), requests) as client:
            with patch("openai.OpenAI", return_value=client) as factory:
                result = agent.model_plan("offline-test-model")
        factory.assert_called_once_with(timeout=30, max_retries=0)
        self.assertEqual(result, priority)
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0]["max_output_tokens"], 1000)
        self.assertIs(requests[0]["store"], False)
        self.assertEqual(agent.priority_plan(result)[1], "accepted_advisory_priority")


if __name__ == "__main__":
    unittest.main()
