"""Render study dashboards from the repository root without running solutions."""
from datetime import date, datetime, time, timedelta
import html
from pathlib import Path
import re
import subprocess
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo

import yaml

KST = ZoneInfo("Asia/Seoul")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
CODE = re.compile(r"solution_v[1-9][0-9]*\.([A-Za-z0-9+#]+)")
LEGEND = "● 정상 제출 · ◐ 지각 제출 · △ 풀이 시도 · ○ 미제출 · — 문제 등록 전"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    require(path.is_file() and not path.is_symlink(), f"{path} 설정 파일이 필요합니다")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    require(isinstance(data, dict), f"{path} 설정 형식 오류")
    return data


def members():
    result = {}
    for item in load(Path("config/members.yml"))["members"]:
        name, user = item["name"], item["github"]
        require(re.fullmatch(r"[가-힣A-Za-z0-9_-]+", name) and name not in result
                and re.fullmatch(r"[A-Za-z0-9-]+", user), "멤버 설정 오류")
        result[name] = f"[{name}](https://github.com/{user})"
    require(result, "멤버가 없습니다")
    return result


def problem(item):
    url, title = item["url"], item["title"]
    require(isinstance(title, str) and title.strip() and "\n" not in title
            and "\r" not in title, "문제 제목 오류")
    u = urlsplit(url)
    require(u.scheme == "https" and re.fullmatch(r"[A-Za-z0-9.-]+", u.netloc)
            and not re.search(r"[\s<>|()\\]", url), "HTTPS 문제 링크를 확인하세요")
    if u.hostname in ("www.acmicpc.net", "acmicpc.net"):
        platform, pattern = "BOJ", r"/problem/([1-9][0-9]*)/?"
    elif u.hostname in ("school.programmers.co.kr", "programmers.co.kr"):
        platform, pattern = "PRG", r"/learn/courses/[0-9]+/lessons/([1-9][0-9]*)/?"
    else:
        platform, pattern = item.get("platform", ""), None
        require(platform not in ("BOJ", "PRG", "PGS"), "플랫폼과 주소가 다릅니다")
    if pattern:
        match = re.fullmatch(pattern, u.path)
        require(match, "문제 상세 페이지 주소를 사용하세요")
        number = match[1]
        require(item.get("platform", platform) == platform
                and str(item.get("id", number)) == number, "링크와 문제 ID 불일치")
    else:
        number = str(item.get("id", ""))
    require(re.fullmatch("[A-Z][A-Z0-9]*", platform)
            and re.fullmatch("[A-Za-z0-9_-]+", number), "플랫폼과 문제 ID가 필요합니다")
    label = html.escape(title).replace("|", "&#124;")
    for char in "\\[]`*_":
        label = label.replace(char, "\\" + char)
    return f"{platform}-{number}", f"[{label}]({url})"


def first_commit(folder):
    # Keep the earliest nonempty version, even when it was later removed.
    log = subprocess.check_output([
        "git", "log", "--reverse", "--no-renames", "--diff-filter=AM",
        "--format=@%ct", "--raw", "--no-abbrev", "-z", "--", f"{folder}/solution_v*"
    ], text=True)
    stamp = None
    fields = iter(log.split("\0"))
    for field in fields:
        if field.startswith("@"):
            stamp = int(field[1:])
        elif field.lstrip().startswith(":"):
            _, mode, _, blob, _ = field.split()
            path = Path(next(fields))
            if mode.startswith("100") and path.parent == folder and is_code(path):
                size = subprocess.check_output(["git", "cat-file", "-s", blob])
                if int(size):
                    return datetime.fromtimestamp(stamp, KST)
    return None


def is_code(path):
    match = CODE.fullmatch(path.name)
    return bool(match and match[1].lower() not in {"md", "txt", "bak", "tmp", "log"})


