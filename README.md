# Komdosh Architect

Give the main chat in Codex App a task with **fully autonomously implement** followed by an issue key or a description. The [development plugin](plugins/komdosh-architect) delegates planning, assigns independent changes, and asks a separate QA agent to check the integrated result. Use your normal ChatGPT sign-in. Agents share the plan's usage allowance.

## Install

```sh
codex plugin marketplace add https://github.com/Komdosh/komdosh-architect.git
codex plugin add komdosh-architect@komdosh-architect
```

For an existing Git marketplace, run `codex plugin marketplace upgrade komdosh-architect` and `codex plugin add komdosh-architect@komdosh-architect`. Open a fresh Codex chat in the target workspace.

The plugin packages the role instructions with the skill. It can delegate through built-in agents immediately. To expose the named agent types to other workflows in a trusted project, run the bundled installer from the installed plugin (or use the same path under the plugin in this checkout). Rerun it after an upgrade. Add `--check` to detect missing or stale roles without writing. Open a new chat after installing or refreshing native roles. It writes regular TOML files, refreshes unmodified managed definitions and reports conflicts with local edits.

```sh
python3 skills/komdosh-orchestrate/scripts/install_roles.py /path/to/workspace
```

## Use

```text
fully autonomously implement support for empty input in the CSV importer. Verify locally.
```

Explicit invocation works too. Use `$komdosh-architect:komdosh-orchestrate` for implementation and `$komdosh-architect:komdosh-design` for a design decision or read-only architecture review.

| Stage | Owner | Output the next stage consumes |
| --- | --- | --- |
| Plan | komdosh-planner | Criteria, sources, dependencies, write scopes and checks |
| Implement | komdosh-implementer or komdosh-backend-implementer | Integrated changes and candidate revisions |
| Accept | komdosh-qa | Evidence by criterion, failed scenarios and pending live checks |
| Deliver when requested or covered by project policy | komdosh-delivery | Verified revisions, CI and release evidence for final QA |

QA sends a defect to its implementing owner and a missing requirement back to planning. A changed revision invalidates affected checks. The main chat reports completion after the required evidence exists. These transitions are instructions executed by Codex in the active thread. For a resumed run the orchestrator reconciles current state before retrying an external action.

## Run multiple tasks

Open one chat per issue and give each the same implementation command with a different issue key. Each root claims its issue and develops in its own worktree per repository. Two tasks may change the same repository at once. Their branches can still have merge conflicts. Agents recheck the integration base and affected tests when landing changes. Shared devices, fixtures and deployment targets can require a short wait even when development is independent.

Configure a common local registry path in the umbrella AGENTS.md when using several repositories or clones. The [coordination guide](plugins/komdosh-architect/skills/komdosh-orchestrate/references/parallel-sessions.md) covers duplicate tasks, resource keys, inspecting active claims and resuming an interrupted chat. Coordination applies to sessions using that registry. Start fresh chats after upgrading; existing sessions need the same workflow before they can participate.

## Adapt to a workspace

The plugin owns agent roles, scheduling independent work, claim ownership, feedback and acceptance. A workspace supplies the task source, resource names, verification tools and authorized delivery route through its existing AGENTS.md. A small project can use a plain-text task and local QA with no tracker, CI or release environment.

In the project's AGENTS.md route direct `fully autonomously implement <task>` requests to `$komdosh-architect:komdosh-orchestrate` and explicitly request delegation. Link local issue sources, verification commands, approval rules and release procedures there. To extend the graph, specify when the stage runs, its owner, the evidence it produces and what happens on failure. For example, after candidate QA a release agent can wait for CI on the accepted SHA and return the deployed digest for live QA. Quoting the trigger in a setup or review request does not start a development run.

For a concrete example, a command-line tool might get its requirements from the prompt, use its test suite and an invocation on a sample file for QA, and publish packages only on an explicit release request. A multi-repository workspace can link a separate local policy from AGENTS.md for its task tracker, shared registry, acceptance environment and promotion rules. Both use the same installed plugin.

## Upgrade from 1.x

The former architecture entrypoint is now `$komdosh-architect:komdosh-design`. Replace old prompts pointing to the `architecture` skill. Architecture references remain available during planning. Acceptance and delivery are now stages with accountable agents. Once the plugin is active, remove any superseded project-local orchestration skill and planner/QA definitions from that project.

## Validate changes

Run `python3 scripts/validate_marketplace.py` (Python 3.11+), `python3 -B -m unittest discover -s tests` and `git diff --check`. Exercise the installed workflow from a fresh workspace using a disposable task, and verify an observable result independently of the workers. Roles and their routing are in [the orchestrator](plugins/komdosh-architect/skills/komdosh-orchestrate/SKILL.md).
