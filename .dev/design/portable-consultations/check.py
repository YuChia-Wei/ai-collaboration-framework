"""Offline regression tests. No accounts or model calls."""
import contextlib
import io
import json
import runpy
import tempfile
import unittest
from pathlib import Path

P = runpy.run_path(str(Path(__file__).with_name("prepare.py")))
SEED = "demo"


class Pack(unittest.TestCase):
    def test_groups_and_schedule(self):
        for group, counts in zip(P["SUITES"], [(12, 2), (19, 0), (32, 0), (9, 6), (2, 0)], strict=True):
            text = list(P["packets"](group, SEED, "text"))
            self.assertEqual((len(text), sum(bool(row[-1]) for row in text)), counts)
            self.assertEqual(len(set(x[3]["prompt.txt"] for x in text)), len(text))
            for surface in ("codex", "claude"):
                actual = list(P["packets"](group, SEED, surface))
                self.assertEqual([x[:3] + x[4:] for x in actual], [x[:3] + x[4:] for x in text])
        sample = list(P["packets"]("sample", SEED, "text"))
        for i in range(3):
            self.assertEqual(set(x[2] for x in sample[i::3]), set("012"))

    def test_first_delivery(self):
        for group in P["SUITES"]:
            for mode in ("claude", "codex", "text"):
                for number, key, _, files, later in P["packets"](group, SEED, mode):
                    self.assertTrue(number.isdecimal())
                    self.assertFalse(set(files) & {"plan.json", "pool.json", "follow.json", "guides.json"})
                    if mode == "text":
                        self.assertEqual(set(files), {"prompt.txt"})
                    else:
                        item = json.loads(files["request.json"])
                        self.assertLessEqual(item.keys(), {"messages", "draft", "attachment"})
                        self.assertEqual(item["messages"][-1]["role"], "user")
                        self.assertEqual("attachment" in item, "note.txt" in files)
                    if mode == "claude":
                        self.assertIn("CLAUDE.md", files)
                        self.assertEqual(16, sum(k.startswith(".claude/") and k.endswith("/SKILL.md")
                                                 for k in files))
                        self.assertFalse(any(k.startswith((".dev/", ".agents/", ".git/", ".codex/"))
                                             for k in files))
                        for ref in files["start.txt"].splitlines():
                            if ref != "-":
                                self.assertIn(ref, files)
                    if later:
                        self.assertNotIn(later.split("\n", 1)[1], "\n".join(files.values()))
                    for name in ("prompt.txt", "start.txt", "request.json"):
                        self.assertNotIn(key, files.get(name, ""))

    def test_matched_inputs(self):
        items = {k: f for _, k, _, f, _ in P["packets"]("focus", SEED, "codex")}
        for group in (("S01", "S02", "S03", "S06"), ("S04", "S05", "S10"),
                      ("S11", "S12"), ("S13", "S14")):
            self.assertEqual(len({json.dumps(json.loads(items[n]["request.json"])["messages"])
                                  for n in group}), 1)
        self.assertEqual(items["S02"]["start.txt"], items["S03"]["start.txt"])
        self.assertEqual(items["S01"]["start.txt"], "-")
        self.assertEqual(items["S10"]["start.txt"], "-")

    def test_written_files_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "new"
            with contextlib.redirect_stdout(io.StringIO()):
                P["make"]("focus", SEED, "claude", target)
            plan = json.loads((target / "operator/plan.json").read_text("utf-8"))
            for row in plan["rows"]:
                subject = target / "q" / row["number"]
                self.assertEqual({p.relative_to(subject).as_posix() for p in subject.rglob("*") if p.is_file()},
                                 set(row["hashes"]))
                for name, h in row["hashes"].items():
                    self.assertEqual(P["sha"]((subject / name).read_bytes().decode("utf-8")), h)
                path = target / "operator" / (row["number"] + ".txt")
                self.assertEqual(path.is_file(), bool(row["follow_sha256"]))
                if path.exists():
                    self.assertEqual(P["sha"](path.read_text("utf-8")), row["follow_sha256"])
            with self.assertRaises(FileExistsError):
                P["make"]("focus", SEED, "text", target)
            with self.assertRaises(ValueError):
                P["make"]("focus", SEED, "text", P["REPO"] / "nested")
            with self.assertRaises(ValueError):
                P["read_verified"](target / "operator/plan.json", "0" * 64)


if __name__ == "__main__":
    unittest.main()
