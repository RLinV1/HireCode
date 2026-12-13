# Native test execution

Start with `python server.py --run-trusted` to execute your own edits to bundled projects. The default launch supports browsing, editing, the agent, previews and sharing. Use the trusted launch only on a personal machine where you trust the code you submit. A temporary directory is a clean build location. The child processes still have your operating-system user permissions.

| Runtime | Requirements | Command sequence |
| --- | --- | --- |
| Python | The Python running the service | `python -B -m unittest discover -s tests -v` |
| TypeScript | Node and TypeScript's `tsc` on PATH | `tsc -p tsconfig.json`, then `node --test` with the bundled test files |
| Spring Boot | A JDK and Maven on PATH | `mvn -B -ntp test` |

The service resolves a known exercise ID, validates the submitted text paths against the starter, and overlays the edits in a fresh directory. Runtime commands come from the server. A failing compilation stops the run. Each subprocess returns the tail of its combined stdout and stderr (up to 64 KiB). Two runs can execute concurrently. A process times out after 40 seconds, or 180 seconds for Maven. The child environment includes toolchain paths and basic operating-system settings.

The JVM project's first build may fetch Maven dependencies. A missing tool yields an unavailable status. A build or test failure yields a failed status with native output. Community packages have no host runner. Public tests serve as practice feedback and can be edited alongside the rest of the repo.
