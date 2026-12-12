import os
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import yaml

from scripts import update_dashboard as dash

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 13, tzinfo=dash.KST)
PRG = dict(title="예시", url="https://school.programmers.co.kr/learn/courses/30/lessons/42576?language=python3")


class Dashboard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        Path("config").mkdir()
        Path("config/members.yml").write_text("members: [{name: 테스트, github: example}]")
        self.main = Path("README.md")
        self.main.write_text("manual\n<!-- CURRENT_WEEK:START --><!-- CURRENT_WEEK:END -->\n"
                             "<!-- DASHBOARD:START --><!-- DASHBOARD:END -->\nend")
        self.root = Path("2026-12-17")
        self.root.mkdir()
        self.cfg = dict(week=15, host="테스트", start_date="2026-12-11", end_date=self.root.name,
                        discussion_date=self.root.name, problems=[PRG])
        self.folder = self.root / "테스트/PRG-42576"
        self.folder.mkdir(parents=True)

    def show(self):
        (self.root / "problems.yml").write_text(yaml.safe_dump(self.cfg))
        dash.render(NOW)
        return self.main.read_text()

    def test_publication_and_idempotence(self):
        self.cfg["problems"] = []
        self.assertIn("출제 전", self.show())
        self.cfg["problems"] = [PRG]
        self.assertIn("출제 중", self.show())
        self.cfg["published_at"] = "2026-12-13T00:00:00+09:00"
        text = self.show()
        self.assertIn("출제 완료", text)
        self.assertIn("PRG-42576", text)
        self.assertEqual(text, self.show())
        self.assertTrue(text.startswith("manual") and text.endswith("end"))
        dash.render(datetime(2026, 12, 18, tzinfo=dash.KST))
        self.assertIn("일정이 등록되지", self.main.read_text())
        self.assertIn("PRG-42576", (self.root / "README.md").read_text())

    def test_problem_table(self):
        self.cfg["problems"] = []
        self.assertIn("아직 등록된 문제가 없습니다", self.show())
        self.cfg["problems"] = [PRG, dict(title="예시 2", url="https://www.acmicpc.net/problem/1003")]
        for text in (self.show(), (self.root / "README.md").read_text()):
            self.assertIn(f"| `PRG-42576` | [예시]({PRG['url']}) |", text)
            self.assertIn("| `BOJ-1003` | [예시 2](https://www.acmicpc.net/problem/1003) |", text)
            self.assertIn("2026-12-17/본인이름/PRG-42576/solution_v1.py", text)
            self.assertIn("| 멤버 | PRG-42576 | BOJ-1003 | 해결 |", text)

    def test_versions_and_attempt(self):
        (self.folder / "README.md").write_text("시도")
        self.assertIn("[△]", self.show())
        (self.folder / "solution_v1.py").touch()
        self.assertIn("0/1", self.show())
        for name in ("solution_v1.py", "solution_v2.cpp"):
            (self.folder / name).write_text("never execute")
        self.assertIn("[◆]", self.show())
        self.assertIn("1/1", self.show())

    def test_deadline(self):
        self.cfg["discussion_time"] = "20:00"
        (self.folder / "solution_v2.py").write_text("data")
        end = int(datetime(2026, 12, 17, 20, tzinfo=dash.KST).timestamp())
        for offset, mark in [(-1, "●"), (0, "◐"), (1, "◐")]:
            log = "".join(f"@{stamp}\0\n:000000 100644 old blob A\0{self.folder}/solution_v{i}.py\0"
                          for i, stamp in enumerate([end + offset, end + 60], 1))
            def git(args, **kwargs):
                return log if args[1] == "log" else b"4"
            with patch.object(subprocess, "check_output", git):
                self.assertIn(f"[{mark}]", self.show())

    def test_duplicate_and_missing(self):
        with self.assertRaises(ValueError):
            dash.render(NOW)
        self.cfg["problems"].append(dict(PRG, url=PRG["url"].split("?")[0]))
        with self.assertRaisesRegex(ValueError, "중복"):
            self.show()
        self.cfg.update(problems=[], published_at=NOW.isoformat())
        with self.assertRaises(ValueError):
            self.show()

    def test_links(self):
        self.assertEqual(dash.problem(dict(title="예시", url="https://www.acmicpc.net/problem/1003"))[0], "BOJ-1003")
        with self.assertRaises(ValueError):
            dash.problem(dict(title="예시", url="javascript:bad"))

    def test_prepare_and_rollover(self):
        Path("config/members.yml").write_text(
            "members: [{name: 다음, github: next}, {name: 테스트, github: example}]")
        self.show()
        dash.render(NOW, prepare=True)
        nxt = Path("2026-12-24")
        config = nxt / "problems.yml"
        value = yaml.safe_load(config.read_text())
        self.assertEqual((value["week"], value["host"], value["problems"]), (16, "다음", []))
        for name in ("테스트", "다음"):
            self.assertTrue((nxt / name / ".gitkeep").is_file())
        self.assertIn("15주차", self.main.read_text())
        value["problems"] = [dict(title="예시", url="https://www.acmicpc.net/problem/1003")]
        config.write_text(yaml.safe_dump(value) + "# manual")
        answer = nxt / "다음/BOJ-1003/solution_v1.py"
        answer.parent.mkdir()
        answer.write_text("preserve")
        dash.render(datetime(2026, 12, 17, 23, 59, tzinfo=dash.KST), prepare=True)
        self.assertFalse(Path("2026-12-31").exists())
        dash.render(datetime(2026, 12, 18, tzinfo=dash.KST), prepare=True)
        self.assertIn("16주차", self.main.read_text())
        self.assertTrue(config.read_text().endswith("# manual"))
        self.assertEqual(answer.read_text(), "preserve")
        self.assertEqual(dash.load(Path("2026-12-31/problems.yml"))["host"], "테스트")

    def test_missing_week_config_not_overwritten(self):
        self.show()
        Path("2026-12-24").mkdir()
        with self.assertRaises(ValueError):
            dash.render(NOW, prepare=True)
        self.assertFalse(Path("2026-12-24/problems.yml").exists())

    def test_retry(self):
        # Replace Git and Python with shell stubs. No repository writes or network.
        script = (ROOT / "scripts/publish_dashboard.sh").read_text()
        fake = """
git() {
  echo "$1" >> "$TRACE"
  case "$1" in
    diff) return 1 ;;
    push) test "$(grep -c '^push$' "$TRACE")" -gt 1 ;;
  esac
}
python() { echo render >> "$TRACE"; }
"""
        trace = Path.cwd() / "trace"
        subprocess.run(["bash", "-c", fake + script], check=True,
                       env=dict(os.environ, TRACE=str(trace), TMPDIR=str(Path.cwd())))
        self.assertEqual(trace.read_text().splitlines(),
                         ["fetch", "worktree", "render", "add", "diff", "-c", "push"] * 2)
