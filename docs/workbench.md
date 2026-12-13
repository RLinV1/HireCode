# Workbench

The landing page at `/` links to the editor at `/workbench`. Existing `/?exercise=…` revision links still open the editor. Browser-local progress includes working files, test results, the active file and the full walkthrough position. It is scoped to the exercise and the signed-in account or guest profile. Pro members can save one checkpoint per exercise on the installation and restore it after signing in from another browser. Restore asks before replacing the current attempt, and detects edits made while loading.

The browser frontend is a no-build, same-origin HTML/CSS/JavaScript app served from `web/`. It never executes repository code in the browser or fabricates test results. The server supplies exercises, real runner output, and assistant replies.

## Practice

Open the exercise library at `/exercises` to search bundled tickets and imported examples. Filter by language, task type or difficulty. Click an available ticket to choose **Guide only** or **Ask & Edit** before opening the editor. The inventory transfer, product search and delivery estimate tickets require sign-in on either plan. After opening a ticket, **Browse exercises** takes you back to that selection, including any search terms. **Share revision** copies a direct link to the ticket.

The entry file opens in the editor. **Read ticket** displays the candidate README. File paths and line numbers in assistant citations open the current working copy at that line. On small screens, Files, Code, Assistant, and Results expose the same workspace.

Edits save in browser local storage independently for each exercise. The original files remain the reset baseline. Test output records the exact file snapshot sent to the runner, and becomes **Stale · files changed** when the current files differ. A disabled runner has no configured runtime; connection errors and missing runtimes remain visible as unavailable, never passed.

In **Ask & Edit**, **Guided demo** displays the author's ordered reasoning and leaves the working copy intact. **Guide only** offers one reviewed coaching question at a time and hides the walkthrough and edit proposals. Both modes use the same browser-local attempt. Candidates control all edits and verification.

## AI connection and edit review

The assistant checks the installation's default provider. For Codex, run `codex login` in the server environment, then choose Refresh. The provider settings also support OpenAI with a model and API key or local Ollama with an installed model tag. The OpenAI API key stays in page memory until you leave or reload.

In **Ask & Edit**, the **Assistant mode** selector chooses **Ask — investigate without changes** or **Edit — propose changes for review**. Ask posts to `/ask`; Edit posts to `/edit`. Both include current files, the current path, and the latest test status, final 6,000 output characters, and stale flag. When disconnected, the server may supply clearly labeled local repository search. Proposed changes show every file's actual before and after text. Apply checks every `before` against the current working copy before changing any file. A stale proposal is rejected as a whole and preserves candidate edits. Discard removes the proposal without changing files. Apply makes results stale and requires another test run.

The Python exercise opens by default unless a revision link selects another exercise. Each exercise load receives a generation identifier: late load, test, and assistant responses from an earlier selection cannot replace the current workspace or alter its busy state. Missing runtime diagnostics from `runnerUnavailableReason` appear in test output and the Run tests tooltip.

## Import, download, and share

**Download JSON** exports the ticket, README, walkthrough, and current files as an exercise package. **Import exercise** accepts a JSON package under 2 MB, validates text files and relative paths, and shows the title, file list, and candidate README before upload. The server is responsible for authoritative validation and execution isolation.

**Create revision link** sends the reviewed package to `POST /api/exercises`. Anyone who can access the installation can discover the revision in the exercise catalog and open its ticket and uploaded files. The revision link opens the same revision directly. The interface explains this visibility before upload. Only publish packages you have permission to redistribute, without secrets or private data. **Share revision** copies `?exercise=ID`, which identifies the server's starter revision. To share browser-local edits, download and import them as a new revision.

## Integration

The app uses `/api/exercises`, `/api/exercises/{id}`, `/test`, `/ask`, `/edit`, `/api/agent`, and `/api/agent/check`. API failures are shown in context. Server-supplied file contents, assistant text, paths, and README render as text, preventing content from becoming HTML. No CDN, external font, frontend build, or package installation is needed.

Test states have explicit text labels. Focus is visible, and the editor accepts Tab indentation. The README viewer renders source text.

# Workbench design

HireCode opens in dark mode with a compact toolbar and a link to the searchable exercise library. On desktop, the source editor occupies the center column, the repository tree sits to its left, and the assistant sits to its right. Test output scrolls in a dock below the editor. Indigo identifies the active file, the selected mode and the Run tests action. The catalog and workbench share the HireCode wordmark and theme preference.

Shared CSS variables define the two palettes. Light mode is optional and saved in browser storage when available. Source uses 13 px monospace with a 21.6 px line height to stay aligned with the existing citation navigation. Controls and supporting text use at least 12 px. At 800 px and below, the existing Files, Code, Assistant, and Results tabs show one panel at a time. Long file paths can wrap in the tree, while long source lines scroll within the editor.

The AI connection heading stays generic. Connection status comes from the default provider or the settings connection check. The existing Refresh control remains available.
