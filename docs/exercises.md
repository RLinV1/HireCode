# Native exercises and verification

Each exercise is a small existing application with a candidate README, public tests and an intentional ticket gap. The library includes a bug fix, a security review and a feature for each stack, plus three exercises available to signed-in users. `exercise.json` supplies the ticket and guided walkthrough. The workbench loads files from `starter/`. The reference files in `solution/` mirror the paths they change. Validate a reference by overlaying its files onto a fresh scratch copy of the starter.

| Exercise | Difficulty | Access | Public starter result | Reference result |
| --- | --- | --- | --- | --- |
| `python-checkout` | Easy | Public | 1 of 4 fails at the shipping threshold | 4 pass |
| `python-directory` | Medium | Public | 3 of 5 fail on the opt-in public export | 5 pass |
| `python-inventory` | Medium | Public | 3 of 5 fail on per-SKU availability totals | 5 pass |
| `python-transfers` | Hard | Sign-in | 2 failures and 1 error of 6 | 6 pass |
| `typescript-queue` | Easy | Public | 2 of 4 fail on arrival order within a priority | 4 pass |
| `typescript-logging` | Medium | Public | 2 of 3 fail on the approved log fields | 3 pass |
| `typescript-usage` | Hard | Public | 2 of 4 fail on aggregation and duplicate readings | 4 pass |
| `typescript-search` | Medium | Sign-in | 2 of 6 fail | 6 pass |
| `java-bookings` | Easy | Public | 1 of 4 fails on adjacent bookings | 4 pass |
| `java-members` | Hard | Public | 1 of 2 fails on the public response schema | 2 pass |
| `java-tickets` | Medium | Public | 2 of 5 fail on status filtering and validation | 5 pass |
| `java-delivery` | Medium | Sign-in | 3 of 10 fail when the estimate crosses a weekend | 10 pass |

The 12 reference suites cover 58 checks in total.

The [native runner guide](runner.md) lists the toolchains and commands for running bundled exercises in the workbench. The candidate READMEs give the equivalent terminal commands. TypeScript uses Node 20+ and TypeScript 5.7.3. The Java exercises use JDK 17+, Maven 3.9+ and Spring Boot with JUnit and MockMvc.

Ranks describe the relative complexity of each ticket. Imported exercises without a supplied rank are Unranked.

The browser suite verifies that every language and task-type pair opens the matching repository and guided walkthrough. The Python service tests verify that every bundled exercise has a runner, a valid entry, a README and a reference that changes starter files.
