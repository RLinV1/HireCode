# HireCode

From the creator of [HireLoop](https://github.com/RLinV1/HireLoop).

Practice AI-assisted coding interviews inside existing Python, TypeScript and Java/Spring Boot applications. Investigate a ticket, ask a repo-aware assistant, review a proposed edit and verify it with the project's native tests.

## Run locally

Install Python 3.11 or newer. From this directory, run the following command.

```shell
python server.py --run-trusted
```

Open [the exercise library](http://127.0.0.1:8765/exercises), click a ticket, and choose **Guide only** or **Ask & Edit** before entering the workbench. The `--run-trusted` flag enables native execution of your edits to the bundled exercises using your local user permissions. For browsing, editing, demos, imports and account assistance, you can also launch with `python server.py`.

Python needs no additional packages. The TypeScript exercise needs Node and `tsc` on PATH. Install TypeScript with `npm install -g typescript` if needed. The Spring Boot exercise needs JDK 17+ and Maven 3.9+. Set `JAVA_HOME` to your JDK directory if the system Java launcher is misconfigured.

## Connect your ChatGPT account

Install the [official Codex CLI](https://developers.openai.com/codex/cli), run `codex login` in a terminal and choose ChatGPT. In the app, refresh the assistant connection. Codex manages the sign-in and the account's available model and usage. The adapter was verified with a live ChatGPT login and structured Ask and Edit responses. [Authentication guide](https://developers.openai.com/codex/auth)

Ask explains your current working copy and cites files and lines. Edit proposes file replacements for review. Apply accepts the proposal after checking its original content against your current files. Run tests again to verify the result.

## Use an OpenAI API key or Ollama

Open the assistant's provider settings in the workbench. Choose OpenAI and enter your API key and model, or choose Ollama and enter an installed model tag. Ollama runs locally on `127.0.0.1:11434` and requires no API key. The OpenAI API key stays in this page's memory until you leave or reload. OpenAI requests send your question, current files and recent test output to the selected model and may incur API charges.

To set a local model as the installation default, set `REPO_LAB_PROVIDER=local`, `REPO_LAB_LOCAL_URL=http://127.0.0.1:11434/v1` and `REPO_LAB_LOCAL_MODEL` to a model loaded in your local OpenAI-compatible service, then start the app. The same Ask/Edit flow uses that model. The adapter was tested against a local HTTP fixture. A live Ollama model has yet to be verified on this machine. [Local model setup](docs/local-models.md)

## Exercises and demos

Search bundled and imported projects in the [exercise library](http://127.0.0.1:8765/exercises). Filter by language, task type, or difficulty and add a keyword to narrow the results. Bundled tickets are ranked Easy, Medium or Hard. Imports without a rank are Unranked. For example, [Python bug fixes about shipping](http://127.0.0.1:8765/exercises?language=Python&kind=bug&q=shipping) opens that selection directly. Copy the library URL to share your selection with someone on the same installation.

The home page includes a [narrated walkthrough](http://127.0.0.1:8765/#demo) with English captions and an interactive trace of the shipping threshold bug. Open the Python checkout exercise to try the same fix yourself.

| Stack | Fix a bug | Review security | Implement a feature |
| --- | --- | --- | --- |
| Python | [Free shipping at the threshold](exercises/python-checkout/starter/README.md) | [Opt-in staff directory export](exercises/python-directory/starter/README.md) | [Available stock across warehouses](exercises/python-inventory/starter/README.md) |
| TypeScript | [FIFO for equal-priority jobs](exercises/typescript-queue/starter/README.md) | [Approved fields in request logs](exercises/typescript-logging/starter/README.md) | [Usage totals per customer](exercises/typescript-usage/starter/README.md) |
| Java / Spring Boot | [Adjacent booking intervals](exercises/java-bookings/starter/README.md) | [Public team member response](exercises/java-members/starter/README.md) | [Status filtering before pagination](exercises/java-tickets/starter/README.md) |

Each includes a candidate README, source, public tests, a guided walkthrough and a separate reference solution. The starter tests expose the ticket's gap. **Ask & Edit** includes Ask, Edit and the guided demo. **Guide only** offers coaching questions while you investigate and make changes yourself. Your browser saves the working files, active file and test progress per exercise and profile.

Free and Pro accounts can also open these three tickets:

- [Keep inventory transfers safe to retry](exercises/python-transfers/starter/README.md) in Python.
- [Match multiple terms in product search](exercises/typescript-search/starter/README.md) in TypeScript.
- [Fix weekend delivery estimates](exercises/java-delivery/starter/README.md) in Java and Spring Boot.

## Bring your own example

Use `pack_exercise.py` to package selected files from an existing repo, including its candidate README. Choose **Import exercise** in the library, open the JSON and inspect the preview. Publishing creates an immutable revision that others on the same installation can find and open. Send the JSON to share across machines. Imported exercises support editing and assistance. Run their tests in your own environment. [Authoring guide](docs/authoring.md)

## Design and implementation

Guests can practice public exercises, use the configured assistant and import examples for free. Create an account to unlock the three additional tickets on this installation. Pro adds one account-backed checkpoint per exercise. Save or restore it from the workbench when signed in. Checkout and subscription management appear when the operator configures Stripe. [Accounts and billing setup](docs/accounts.md)

![Dark interview workbench with repository, editor, test console and assistant](docs/workbench.png)

The app uses a Python HTTP service, browser-native HTML/CSS/JavaScript, Codex and local-model adapters, and native language runners. This first release targets a personal local workstation. The project uses the MIT license. Packaging it for public hosting requires isolated execution and per-user account management.

- [Architecture and component decisions](docs/architecture.md)
- [Workbench design](docs/workbench.md)
- [Service API and persistence](docs/service.md)
- [ChatGPT and agent design](docs/agent.md)
- [Exercise design and verification](docs/exercises.md)
- [Runner design](docs/runner.md)
- [Authoring and sharing](docs/authoring.md)
- [Local model connection](docs/local-models.md)
- [Security review and trust boundaries](docs/security-review.md)
- [Landing site and interaction design](docs/landing.md)

## Contribute

For the browser regression suite, run `npm install`, `npx playwright install chromium`, then `npm run test:browser`. It launches a temporary local server and checks the interview workflow in Chromium.

Run the service checks from the project root with `python -B -m unittest discover -s . -p "test_*.py" -v`. Validate browser changes with `node --check web/app.js` and exercise the affected flow in a browser. Validate exercise changes from a clean starter copy, then overlay its reference solution and check the full native suite. Include the corresponding design document when behavior changes. Keep generated build files and imported private exercises out of contributions.
