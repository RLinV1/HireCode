# Use a local model

The workbench uses the ChatGPT-authenticated Codex CLI by default. Start Ollama on the same machine and load a model with structured-output support. In the workbench, open **AI connection → Settings**, select Ollama, enter the installed model ID, and choose **Use provider**. The connection check uses `http://127.0.0.1:11434/v1/models`. The override lasts for the current page.

To make Ollama or another loopback OpenAI-compatible service the installation default, set the server's environment. For example, with Ollama running, install a model such as `qwen3:8b` and start the workbench from PowerShell.

```powershell
ollama pull qwen3:8b
$env:REPO_LAB_PROVIDER = 'local'
$env:REPO_LAB_LOCAL_URL = 'http://127.0.0.1:11434/v1'
$env:REPO_LAB_LOCAL_MODEL = 'qwen3:8b'
python server.py
```

In a POSIX shell, set the variables for the server process.

```shell
REPO_LAB_PROVIDER=local REPO_LAB_LOCAL_URL=http://127.0.0.1:11434/v1 REPO_LAB_LOCAL_MODEL=qwen3:8b python server.py
```

Refresh the connection in the Assistant panel. The configured model identifier must match one returned by `GET /models`. The server submits non-streaming requests to `POST /chat/completions` with a JSON response schema. The endpoint must accept unauthenticated loopback HTTP requests and support this response format. [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility) · [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)

Ask, Edit, and Guide use the current working copy, active file, question, and latest test result if available. A separate system message carries the coaching instructions. The adapter connects directly to loopback, and the model service's retention and routing settings govern the context it receives.

To switch back, start the workbench with `REPO_LAB_PROVIDER=codex`.
