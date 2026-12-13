# Security review

HireCode is a single-user application that listens on loopback. The HTTP service accepts only its own Host and Origin values and rejects requests marked cross-site. Processes running under the local account can still call the service directly.

Lab accounts identify owners of saved checkpoints on an installation. The configured runner and default model connection belong to the workstation. An OpenAI or Ollama override applies to the current workbench page.

| Boundary | Check |
| --- | --- |
| Import | The server limits request size and text files, validates relative paths, and hashes normalized revisions. Tests verify stable IDs for identical content, integrity errors for damaged revisions, and continued access to the catalog. |
| Native runner | Tests verify that host execution requires opt-in, unrecognized paths are rejected, and imported exercises cannot request execution. Bundled candidate edits, including tests and build files, run under the local account. The temporary build directory and environment allowlist reduce incidental exposure. A trusted run can still access local files and the network with the user's permissions. |
| Assistant | Offline checks verify the context limit, Ask read-only behavior, Edit path and size validation, citation bounds, and sanitized errors. Codex runs in an ephemeral read-only session with agent tools disabled. The HTTP adapter uses fixed endpoints for OpenAI and Ollama overrides, rejects redirects, and keeps repository context separate from the system message. |
| Guide | The server returns reviewed coaching text selected by ID, with a fallback for unknown IDs. The Guide response excludes citations and changes, and the Guide exercise response omits walkthrough steps. |
| Browser | Imported files and assistant messages are rendered as text. Applying a proposal requires review and checks the original content against the current working copy. The OpenAI key lives in page memory and is sent only on the requests that use the override. The server uses the key in the upstream authorization header and omits it from connection results and provider errors. |
| Exercise catalog | Everyone with access to the installation can find a published revision. Search results render imported titles and descriptions as text. A browser regression test checks that an imported title containing angle brackets appears literally and opens the correct revision. |

Run the offline checks with `python -B -m unittest -v`. The local-provider suite uses a fixture HTTP server and verifies the request/response contract without loading a model. Runner output and candidate files included in an assistant request can contain sensitive information. The selected ChatGPT account or model service receives this context. The workbench is designed for a personal workstation with trusted bundled exercises.
