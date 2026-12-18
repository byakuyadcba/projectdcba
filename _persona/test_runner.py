"""CLI regression tests. Each test runs against a disposable copy."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
FIXED = Path("private/DCBA_personas_v1.json")
IDS = [f"{n:02d}" for n in range(1, 11)]
EXTRA = {"id": "X01", "scenario": "追加参加者だけの目的を確認する",
         "device": "mobile", "language": "ja"}


def result(person):
    return {"id": person, "route": ["https://example.org/"],
            "reaction": f"参加者{person}の感想", "friction": "なし",
            "next": "もう一度見る", "limits": "なし"}


class RunnerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name) / "_persona"
        (self.cwd / FIXED).parent.mkdir(parents=True)
        for path in (Path("runner.py"), FIXED):
            shutil.copyfile(HERE / path, self.cwd / path)

    def cli(self, *args, records=None, fail=False):
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "runner.py", *args],
            cwd=self.cwd, input=json.dumps(records) if records is not None else "",
            capture_output=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(proc.returncode == 0, not fail, proc.stderr or proc.stdout)
        return proc.stdout

    def extras(self, participants):
        (self.cwd / "extras.json").write_text(
            json.dumps(participants, ensure_ascii=False), encoding="utf-8"
        )

    def test_extra_is_scoped_to_run_and_brief(self):
        self.extras([EXTRA])
        first = json.loads(self.cli("start", "--site", "local", "--extra", "extras.json"))
        self.assertEqual(first["site"], "local")
        self.assertEqual(first["ids"], IDS + ["X01"])
        self.assertIn(EXTRA["scenario"], self.cli("brief", first["run"], "X01"))
        brief = self.cli("brief", first["run"], "01")
        cases = json.loads((self.cwd / FIXED).read_text(encoding="utf-8"))["cases"]
        for case in cases:
            check = self.assertIn if case["id"] == "01" else self.assertNotIn
            check(case["scenario"], brief)
        self.assertNotIn(EXTRA["scenario"], brief)
        second = json.loads(self.cli("start"))
        self.assertEqual(second["site"], "public")
        self.assertEqual(second["ids"], IDS)
        self.assertNotEqual(first["run"], second["run"])

    def test_duplicate_and_reserved_extra_ids(self):
        for extras in ([EXTRA, EXTRA], [dict(EXTRA, id="01")]):
            with self.subTest(extras=extras):
                self.extras(extras)
                self.cli("start", "--extra", "extras.json", fail=True)

    def test_record_once_and_collect_only_when_complete(self):
        key = json.loads(self.cli("start"))["run"]
        rows = [result(person) for person in IDS]
        self.cli("record", key, records=[rows[0], rows[0]], fail=True)
        self.cli("record", key, records=rows[:9])
        self.cli("record", key, records=[dict(rows[0], reaction="上書き")], fail=True)
        partial = self.cli("collect", key, fail=True)
        self.assertNotIn(rows[0]["reaction"], partial)
        self.cli("record", key, records=rows[9:])
        report = self.cli("collect", key)
        for row in rows:
            self.assertIn(row["reaction"], report)

    def test_fixed_scenarios_cannot_change(self):
        path = self.cwd / FIXED
        data = json.loads(path.read_text(encoding="utf-8"))
        data["cases"][0]["scenario"] += "追加した条件"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.cli("start", fail=True)

    def test_all_briefs_and_views(self):
        info = json.loads(self.cli("start"))
        fixed = json.loads((self.cwd / FIXED).read_text(encoding="utf-8"))
        for case in fixed["cases"]:
            who = case["id"]
            brief = self.cli("brief", info["run"], who)
            self.assertIn(case["scenario"], brief)
            self.assertEqual(fixed["lumina"] in brief, who in ("09", "10"))
            desktop = who in ("01", "02", "06")
            self.assertEqual(info["views"][who], [1440, 900] if desktop else [390, 844])
            self.assertEqual(info["languages"][who], {"06": "en", "07": "yue"}.get(who, "ja"))
        self.cli("brief", info["run"], "..", fail=True)

    def test_report_keeps_bulk_separate(self):
        self.extras([EXTRA, dict(EXTRA, id="X02")])
        info = json.loads(self.cli("start", "--extra", "extras.json"))
        key = info["run"]
        comparison = {"target": "試験版", "previous": "初回", "summary": "試験用の要約",
                      "changes": {who: f"差分{who}" for who in IDS}}
        self.cli("record", key, records=[result(who) for who in IDS])
        self.cli("finish", key, records=comparison, fail=True)
        self.assertEqual(json.loads(self.cli("status", key))["pending"], ["X01", "X02"])
        self.cli("record", key, records=[result("X01"), result("X02")])
        self.cli("finish", key, records=dict(comparison, changes={}), fail=True)
        path = Path(self.cli("finish", key, records=comparison).strip())
        self.assertTrue(path.is_relative_to(self.cwd / "private"))
        doc = path.read_text(encoding="utf-8")
        self.assertIn("差分10", doc)
        self.assertIn("参加者X02", doc.split("## 今回だけの追加枠")[1])
        self.assertNotIn("参加者X01", doc.split("## 今回だけの追加枠")[0])
        self.cli("finish", key, records=comparison, fail=True)


if __name__ == "__main__":
    unittest.main()
