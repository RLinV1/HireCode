# Architecture

The application runs on the candidate's computer. A single Python process serves the browser workbench, reads the included exercise projects, stores imported revisions, and connects to the selected AI provider. Codex is the installation default. The workbench can override that selection with OpenAI or Ollama for the current page.

| Component | Owns | Boundary |
| --- | --- | --- |
| Browser workbench | Selected exercise, editor working copy, unsaved agent proposals, test status | Sends explicit snapshots to the service. Accepting an edit changes the browser copy. |
| Landing page | Interactive ticket preview, recorded demo, plans and account dialogs | Allows anonymous practice. Reads plan and billing availability from the local service. |
| Lab accounts | Sessions, account-owned checkpoints and subscription verification | SQLite stores records on this installation. Stripe hosts payment entry and subscription management. The server authorizes each checkpoint request. |
| HTTP service | Exercise catalog, import validation, immutable revision files, static assets | Listens on loopback. The API exposes candidate files from the starter tree. |
| Codex adapter | ChatGPT login status, structured model requests, citation and replacement validation | Runs a read-only CLI session in a disposable directory. The browser receives answers and proposed changes. |
| HTTP model adapter | Model discovery and structured chat-completions requests | Connects directly to the fixed OpenAI HTTPS endpoint or a loopback model service. Sends coaching instructions in the system role and candidate context in the user role. |
| Local runner | Runtime discovery and execution of the included exercises | Uses a temporary copy with local user permissions. Requires an explicit trust flag. |
| Exercise packer | Export from an existing repository | Reads only the candidate README, entry point and explicitly selected files. |

## An attempt

1. The browser loads the exercise metadata, starter README and source. It restores the browser draft, including its active file and walkthrough step. Guide mode leaves the walkthrough out.
2. An assistant request sends the current file map, active file, candidate question and latest test output. A page-level provider override accompanies the request when selected.
3. Ask can return a cited answer, and Edit can propose file replacements. The browser checks proposal preconditions before applying them. Guide maps the model's selection to a reviewed coaching question or hint.
4. A test run uses the submitted snapshot in a fresh directory. The native runner returns its exit status and diagnostic output. Editing after a run marks it stale.
5. An imported package is stored under a hash of its normalized JSON. Editing a local attempt preserves the original revision. Exported JSON travels between installations.

## Design decisions

The Python standard library and plain browser assets keep first launch independent of a package registry. Exercise projects use their own language toolchains. Ephemeral Codex requests keep account management in the official CLI. A fixed set of runners and an explicit execution flag make the trust decision visible to the developer.

This version targets one local developer. Hosted collaboration would require per-user identities and model sessions, server-side attempt storage, authorization on shared content, and isolated workers for community test execution.

## Component documents

- [Workbench and interaction design](workbench.md)
- [HTTP service and storage](service.md)
- [Account connection and Ask/Edit](agent.md)
- [Exercise contracts and walkthroughs](exercises.md)
- [Native test execution](runner.md)
- [Authoring and sharing](authoring.md)
- [Landing page and demo](landing.md)
- [Accounts, plans and checkout](accounts.md)
