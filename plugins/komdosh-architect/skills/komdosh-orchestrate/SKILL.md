---
name: komdosh-orchestrate
description: Coordinate a development task through planning, parallel implementation, independent acceptance QA and scoped delivery. Use for a direct “fully autonomously implement …” request or an explicit request for this workflow.
---

# Autonomous implementation

The main chat owns the goal, dependencies and final verdict. A quoted example, review, setup or planning-only request does not start implementation. Carry the original scope, constraints, authority and workspace instructions into each assignment.

## Delegate a stage

Use native Codex subagents. Prefer the registered agent type named below when available. On a plugin-only install, read its linked TOML and pass the full developer_instructions to a built-in subagent (default for planning, QA or delivery, worker for implementation). Name the assignment after the role. This works in the current chat without changing configuration. If delegation is unavailable, surface the limitation before claiming independent QA.

## Run the graph

1. **Plan.** Spawn [komdosh-planner](roles/komdosh-planner.toml) with the original task. Keep criterion IDs, sources, existing work, owners, dependencies and candidate or live checks. Ask the user about genuine owner decisions and continue independent work.
2. **Dispatch ready items.** Send each item to [komdosh-implementer](roles/komdosh-implementer.toml) or [komdosh-backend-implementer](roles/komdosh-backend-implementer.toml) for server-side work. Give each its criteria, contract, base, write scope and verification. Dispatch independent items in parallel up to available capacity (default target three). Serialize overlapping edits or isolate them in worktrees and integrate before QA. Keep one owner for each external action. Skip items already satisfied and verify their evidence.
3. **Accept the integrated candidate.** Spawn [komdosh-qa](roles/komdosh-qa.toml) independently of the authors. Provide the original request, sources, plan, worker evidence and integrated revision per repository (or base plus exact diff including new files). Exercise the combined producer/consumer path when applicable.
4. **Route feedback.** Return behavior failures and reproducers to the owning worker. Return plan gaps or conflicting contracts to the planner. Integrate changes and have QA recheck affected criteria and downstream paths. A missing permission, product decision or external dependency blocks only the affected work. Diagnose recoverable failures and retry when evidence changes. When the same prerequisite prevents progress, report exactly what would unblock it.
5. **Deliver when in scope.** Candidate acceptance opens the [komdosh-delivery](roles/komdosh-delivery.toml) stage for the actions authorized by the user and repository. Send deployed revisions back to QA for outstanding live checks. An altered candidate re-enters QA before promotion. Local-only work ends at candidate acceptance.
6. **Close.** Report the change, tested revisions, observed outcomes and applicable delivery links. Distinguish pending or blocked criteria. To resume, recover the plan, inspect actual checkout, CI and release state, and resume the first unfinished item. Reconcile external actions before retrying them.

## Workspace extensions

Read a project workflow linked by AGENTS.md at its corresponding stage. A project may choose another specialist, set concurrency, supply verification commands or insert a stage with an entry condition, owner, required evidence and destination on failure. Keep the project's sources and approval rules in its workspace.
