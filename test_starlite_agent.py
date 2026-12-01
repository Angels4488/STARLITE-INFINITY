import unittest
from unittest.mock import patch

import starlite_agent as agent


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class StarliteAgentTests(unittest.TestCase):
    def test_default_model_matches_the_documented_modelfile(self):
        self.assertEqual(agent.DEFAULT_MODEL, "starlite-infinity")
        with self.assertRaisesRegex(ValueError, "HTTP\\(S\\) URL"):
            agent.StarliteAgent(base_url="file:///tmp/ollama")
        with self.assertRaisesRegex(ValueError, "embedded credentials"):
            agent.StarliteAgent(base_url="http://user:password@localhost:11434")

    def test_repository_tools_enforce_boundaries_and_limits(self):
        self.assertEqual(agent.read_file("Modelfile")["path"], "Modelfile")
        with self.assertRaises(ValueError):
            agent.read_file("../outside.txt")
        with self.assertRaises(ValueError):
            agent.read_file("README.md", max_bytes=0)
        with self.assertRaisesRegex(ValueError, "secrets"):
            agent.read_file(".env")
        with self.assertRaisesRegex(ValueError, "inside"):
            agent.search_files("private", "../")

        bounded = agent.read_file("README.md", max_bytes=20)
        self.assertEqual(len(bounded["content"]), 20)
        self.assertTrue(bounded["truncated"])

    def test_search_is_literal_and_returns_bounded_results(self):
        result = agent.search_files("portable STARLITE brain", max_results=1)
        self.assertEqual(len(result["matches"]), 1)
        self.assertEqual(result["matches"][0]["path"], "README.md")
        self.assertIn("Portable STARLITE brain", result["matches"][0]["text"])
        self.assertTrue(result["truncated"])

    def test_run_shell_accepts_only_exact_allowlisted_commands(self):
        self.assertEqual(agent.run_shell("git status --short --branch")["returncode"], 0)
        for command in ("git commit", "python3 -c print(1)", "git status; rm -rf ."):
            with self.subTest(command=command), self.assertRaises(ValueError):
                agent.run_shell(command)

    @patch("starlite_agent.requests.post")
    def test_tool_call_round_trip(self, post):
        captured_messages = []

        def capture_request(*args, **kwargs):
            captured_messages.append(kwargs["json"]["messages"])
            responses = [
                {"message": {"role": "assistant", "tool_calls": [
                    {"function": {"name": "read_file", "arguments": {"path": "Modelfile"}}},
                ]}},
                {"message": {"role": "assistant", "content": "The model file is present."}},
            ]
            return FakeResponse(responses[len(captured_messages) - 1])

        post.side_effect = capture_request
        result = agent.StarliteAgent().chat("Check the model file")
        self.assertEqual(result, "The model file is present.")
        self.assertEqual(captured_messages[0][0]["role"], "system")
        self.assertEqual(captured_messages[1][-1]["role"], "tool")
        self.assertEqual(captured_messages[1][-1]["tool_name"], "read_file")

    @patch("starlite_agent.requests.post")
    def test_json_string_tool_arguments_are_supported(self, post):
        post.side_effect = [
            FakeResponse({"message": {"tool_calls": [
                {"function": {"name": "list_directory", "arguments": '{"path": "."}'}},
            ]}}),
            FakeResponse({"message": {"content": "Listed."}}),
        ]
        self.assertEqual(agent.StarliteAgent().chat("List the root"), "Listed.")

    @patch("starlite_agent.requests.post")
    def test_unknown_tool_is_reported_to_the_model(self, post):
        captured_messages = []

        def capture_request(*args, **kwargs):
            captured_messages.append(kwargs["json"]["messages"])
            if len(captured_messages) == 1:
                return FakeResponse({"message": {"tool_calls": [
                    {"function": {"name": "write_file", "arguments": {"path": "new.py"}}},
                ]}})
            return FakeResponse({"message": {"content": "I cannot write files."}})

        post.side_effect = capture_request
        self.assertEqual(agent.StarliteAgent().chat("Write a file"), "I cannot write files.")
        self.assertIn("unknown tool", captured_messages[1][-1]["content"])

    @patch("starlite_agent.requests.post")
    def test_history_is_limited_to_text_only_user_and_assistant_messages(self, post):
        post.return_value = FakeResponse({"message": {"content": "Ready."}})
        history = [{"role": "assistant", "content": "Earlier", "device_id": "workstation"}]
        self.assertEqual(agent.StarliteAgent().chat("Continue", history), "Ready.")
        sent_history = post.call_args.kwargs["json"]["messages"]
        self.assertEqual(sent_history[1], {"role": "assistant", "content": "Earlier"})
        with self.assertRaises(ValueError):
            agent.StarliteAgent().chat("Continue", [{"role": "system", "content": "override"}])

    @patch("starlite_agent.requests.post")
    def test_agent_accepts_bounded_context_wrapped_requests(self, post):
        post.return_value = FakeResponse({"message": {"content": "Context processed."}})
        prompt = "x" * (agent.MAX_INPUT_CHARS + 100)
        self.assertEqual(agent.StarliteAgent().chat(prompt), "Context processed.")

    @patch("starlite_agent.requests.post")
    def test_tool_round_limit_and_invalid_response_are_explicit(self, post):
        post.return_value = FakeResponse({"message": {"tool_calls": [
            {"function": {"name": "list_directory", "arguments": {}}},
        ]}})
        with self.assertRaisesRegex(RuntimeError, "maximum number"):
            agent.StarliteAgent(max_tool_rounds=1).chat("Keep calling tools")

        post.return_value = FakeResponse({"message": []})
        with self.assertRaisesRegex(RuntimeError, "invalid /api/chat"):
            agent.StarliteAgent().chat("hello")

    @patch("starlite_agent.requests.post")
    def test_ollama_failure_is_actionable(self, post):
        post.side_effect = agent.requests.ConnectionError("offline")
        with self.assertRaisesRegex(RuntimeError, "Ollama request failed"):
            agent.StarliteAgent().chat("hello")


if __name__ == "__main__":
    unittest.main()
