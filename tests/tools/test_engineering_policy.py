"""Use the public CLI and real disposable Git trees, never the developer's index."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest


PACKAGE = Path(__file__).resolve().parents[2] / "src/skills/engineering-policy"
SIGNATURE = "Co-Authored-By: Example Agent (sample, medium) <noreply@example.org>"


class EngineeringPolicyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cli = shutil.copytree(PACKAGE, self.root / "tool") / "tools/policy.py"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "CI"}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_DATE="2001-01-01T00:00:00Z", GIT_COMMITTER_DATE="2001-01-01T00:00:00Z")
        self.git("init", "-b", "trunk")
        self.git("config", "user.name", "Example")
        self.git("config", "user.email", "fixture@example.org")
        self.git("commit", "--allow-empty", "-m", "original history")
        self.base = self.git("rev-parse", "HEAD")
        self.path = self.root / "team.json"
        self.policy = {"decision": "adopted", "pin": self.call("inspect")["pin"]}
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.policy), encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(["git", *args], env=self.env, cwd=self.root, text=True).strip()

    def call(self, *args, code=0):
        cmd = [sys.executable, "-I", "-B", self.cli, *args]
        proc = subprocess.run(cmd, env=self.env, cwd=self.root, capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def check(self, *args, code=0):
        return self.call("check", "--policy", self.path, *args, code=code)

    def test_offer_decline_and_drift_are_not_adoption(self):
        self.assertIsNone(self.call("inspect")["effective"])
        self.policy = {"decision": "declined"}
        self.save()
        before = self.path.read_bytes()
        self.assertEqual(self.call("inspect", "--policy", self.path)["decision"], "declined")
        self.check("--commit", "HEAD", code=2)
        self.assertEqual(before, self.path.read_bytes())
        self.policy = {"decision": "adopted", "pin": {"version": "old"}}
        self.save()
        self.assertEqual(self.call("inspect", "--policy", self.path, code=1)["status"], "conflict")
        self.check("--commit", "HEAD", code=1)
        self.path.write_text('{"decision":"adopted","decision":"declined"}')
        self.call("inspect", "--policy", self.path, code=2)

    def test_mismatched_installed_defaults(self):
        self.cli.with_name("defaults.json").write_text('{"version":"9.0.0"}')
        self.call("inspect", code=2)

    def test_full_message_and_evidence_identity(self):
        file = self.root / "msg"
        message = ("feat(#1,#2): support handoff\n\nWhy:\n- Need\nWhat:\n- Add\n"
                   "Validation:\n- Verified\nWorkflow:\n- run-A\n\nAssessment-Id: A1\n" + SIGNATURE)
        args = ["--message-file", file, "--issues", "#1,#2", "--workflow", "run-A",
                "--assessment", "A1", "--ai"]
        file.write_text(message)
        self.check(*args)
        for change in (("#1,#2", "code"), ("run-A", "run-AA"), ("Validation:", "Results:"),
                       ("A1", "A2"), ("medium", "unknown"), (SIGNATURE, ""), ("#1,#2", "#2")):
            with self.subTest(change=change):
                file.write_text(message.replace(*change))
                self.check(*args, code=1)

    def test_existing_rules_and_partial_override(self):
        self.policy["overrides"] = {"types": ["ship"], "ai": "required"}
        self.save()
        file = self.root / "msg"
        file.write_text("ship(core): ship\n\n" + SIGNATURE)
        self.check("--message-file", file, "--no-issue")
        file.write_text("feat(core): wrong type\n\n" + SIGNATURE)
        self.check("--message-file", file, code=1)
        self.policy["overrides"]["local_path"] = "machine"
        self.save()
        self.call("inspect", "--policy", self.path, code=2)

    def test_human_credit_is_preserved_but_does_not_prove_ai_identity(self):
        file = self.root / "msg"
        human = "feat(core): shared work\n\nCo-Authored-By: Alice <alice@example.org>"
        file.write_text(human)
        self.check("--message-file", file)
        self.check("--message-file", file, "--ai", code=1)
        file.write_text(human + "\n" + SIGNATURE)
        self.check("--message-file", file, "--ai")
        file.write_text(human + "\n" + SIGNATURE.replace("sample, medium", "unknown, medium"))
        self.check("--message-file", file, "--ai", code=1)

    def test_later_node_entry_and_unparsed_commands_are_visible(self):
        (self.root / "unit.mjs").touch()
        (self.root / "package.json").write_text(json.dumps({"scripts": {
            "test": "node unit.mjs && node missing.mjs",
            "multiline": "node unit.mjs\nnode not-present.mjs",
            "other": "node unit.mjs | custom-runner"}}))
        self.git("add", "package.json", "unit.mjs")
        self.git("commit", "-m", "test(core): chain commands")
        row = self.check("--commit", "HEAD", code=1)["results"][0]
        self.assertIn("package.json -> missing missing.mjs", row["errors"])
        self.assertTrue(any("other" in reason for reason in row["limits"]))
        self.assertTrue(any("multiline" in reason for reason in row["limits"]))

    def test_ancestry_not_backdating_on_another_branch(self):
        self.policy["legacy_history_tip"] = self.base
        self.save()
        self.assertEqual(self.check("--commit", "HEAD")["status"], "pre-adoption")
        self.git("switch", "-qc", "topic")
        self.env.update(GIT_AUTHOR_DATE="1999-01-01T00:00:00Z", GIT_COMMITTER_DATE="1999-01-01T00:00:00Z")
        self.git("commit", "--allow-empty", "-m", "not grandfathered")
        self.check("--commit", "HEAD", code=1)
        self.check("--range", "trunk..HEAD", code=1)
        self.policy["legacy_history_tip"] = self.git("rev-parse", "HEAD")
        self.save()
        self.check("--commit", "trunk", code=2)
        self.check("--range", "HEAD..HEAD", code=2)

    def test_tree_is_checked_at_each_commit_even_after_repair(self):
        (self.root / "package.json").write_text('{"scripts":{"test":"node tests/core.mjs"}}')
        (self.root / "App.slnx").write_text('<Solution><Project Path="App.csproj"/></Solution>')
        self.git("add", "package.json", "App.slnx")
        self.git("commit", "-m", "feat(core): premature entry")
        (self.root / "tests").mkdir()
        (self.root / "tests/core.mjs").touch()
        (self.root / "App.csproj").write_text('<Project><ProjectReference Include="Lib.csproj"/></Project>')
        self.git("add", "tests", "App.csproj")
        self.git("commit", "-m", "fix(core): add entry")
        (self.root / "Lib.csproj").write_text("<Project/>")
        self.git("add", "Lib.csproj")
        self.git("commit", "-m", "fix(core): supply dependency")
        rows = self.check("--range", self.base + "..HEAD", code=1)["results"]
        self.assertEqual(rows[0]["errors"], ["App.slnx -> missing App.csproj", "package.json -> missing tests/core.mjs"])
        self.assertEqual(rows[1]["errors"], ["App.csproj -> missing Lib.csproj"])
        self.assertEqual(rows[2]["status"], "checked")
        self.check("--commit", "HEAD")

    def test_host_order_ci_scope_and_stale_results(self):
        (self.root / "App.slnx").touch()
        providers = [{"id": name, "version": "1"} for name in ("ide", "sdk")]
        self.policy["overrides"] = {"capabilities": {"rename": {"mode": "required", "providers": providers},
                                                     "move": {"mode": "disabled", "providers": []}}}
        self.save()
        before = self.path.read_bytes()
        args = ["resolve", "--policy", self.path, "--operation"]
        self.assertEqual(self.call(*args, "move")["status"], "disabled")
        self.assertEqual(self.call(*args, "merge")["status"], "unselected")
        args += ["rename", "--run", "job", "--solution", "App.slnx", "--observations", "observed.json"]
        valid = {"permitted": True, "supported": True, "fresh": True, "version": "1"}
        obj = {"root": str(self.root), "run": "job", "head": self.base, "solution": "App.slnx",
               "operation": "rename", "providers": {"ide": valid.copy(), "sdk": valid.copy()}}

        def resolve(*extra, code=0):
            (self.root / "observed.json").write_text(json.dumps(obj))
            return self.call(*args, *extra, code=code)

        self.assertEqual(resolve("--prefer", "sdk")["eligible"], ["sdk", "ide"])
        self.assertEqual(resolve("--prefer", "sdk", "--ci")["eligible"], ["ide", "sdk"])
        for bad in ("sub/../App.slnx", "../App.slnx", str(self.root / "App.slnx")):
            with self.subTest(solution=bad):
                resolve("--solution", bad, code=2)
        obj["providers"]["ide"]["fresh"] = False
        self.assertEqual(resolve()["eligible"], ["sdk"])
        obj["providers"]["sdk"]["supported"] = False
        self.assertEqual(resolve(code=1)["status"], "blocked")
        for key in ("run", "root", "solution", "operation", "head"):
            saved, obj[key] = obj[key], "wrong"
            resolve(code=2)
            obj[key] = saved
        self.assertEqual(before, self.path.read_bytes())