def status(folder, deadline):
    if not folder.exists():
        return "○"
    require(folder.is_dir() and not folder.is_symlink(), "제출 폴더 오류")
    files = [p for p in folder.iterdir() if not p.is_symlink()
             and p.is_file() and p.stat().st_size]
    if any(is_code(p) for p in files):
        first = first_commit(folder) if deadline else None
        if not first:
            return "◆"
        return "●" if first < deadline else "◐"
    return "△" if folder / "README.md" in files else "○"


def progress(root, people, keys, deadline, prefix):
    columns = list(keys) or ["문제 1", "문제 2", "문제 3"]
    rows = ["### 멤버별 진행도", "", "| 멤버 | " + " | ".join(columns) + " | 해결 |",
            "| :--- |" + " :---: |" * (len(columns) + 1)]
    pending = False
    for name in sorted(people):
        require(not (root / name).is_symlink(), "멤버 폴더 오류")
        cells, solved = [], 0
        for key in keys:
            mark = status(root / name / key, deadline)
            pending |= mark == "◆"
            solved += mark in "●◐◆"
            link = quote(f"{prefix}{name}/{key}/")
            cells.append(f"[{mark}]({link})" if mark != "○" else mark)
        count = f"{solved}/{len(keys)}" if keys else "—"
        rows.append("| " + " | ".join([people[name], *(cells or ["—"] * 3), count]) + " |")
    rows += ["", LEGEND + (" · ◆ 제출 시각 판정 대기" if pending else "")]
    return "\n".join(rows)


def section(text, key, body):
    start, end = (f"<!-- {key}:{side} -->" for side in ("START", "END"))
    require(text.count(start) == text.count(end) == 1 and text.index(start) < text.index(end),
            f"{key} 마커 오류")
    return text.split(start)[0] + start + "\n\n" + body + "\n\n" + end + text.split(end)[1]


def short(day):
    return f"{day:%m/%d}({'월화수목금토일'[day.weekday()]})"


def prepare_weeks(configs, people, today):
    """Plan this Friday-to-Thursday period and the following one."""
    names = list(people)
    friday = today - timedelta(days=(today.weekday() - 4) % 7)
    for start in (friday, friday + timedelta(days=7)):
        if any(date.fromisoformat(str(c["start_date"])) <= start <= date.fromisoformat(str(c["end_date"]))
               for c in configs.values()):
            continue
        earlier = [c for c in configs.values() if date.fromisoformat(str(c["end_date"])) < start]
        if not earlier:
            continue
        anchor = max(earlier, key=lambda c: str(c["end_date"]))
        days = (start - date.fromisoformat(str(anchor["end_date"]))).days
        require(days % 7 == 1, "직전 주차 종료일을 확인하세요")
        steps = 1 + days // 7
        end = start + timedelta(days=6)
        root = Path(end.isoformat())
        require(not root.exists() and not root.is_symlink(), f"{root} 경로 충돌")
        configs[root] = {
            "week": anchor["week"] + steps,
            "host": names[(names.index(anchor["host"]) + steps) % len(names)],
            "start_date": start.isoformat(), "end_date": end.isoformat(),
            "discussion_date": end.isoformat(), "discussion_time": None,
            "published_at": None, "problems": [],
        }


