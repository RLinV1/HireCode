"""Guide replies expose only reviewed coaching questions."""

import unittest

from guide import FALLBACK, QUESTIONS, SYSTEM_PROMPT, sanitize


class GuideTests(unittest.TestCase):
    def test_each_exact_id_selects_one_reviewed_question(self):
        for question_id, question in QUESTIONS.items():
            with self.subTest(question_id=question_id):
                self.assertIn(question_id + ":", SYSTEM_PROMPT)
                self.assertEqual(
                    sanitize({"answer": question_id, "citations": [], "changes": []}),
                    {"answer": question, "citations": [], "changes": []},
                )

    def test_extra_or_unreviewed_content_falls_back(self):
        for raw in (
            None,
            {"answer": "trace followed by the solution", "citations": [], "changes": []},
            {"answer": "trace", "citations": [{"path": "secret.md", "line": 1}], "changes": []},
            {"answer": "trace", "citations": [], "changes": [{"path": "main.py", "after": "solution"}]},
            {"answer": "trace", "citations": [], "changes": [], "extra": "solution"},
            {"answer": ["trace"], "citations": [], "changes": []},
        ):
            with self.subTest(raw=raw):
                self.assertEqual(sanitize(raw), {"answer": FALLBACK, "citations": [], "changes": []})
