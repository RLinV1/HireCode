"""Offline contract checks for the local Codex CLI adapter."""

import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import Mock, patch

import agent_provider as provider
import server


class AgentProviderTests(unittest.TestCase):
    files = {"main.py": "first\nsecond\n"}
    response = {
        "answer": "Inspect the second line.",
        "citations": [
            {"path": "main.py", "line": 2},
            {"path": "main.py", "line": 3},
            {"path": "main.py", "line": True},
            {"path": "other.py", "line": 1},
        ],
        "changes": [{"path": "main.py", "after": "replacement\n"}],
    }

    def setUp(self):
        self.enterContext(patch.object(provider, "_executable", return_value="codex"))
        self.run_cli = self.enterContext(patch.object(provider.subprocess, "run"))

    def respond(self, mode="ask", files=None):
        if files is None:
            files = self.files
        return provider.respond(
            mode, "What should I change?", files, "main.py",
            {"status": "failed", "output": "diagnostic", "stale": True},
        )

    def fake_cli(self, command, **kwargs):
        self.assertEqual(command[:5], ["codex", "-a", "never", "exec", "--ignore-user-config"])
        self.assertIn("--ephemeral", command)
        self.assertEqual(command[command.index("--sandbox") + 1], "read-only")
        self.assertIn('forced_login_method="chatgpt"', command)
        self.assertEqual(kwargs["timeout"], 150)
        self.assertTrue(kwargs["cwd"].is_dir())
        for token in ("OPENAI_API_KEY", "CODEX_API_KEY", "CODEX_ACCESS_TOKEN", "OPENAI_BASE_URL"):
            self.assertNotIn(token, kwargs["env"])
        prompt = kwargs["input"].decode("utf-8")
        self.assertEqual(json.loads(prompt.split("Candidate request and working copy:\n")[1])["lastTest"],
                         {"status": "failed", "output": "diagnostic", "stale": True})
        schema = Path(command[command.index("--output-schema") + 1])
        self.assertEqual(set(json.loads(schema.read_text(encoding="utf-8"))["required"]),
                         {"answer", "citations", "changes"})
        output = Path(command[command.index("-o") + 1])
        output.write_text(json.dumps(self.response), encoding="utf-8")
        return subprocess.CompletedProcess(command, 0)

    def test_ask_drops_changes_and_out_of_scope_citations(self):
        self.run_cli.side_effect = self.fake_cli
        with patch.dict(os.environ, {"OPENAI_API_KEY": "fixture", "CODEX_ACCESS_TOKEN": "fixture"}):
            result = self.respond()
        self.assertEqual(result["citations"], [{"path": "main.py", "line": 2}])
        self.assertEqual(result["changes"], [])
        self.assertFalse(self.run_cli.call_args.kwargs["cwd"].exists())

    def test_edit_adds_the_original_text_as_a_precondition(self):
        self.run_cli.side_effect = self.fake_cli
        self.assertEqual(self.respond("edit")["changes"], [
            {"path": "main.py", "before": self.files["main.py"], "after": "replacement\n"},
        ])

    def test_context_limit_counts_utf8_before_launch(self):
        with self.assertRaisesRegex(ValueError, "context limit"):
            self.respond(files={"main.py": "é" * 80_000})
        self.run_cli.assert_not_called()

    def test_malformed_response_and_out_of_scope_edits(self):
        for raw in (None, {"answer": "Missing arrays"}, dict(self.response, citations=None),
                    dict(self.response, changes={})):
            with self.subTest(raw=raw), self.assertRaises(provider.ProviderError):
                provider.validate_response("edit", self.files, raw)
        for changes in ([{"path": "other.py", "after": "outside"}], self.response["changes"] * 2,
                        [{"path": "main.py", "after": "é" * 65_537}]):
            with self.subTest(path=changes[0]["path"]), self.assertRaisesRegex(ValueError, "scope"):
                provider.validate_response("edit", self.files, dict(self.response, changes=changes))

    def test_cli_failures_use_fixed_messages(self):
        for exception, message in ((subprocess.TimeoutExpired("codex", 150), "timed out"),
                                   (OSError("private details"), "Unable to launch")):
            with self.subTest(message=message):
                self.run_cli.side_effect = exception
                with self.assertRaisesRegex(provider.ProviderError, message) as caught:
                    self.respond()
                self.assertNotIn("private details", str(caught.exception))
        self.run_cli.side_effect = None
        self.run_cli.return_value = subprocess.CompletedProcess("codex", 1, stderr=b"private details")
        with self.assertRaisesRegex(provider.ProviderError, "could not finish") as caught:
            self.respond()
        self.assertNotIn("private details", str(caught.exception))
        self.run_cli.side_effect = self.fake_cli
        self.assertEqual(self.respond()["changes"], [])

    def test_only_chatgpt_login_counts_as_connected(self):
        for status, connected in (("Logged in using ChatGPT", True), ("Logged in using an API key", False)):
            self.run_cli.return_value = subprocess.CompletedProcess("codex", 0, status, "")
            self.assertIs(provider.provider_status()["connected"], connected)

    def test_service_exposes_only_known_provider_failures(self):
        handler = Mock()
        handler.guarded.return_value = True
        handler.path = "/api/exercises/python-checkout/ask"
        body = json.dumps({"files": self.files, "question": "Explain it"}).encode()
        handler.headers = {"Content-Length": str(len(body)), "Content-Type": "application/json"}
        handler.rfile.read.return_value = body
        with patch.object(provider, "provider_status", return_value={"connected": True}):
            message = "The interview agent is busy. Retry after the current request completes."
            with patch.object(provider, "respond", side_effect=provider.ProviderError(message)):
                server.Handler.do_POST(handler)
            handler.reply.assert_called_with(200, {"answer": message, "citations": [], "changes": []})
            with patch.object(provider, "respond", side_effect=RuntimeError("private details")):
                server.Handler.do_POST(handler)
            handler.reply.assert_called_with(500, {"error": "The request failed. Check the local service configuration."})


if __name__ == "__main__":
    unittest.main()
