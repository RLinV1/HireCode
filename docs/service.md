# Local service

Run `python server.py --port 8765` from the project directory and open http://127.0.0.1:8765. The server only binds IPv4 loopback (`127.0.0.1` or `localhost`). Add `--run-trusted` to opt into the bundled Python, TypeScript, and Java runners; this sets `REPO_LAB_RUN_TRUSTED=1`. Test execution is delegated to `runner.py`, including its allowlist and runtime availability checks.

The JSON API exposes:

- `GET /api/exercises` returns exercise cards with `difficulty` and a session-specific `locked` boolean.
- `GET /api/exercises/{id}` returns metadata, README, current starter files, entry, walkthrough, and runner availability. Add `?mode=guide` to omit the walkthrough steps.
- `POST /api/exercises`: import `{title, language, summary, kind, readme, files, entry, steps, difficulty}`. Files are a map of relative POSIX paths to text. Steps contain `title` and `body`. Optional difficulty accepts Easy, Medium, Hard, or Unranked. Returns `{id}`.
- `POST /api/exercises/{id}/test`: submit `{files}`; returns `{status, output}`.
- `GET /api/agent` reports the service-configured AI provider connection state.
- `POST /api/agent/check` accepts `{provider, model, apiKey}` to check an OpenAI or Ollama connection. Only OpenAI requires an API key.
- `POST /api/exercises/{id}/ask` or `/edit` accepts `{question, files, activeFile, lastTest, settings, guideOnly}`. The last three fields are optional. Supply `settings` in the same shape as the check body to use OpenAI or Ollama for that request. Without settings the request uses the service-configured provider. A disconnected provider returns keyword search matches for Ask and connection instructions for Edit. Edit proposals contain changes for client review.
- With `guideOnly: true`, Ask returns one reviewed coaching question with empty citations and changes. Guide uses a reviewed fallback question when the provider is unavailable. Edit requests with this flag return HTTP 400.

The detail, test, ask, and edit routes for `python-transfers`, `typescript-search`, and `java-delivery` require a signed-in account on any plan. The catalog can show their titles to guests.

Requests require `Content-Type: application/json` and a Content-Length of at most 2 MiB. Imports allow up to 200 files, 256 KiB per file, and 2 MiB total text. Paths reject absolute paths, traversal, backslashes, empty segments, control characters, and colon syntax. Titles, questions, metadata, and walkthroughs are bounded too.

## Trust and persistence

Imported exercises are immutable JSON snapshots stored under `.lab-data/` by default. Override with `LAB_DATA_DIR`. The content hash forms the ID and is verified when loading. Include `.lab-data/` in gitignore. Imports are never executed on the host, even if they claim to be a bundled exercise. Browser edits remain in the client until explicitly submitted; API calls do not modify bundled starters.

Bundled metadata lives at `exercises/{id}/exercise.json`, with candidate files under `starter/`. Its README defaults to `starter/README.md`. Bundled directories and the runner are trusted application assets. Do not replace them with unreviewed downloaded code. This local development server is not a multi-user hosting service or a security sandbox for arbitrary repositories.

Host and Origin checks reject foreign browser origins and DNS rebinding hostnames; no cross-origin permissions are emitted. The service accepts same-origin requests and local command-line clients. Other applications and users on this machine are within the local trust boundary. Keep the service loopback-only and stop it when finished.

Search uses submitted candidate files and returns at most eight ranked citations. The connected AI provider receives the candidate working copy. An OpenAI API key supplied in request settings is used for authorization to OpenAI and is excluded from prompts, logs, and server persistence.
