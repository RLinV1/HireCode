# AI connection, Ask, Edit, and Guide

With the default Codex connection, run `codex login` and choose ChatGPT in the official sign-in flow. The app checks that `codex login status` reports a ChatGPT account. Codex manages credentials and uses that account's available model and usage allowance.

Use **AI connection → Settings** to select OpenAI with an API key and model ID, or Ollama with an installed model ID. The installation default restores the server's configured provider. The browser keeps the override in memory for the current page. It sends the OpenAI key to the loopback service for the connection check and assistant requests. The service forwards it in the authorization header to the fixed OpenAI HTTPS endpoint. Ollama needs only a model ID and connects to loopback port 11434. The connection check verifies that the selected model is listed. [OpenAI model list](https://developers.openai.com/api/reference/resources/models/methods/list) · [Ollama compatibility](https://docs.ollama.com/api/openai-compatibility)

**Ask** sends the question, active path and current candidate-visible files in a structured prompt. The CLI runs `codex exec` with ephemeral sessions, read-only sandboxing, ignored user configuration, disabled shell tools, disabled plugins and disabled web search. The model is asked to cite one-based lines. The adapter drops citations outside the snapshot and emits an empty change list. Offline repository search remains available when signed out.

**Edit** sends the same context with instructions to propose complete replacements for existing files. The server adds each file's original content from the request as a precondition. The browser previews the proposal and checks that the original content still matches before applying changes. Discarding leaves the working copy intact. Test output comes from a separate user-initiated run.

**Guide** is selected by the workbench's Guide link. It requests a coaching question or hint from a reviewed list. The server maps the model's selected ID to reviewed copy, with a fallback for unknown IDs. Guide responses contain empty citations and changes, and the Guide view omits the walkthrough.

The HTTP adapters send coaching instructions in the system message and the question, snapshot, and past test output in a user message. The Codex CLI receives both sections in its existing structured prompt.

The candidate snapshot carries at most 160,000 UTF-8 bytes after JSON encoding. Each Codex invocation uses an empty temporary working directory containing the response schema and output file. Only candidate-visible workspace files are included in the snapshot. The Codex CLI adapter and HTTP adapter each allow two concurrent assistant requests and apply a 150-second request timeout.

The CLI must support `--ignore-user-config`, `--ephemeral`, and `--output-schema`. Current behavior was exercised with Codex CLI 0.171.0-alpha.13.2 and a ChatGPT login. [Official authentication guide](https://developers.openai.com/codex/auth) · [Non-interactive CLI guide](https://developers.openai.com/codex/noninteractive)
