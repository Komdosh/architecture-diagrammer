# Komdosh Architect

Give the main chat in Codex App a task with **fully autonomously implement** followed by an issue key or a description. The [development plugin](plugins/komdosh-architect) delegates planning, assigns independent changes, and asks a separate QA agent to check the integrated result. Use your normal ChatGPT sign-in. Agents share the plan's usage allowance.

## Install

```sh
codex plugin marketplace add https://github.com/Komdosh/komdosh-architect.git
codex plugin add komdosh-architect@komdosh-architect
```

For an existing Git marketplace, run `codex plugin marketplace upgrade komdosh-architect` and `codex plugin add komdosh-architect@komdosh-architect`. Open a fresh Codex chat in the target workspace.

The plugin packages the role instructions with the skill. It can delegate through built-in agents immediately. To expose the named agent types to other workflows in a trusted project, run the bundled installer from the installed plugin directory (in a source checkout, first run `cd plugins/komdosh-architect`). Use Python 3.11+ or Python 3.9–3.10 with `tomli` installed in its virtual environment. Rerun it after an upgrade. Add `--check` to detect missing or stale roles without writing. Open a new chat after installing or refreshing native roles. It writes regular TOML files, refreshes unmodified managed definitions and reports conflicts with local edits.

```sh
python3 skills/komdosh-orchestrate/scripts/install_roles.py /path/to/workspace
```

In workspaces upgraded from 2.2, the installer also refreshes the previously registered `komdosh-qa` and `komdosh-delivery` names as compatibility aliases for tester and deployer. New workspaces receive the current names.

## Use

```text
fully autonomously implement support for empty input in the CSV importer. Verify locally.
```

Explicit invocation works too. Use `$komdosh-architect:komdosh-orchestrate` for implementation and `$komdosh-architect:komdosh-design` for a design decision or read-only architecture review.

| Stage | Owner | Output the next stage consumes |
| --- | --- | --- |
| Investigate a bug when its trigger or owner is unclear | komdosh-investigator | Baseline, reproduction steps, expected and actual behavior, logs or remaining uncertainty |
| Plan | komdosh-planner | Criteria, sources, dependencies, write scopes and checks |
| Implement | komdosh-implementer, with a backend specialist available | Changes and checks for the assigned mobile, frontend, service or other domain |
| Test | komdosh-tester | Independent verdict per criterion, with the verified revision and evidence |
| Deploy when requested or covered by project policy | komdosh-deployer | Final revision, CI and release evidence returned to the tester |

For a single change with a known owner and check, the orchestrator can plan inline and assign one implementer. Use the dedicated planner for discovery or dependencies. Add `komdosh-reviewer` for a requested review or a concrete risk the planned tests leave open, such as an older client consuming a changed contract. An existing project review can cover that step. The tester gives the final verdict on every completed task.

The orchestrator chooses each subagent's model and reasoning effort from the options available in that Codex session. For example, it can assign a fast model at low effort to run a known regression check and a more capable model with deeper reasoning to investigate conflicting results across services. This works with your existing ChatGPT sign-in and requires no model configuration.

The orchestrator calls the investigator before planning when reproducing a bug would change the next decision. An existing reliable reproducer goes straight to the implementer and tester. For a change spanning a mobile app and a web client, two instances of the general implementer can work in parallel if they have separate write scopes and an agreed contract.

When the user or workspace requests review reporting, the reviewer posts the acceptance impact to the linked issue and the technical findings to each existing merge request. Reports name the reviewed revision and are updated after a re-review. A task with a single reporting destination uses that destination.

The tester sends a defect to its implementer and a missing requirement to the planner. Before the main chat reports completion, the tester verifies the final commit and the actual results of the required checks, including results collected after an early source review. The same completion rule applies to a local-only task. When delivery is authorized, the deployer returns its evidence to the tester. A changed revision goes back for verification of the affected checks. These transitions run in the active Codex thread.

## Run multiple tasks

Open one chat per issue. Each root claims its issue and uses a separate worktree per repository by default. If you request an existing checkout, the chat claims its physical path before switching branches and holds it through final verification. Other participating sessions can use different worktrees in parallel. Their branches can still have merge conflicts. Agents recheck the integration base and affected tests when landing changes. Shared devices, fixtures and deployment targets can require a short wait even when development is independent.

Configure a common local registry path in the umbrella AGENTS.md when using several repositories or clones. The [coordination guide](plugins/komdosh-architect/skills/komdosh-orchestrate/references/parallel-sessions.md) covers duplicate tasks, resource keys, inspecting active claims and resuming an interrupted chat. Coordination applies to sessions using that registry. Start fresh chats after upgrading; existing sessions need the same workflow before they can participate.

## Adapt to a workspace

The plugin owns agent roles, scheduling independent work, claim ownership, feedback and acceptance. A workspace supplies the task source, resource names, verification tools and authorized delivery route through its existing AGENTS.md. A small project can use a plain-text task and local QA with no tracker, CI or release environment.

In the project's AGENTS.md route direct `fully autonomously implement <task>` requests to `$komdosh-architect:komdosh-orchestrate` and explicitly request delegation. Link local issue sources, verification commands, approval rules and release procedures there. To extend the graph, specify when the stage runs, its owner, the evidence it produces and what happens on failure. For example, after candidate QA a release agent can wait for CI on the accepted SHA and return the deployed digest for live QA. Quoting the trigger in a setup or review request does not start a development run.

For a concrete example, a command-line tool might get its requirements from the prompt, use its test suite and an invocation on a sample file for QA, and publish packages only on an explicit release request. A multi-repository workspace can link a separate local policy from AGENTS.md for its task tracker, shared registry, acceptance environment and promotion rules. Both use the same installed plugin.

## Upgrade from 1.x

The former architecture entrypoint is now `$komdosh-architect:komdosh-design`. Replace old prompts pointing to the `architecture` skill. Architecture references remain available during planning. Acceptance and delivery are now stages with accountable agents. Once the plugin is active, remove any superseded project-local orchestration skill and planner/QA definitions from that project.

## Validate changes

The repository validator uses Python 3.11+ and PyYAML to parse the same metadata shipped to Codex. From the repository root, run the checks in a temporary virtual environment.

```sh
validation_env="$(mktemp -d)"
python3 -m venv "$validation_env"
"$validation_env/bin/python" -m pip install 'PyYAML>=6,<7'
"$validation_env/bin/python" scripts/validate_marketplace.py
"$validation_env/bin/python" -B -m unittest discover -s tests
git diff --check
```

Exercise the installed workflow from a fresh workspace using a disposable task, and verify an observable result independently of the workers. Roles and their routing are in [the orchestrator](plugins/komdosh-architect/skills/komdosh-orchestrate/SKILL.md).
