# Parallel implementation sessions

Use one root chat per task. The root owns the claims and passes paths and constraints to its agents. Workers report completion to the root. All participating chats must select the same absolute SQLite registry on local disk. Use the workspace's designated path. For a single Git repository with no override, use `komdosh-claims.sqlite3` inside the absolute Git common directory (`git rev-parse --path-format=absolute --git-common-dir`). Without Git or a configured registry, the 2.2-compatible fallback is `.scratch/komdosh-claims.sqlite3` under the canonical project root. Resolve this once per run so nested working directories use the same path. Independent clones or multi-repository projects need one agreed registry. On an access error, resolve access to that registry before making shared changes.

## Claim the task

Call [session_claims.py](../scripts/session_claims.py) from its installed location. Only the root manipulates claims. A worker receiving the original request as context executes its assigned item in the supplied worktree. The default owner is the root shell's CODEX_THREAD_ID. If it is unavailable, generate a fresh UUID once, keep it in this chat and supply it with `--owner` on every call. Reuse an identity only when resuming its own run.

```sh
python3 "$helper" --registry "$registry" claim "task:$issue"
python3 "$helper" --registry "$registry" status
```

Use the canonical tracker key for both issue URLs and issue titles (qualify by tracker when multiple trackers share a registry). For free text, use a stable, project-specific task slug. Different descriptions of the same work may get different keys. Check existing work in the sources used by this project, including open change proposals when applicable. A task conflict (exit 3) identifies the existing owner. Report it and leave that task to the owner. Successful repeated claims by the same root resume its run. Other errors leave ownership unconfirmed.

## Isolate writes and tests

For a Git project, create a task-owned worktree for each affected repository from the verified base before editing. Reuse a worktree already assigned exclusively to this task (including an App Worktree chat). Use unique task branches or detached worktrees with the project's delivery procedure. Keep the canonical checkout available to the user. Use workspace instructions for checkout placement and any required registration. Record the canonical repo, worktree path, base and candidate in the chat and give each worker and QA its exact working directory. Reopen the same worktrees on resume. If requested changes depend on uncommitted input in the primary checkout, carry only the authorized changes into the task worktree and verify that baseline. Preserve unrelated edits and retained candidates, including when a task stops awaiting approval.

Use separate test ports, databases, fixtures, output directories and device slots when needed. For an unavoidable shared mutable resource, claim its canonical key across all participating tasks for the duration of its use. For other version-control systems, use their workspace-native isolation. For shared files that cannot be isolated, hold the agreed write claim through editing and QA (default `files:workspace`). Git worktrees isolate files and indexes; they share refs, stashes and remote targets. Keep branch and worktree cleanup scoped to the task.

## Coordinate delivery

When delivery is authorized, identify what the next action can mutate and acquire the applicable resource keys **in one claim call**. Use the identities published by the workspace. A shared package channel, branch or runtime may each need a key. Every operation mutating a given resource must use the same key. Preserve existing registry paths and key names across upgrades and worktrees. For a shared resource conflict, keep the task claim, continue independent work and retry when the holder releases. Never hold a subset while waiting for the rest. Finish or release earlier short-lived resource claims before acquiring a wider set, then revalidate the state. Acquire resources after human approval where possible.

Under the claim, refresh the target state and reconcile any previous submission, publication or deployment using the owning project’s tools. If another task landed first, integrate its changes under the repository's merge policy and repeat affected QA and required CI on the integrated candidate. Bind the action to the verified revision or artifact digest where supported and verify the delivered result. Keep shared environment claims through the dependent live checks. If another actor changes the target, reconcile before trusting or retrying any action. Follow repository-native locks and protected-branch controls throughout.

Release resource keys once their operations and checks finish. Release the task at completion or explicit abandonment; when paused or interrupted retain the task claim and record the next step. A release only affects keys still owned by that session.

```sh
python3 "$helper" --registry "$registry" release "$resource_key"
python3 "$helper" --registry "$registry" release "task:$issue"
```

Claims survive process exits. Time alone cannot establish that the owner stopped. Resume the original chat when available. For an explicit handoff, first confirm the old root and any outstanding workers or delivery jobs have stopped or handed over. Inspect their worktrees and external state. In the new root, run `transfer --from-owner OLD_ID KEY...` against the same registry for the relevant keys. Transfer checks the previous owner atomically. Keep local claims off network filesystems; coordination across machines requires a shared tracker or forge-side coordinator and target-side controls.
