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

When working in an existing checkout (including “in this folder” and App Worktree chats), claim it before the first mutation, including a branch switch or branch creation. If the checkout is known at intake, claim task and checkout together:

```sh
python3 "$helper" --registry "$registry" claim "task:$issue" --checkout "$checkout"
```

Wait for this command to succeed before issuing a Git mutation or dispatching a writer. Each `--checkout` resolves a directory to its physical Git worktree root. Linked worktrees have distinct keys. Repeat the option to claim several known checkouts atomically. On conflict, continue independent work in a separate worktree when the request allows it, or wait for the requested checkout. After acquiring it, recheck branch, HEAD and status before proceeding.

Otherwise create a task-owned worktree at a fresh path from the verified base following workspace placement and registration rules. Claim the new checkout before editing or switching branches in it. Record the canonical repo, worktree path, base and candidate for workers and tester. Reuse the same worktrees on resume. If the task depends on uncommitted input from another checkout, carry only the authorized changes into the worktree and verify that baseline. Preserve unrelated edits and retained candidates.

Use separate test ports, databases, fixtures, output directories and device slots when needed. For an unavoidable shared mutable resource, claim its canonical key across all participating tasks for the duration of its use. For other version-control systems, use their workspace-native isolation. For shared files outside Git that cannot be isolated, acquire the task and write keys together (for example, `claim "task:$issue" files:workspace`). Hold both through final verification and release the same keys at completion. Reserve `--checkout` for Git worktrees. Git worktrees isolate files and indexes; they share refs, stashes and remote targets. Keep branch and worktree cleanup scoped to the task.

## Coordinate delivery

When delivery is authorized, identify what the next action can mutate and acquire the applicable resource keys **in one claim call**. Use the identities published by the workspace. A shared package channel, branch or runtime may each need a key. Every operation mutating a given resource must use the same key. Preserve existing registry paths and key names across upgrades and worktrees. For a shared resource conflict, keep the task claim, continue independent work and retry when the holder releases. Never hold a subset while waiting for the rest. Finish or release earlier short-lived resource claims before acquiring a wider set, then revalidate the state. Acquire resources after human approval where possible.

Under the claim, refresh the target state and reconcile any previous submission, publication or deployment using the owning project’s tools. If another task landed first, integrate its changes under the repository's merge policy and repeat affected QA and required CI on the integrated candidate. Bind the action to the verified revision or artifact digest where supported and verify the delivered result. Keep shared environment claims through the dependent live checks. If another actor changes the target, reconcile before trusting or retrying any action. Follow repository-native locks and protected-branch controls throughout.

Release resource keys once their operations and checks finish. Release the task at completion or explicit abandonment; when paused or interrupted retain the task claim and record the next step. A release only affects keys still owned by that session.

```sh
python3 "$helper" --registry "$registry" release "$resource_key"
python3 "$helper" --registry "$registry" release "task:$issue" --checkout "$checkout"
```

Claims survive process exits. Time alone cannot establish that the owner stopped. Resume the original chat when available. For an explicit handoff, first confirm the old root and any outstanding workers or delivery jobs have stopped or handed over. Inspect their worktrees and external state. In the new root, run `transfer --from-owner OLD_ID KEY...` against the same registry for the relevant keys. Transfer checks the previous owner atomically. Keep local claims off network filesystems; coordination across machines requires a shared tracker or forge-side coordinator and target-side controls.
