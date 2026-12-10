"""Subprocess tests for competing roots on one local registry."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch


SCRIPT = (Path(__file__).resolve().parents[1] / "plugins/komdosh-architect/skills"
          / "komdosh-orchestrate/scripts/session_claims.py")


class SessionClaimTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.registry = Path(tmp.name) / "shared/claims.sqlite3"

    def request(self, owner, *args):
        return subprocess.run([sys.executable, SCRIPT, "--registry", self.registry, *args],
                              env={**os.environ, "CODEX_THREAD_ID": owner},
                              capture_output=True, text=True, timeout=30)

    def owners(self):
        result = self.request("observer", "status")
        self.assertEqual(result.returncode, 0, result.stderr)
        return {r["key"]: r["owner"] for r in json.loads(result.stdout)}

    def race(self, keys):
        barrier = threading.Barrier(len(keys))

        def compete(pair):
            index, key = pair
            barrier.wait(timeout=10)
            return self.request(str(index), "claim", key).returncode

        with ThreadPoolExecutor(max_workers=len(keys)) as pool:
            return list(pool.map(compete, enumerate(keys)))

    def test_idle_status_and_parallel_distinct_tasks(self):
        self.assertEqual(self.owners(), {})
        self.assertFalse(self.registry.parent.exists())
        self.assertEqual(self.race([f"task:T-{i}" for i in range(8)]), [0] * 8)
        self.assertEqual(len(self.owners()), 8)

    def test_duplicate_task_has_one_winner_and_resumes(self):
        results = self.race(["task:Issue-1", "task:ISSUE-1"] * 4)
        self.assertCountEqual(results, [0] + [3] * 7)
        winner = self.owners()["task:issue-1"]
        self.assertEqual(self.request(winner, "claim", "task:Issue-1").returncode, 0)
        self.assertEqual(self.request("other", "release", "task:Issue-1").returncode, 3)
        self.assertEqual(self.owners(), {"task:issue-1": winner})

    def test_checkout_is_claimed_before_switch_and_linked_worktrees_are_independent(self):
        root = self.registry.parent.parent
        checkout = root / "Project A"
        linked = root / "linked"
        alias = root / "alias"
        subprocess.run(["git", "init", "-q", "-b", "main", checkout], check=True)
        git = ["git", "-C", checkout]
        subprocess.run([*git, "-c", "user.name=Test", "-c", "user.email=test@example.com",
                        "-c", "commit.gpgSign=false", "commit", "-qm", "base", "--allow-empty"], check=True)
        subprocess.run([*git, "worktree", "add", "-q", "--detach", linked], check=True)
        alias.symlink_to(checkout, target_is_directory=True)
        (checkout / "subdir").mkdir()

        first = self.request("one", "claim", "task:A", "--checkout", checkout)
        self.assertEqual(first.returncode, 0, first.stderr)
        # A caller following the orchestration gate switches only after acquisition.
        guarded_switch = ["sh", "-c",
                          '"$1" "$2" --registry "$3" --owner two claim task:B --checkout "$4"'
                          ' && git -C "$4" switch -qc task-b', "switch-after-claim",
                          sys.executable, SCRIPT, self.registry, alias / "subdir"]
        second = subprocess.run(guarded_switch, capture_output=True, text=True)
        self.assertEqual(second.returncode, 3, second.stderr)
        self.assertNotIn("task:b", self.owners())
        self.assertEqual(subprocess.check_output([*git, "branch", "--show-current"], text=True).strip(), "main")
        with patch.dict(os.environ, {"GIT_DIR": str(checkout / ".git"), "GIT_WORK_TREE": str(checkout)}):
            independent = self.request("two", "claim", "task:B", "--checkout", linked)
        self.assertEqual(independent.returncode, 0, independent.stderr)
        self.assertEqual(self.request("one", "release", "--checkout", alias).returncode, 0)
        switched = subprocess.run(guarded_switch, capture_output=True, text=True)
        self.assertEqual(switched.returncode, 0, switched.stderr)
        self.assertEqual(subprocess.check_output([*git, "branch", "--show-current"], text=True).strip(), "task-b")

    def test_invalid_checkout_cannot_claim_the_task(self):
        result = self.request("one", "claim", "task:A", "--checkout", self.registry)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.owners(), {})

    def test_shared_delivery_claim_is_all_or_nothing(self):
        self.request("one", "claim", "task:A", "dev:app")
        self.request("two", "claim", "task:B")
        result = self.request("two", "claim", "promote:repo/main", "dev:app")
        self.assertEqual(result.returncode, 3)
        self.assertEqual(self.owners(), {"task:a": "one", "task:b": "two", "dev:app": "one"})
        self.request("one", "release", "dev:app")
        self.assertEqual(self.request("two", "claim", "promote:repo/main", "dev:app").returncode, 0)
        self.assertEqual(self.owners()["dev:app"], "two")

    def test_transfer_requires_exact_owner_of_all_keys(self):
        self.request("old", "claim", "task:A", "dev:app")
        result = self.request("new", "transfer", "--from-owner", "old", "task:A", "dev:other")
        self.assertEqual(result.returncode, 3)
        self.assertEqual(self.owners()["task:a"], "old")
        self.assertEqual(self.request("new", "transfer", "--from-owner", "old",
                                      "task:A", "dev:app").returncode, 0)
        self.assertEqual(self.request("old", "release", "task:A").returncode, 3)
        self.assertEqual(self.owners(), {"task:a": "new", "dev:app": "new"})

    def test_blank_transfer_provenance_preserves_registry(self):
        for existing in (False, True):
            with self.subTest(existing=existing):
                if existing:
                    self.assertEqual(self.request("one", "claim", "task:A").returncode, 0)
                before = self.owners()
                result = self.request("two", "transfer", "--from-owner", "   ", "task:A")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(self.registry.exists(), existing)
                self.assertEqual(self.owners(), before)

    def test_missing_identity_is_not_an_owner(self):
        for owner in ("", "   "):
            with self.subTest(owner=owner):
                self.assertEqual(self.request(owner, "claim", "task:A").returncode, 1)
        self.assertFalse(self.registry.exists())
