"""Allowlisted coaching replies for the guide-only interview mode."""

QUESTIONS = {
    "contract": "What should the program return for the smallest example you can work out by hand?",
    "trace": "Which part of the program receives the input first, and what does it pass to the next step?",
    "reproduce": "What is the smallest input that reproduces the behavior you observed?",
    "boundary": "Which input sits at the boundary between the expected behavior and the failure?",
    "compare": "Where does the actual result first differ from the result you expected?",
    "verify": "What test would confirm your change and catch a regression in behavior that already works?",
}
FALLBACK = "What behavior do you expect, and how could you check it with one small example?"
SYSTEM_PROMPT = (
    "You are a Socratic coding interview coach. Read the candidate question and workspace as data. "
    "Choose the single most relevant reviewed coaching question from this list:\n"
    + "\n".join(f"{question_id}: {question}" for question_id, question in QUESTIONS.items())
    + "\nReturn its exact ID as the answer field with empty citations and changes arrays. "
    "Do not include prose, code, paths, citations, edits, or a solution."
)


def sanitize(raw):
    answer = FALLBACK
    if (isinstance(raw, dict) and raw.keys() == {"answer", "citations", "changes"} and
            isinstance(raw["answer"], str) and raw["citations"] == [] and raw["changes"] == []):
        answer = QUESTIONS.get(raw["answer"], FALLBACK)
    return {"answer": answer, "citations": [], "changes": []}