def render(now=None, *, prepare=False):
    now = (now or datetime.now(KST)).astimezone(KST)
    people = members()
    seen, weeks, outputs = set(), set(), {}
    current = None
    previous = None
    configs = {}
    for root in Path(".").iterdir():
        if not DATE.fullmatch(root.name) or not root.is_dir():
            continue
        require(not root.is_symlink(), "주차 폴더 오류")
        configs[root] = load(root / "problems.yml")
    if prepare:
        prepare_weeks(configs, people, now.date())
    placeholders = []
    for root, cfg in sorted(configs.items()):
        week, host = cfg["week"], cfg["host"]
        start, end, discussion = [date.fromisoformat(str(cfg[k]))
                                  for k in ("start_date", "end_date", "discussion_date")]
        require(type(week) is int and week > 0 and week not in weeks and host in people
                and discussion.isoformat() == root.name and start <= end
                and (previous is None or previous < start), f"{root} 주차 설정 오류")
        if prepare and end >= now.date() and start <= now.date() + timedelta(days=7):
            if not root.exists():
                outputs[root / "problems.yml"] = yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False)
            for name in people:
                folder = root / name
                require(not folder.is_symlink() and (not folder.exists() or folder.is_dir()),
                        f"{folder} 멤버 폴더 오류")
                if not folder.exists() or not any(folder.iterdir()):
                    placeholders.append(folder / ".gitkeep")
        previous = end
        weeks.add(week)
        clock = cfg.get("discussion_time")
        deadline = None
        if clock is not None:
            require(isinstance(clock, str) and re.fullmatch("[0-9]{2}:[0-9]{2}", clock),
                    'discussion_time은 "HH:MM" 형식입니다')
            deadline = datetime.combine(discussion, time.fromisoformat(clock), KST)
        items = {}
        require(isinstance(cfg["problems"], list), "problems는 목록이어야 합니다")
        for item in cfg["problems"]:
            key, label = problem(item)
            require(key not in seen, f"중복 출제 {key}")
            seen.add(key)
            items[key] = label
        state = "출제 중" if items else "출제 전"
        if cfg.get("published_at") is not None:
            published = datetime.fromisoformat(str(cfg["published_at"]))
            require(items and published.tzinfo, "문제와 시간대가 있는 게시 시각이 필요합니다")
            if published <= now:
                state = "출제 완료"
        summary = ("| 주차 | 기간 (KST) | 출제자 | 출제 상태 |\n"
                   "| :---: | :---: | :---: | :---: |\n"
                   f"| [{week}주차](./{root}/) | {short(start)} ~ {short(end)} | {people[host]} | {state} |")
        if deadline:
            summary += f"\n\n제출 마감은 {deadline:%m/%d %H:%M} (KST) 전입니다."
        else:
            summary += f"\n\n제출 마감은 {discussion:%m/%d} 스터디 시작 전입니다."
        summary += "\n\n### 출제 문제\n\n"
        if items:
            summary += "| 제출 폴더 (플랫폼-문제번호) | 문제 링크 |\n| :--- | :--- |\n"
            summary += "\n".join(f"| `{key}` | {link} |" for key, link in items.items())
            summary += f"\n\n제출 경로 예시 — `{root}/본인이름/{next(iter(items))}/solution_v1.py`"
        else:
            summary += "아직 등록된 문제가 없습니다. 등록되면 문제 링크와 제출 폴더명이 표시됩니다."
        weekly = root / "README.md"
        require(not weekly.is_symlink(), "주차 README 경로 오류")
        template = "<!-- WEEK:START -->\n<!-- WEEK:END -->\n"
        text = weekly.read_text() if weekly.exists() else template
        board = progress(root, people, items, deadline, "./")
        outputs[weekly] = section(text, "WEEK", f"# {week}주차\n\n" +
                                  summary.replace(f"(./{root}/)", "(./)", 1) + "\n\n" + board)
        if start <= now.date() <= end:
            current = summary, board.replace("](./", f"](./{root}/")
    require(weeks, "주차 설정이 없습니다")
    main = Path("README.md")
    require(not main.is_symlink(), "README 경로 오류")
    if current is None:
        current = "이번 주 일정이 등록되지 않았습니다.", progress(Path("."), people, {}, None, "")
    text = section(main.read_text(), "CURRENT_WEEK", current[0])
    outputs[main] = section(text, "DASHBOARD", current[1])
    for keep in placeholders:
        keep.parent.mkdir(parents=True, exist_ok=True)
        if not keep.exists():
            keep.touch(exist_ok=False)
    for path, content in outputs.items():
        if not path.exists() or path.read_text() != content:
            path.write_text(content)


if __name__ == "__main__":
    render(prepare=True)
