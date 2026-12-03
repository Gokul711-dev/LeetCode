#!/usr/bin/env python3
"""LeetCode Quest: reads the problem folders LeetSync pushes, then rewrites the
game sections of README.md and regenerates assets/player-card.svg."""
import datetime as dt
import math
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
PLAYER_NAME = "GOKUL G"          # shown on the player card

XP = {"Easy": 10, "Medium": 25, "Hard": 60}
GOALS = {"Easy": 100, "Medium": 100, "Hard": 50}   # bar targets on the card
RANKS = [  # (xp needed, name, emoji)
    (0, "Novice", "🌱"), (100, "Apprentice", "⚔️"), (300, "Adventurer", "🗡️"),
    (700, "Knight", "🛡️"), (1500, "Champion", "🏆"), (3000, "Grandmaster", "👑"),
    (6000, "Legend", "🐉"),
]
ICON = {"Easy": "🟢", "Medium": "🟡", "Hard": "🔴"}
IGNORE = {"scripts", "assets", "node_modules"}
LANG = {".py": "Python", ".java": "Java", ".cpp": "C++", ".c": "C", ".js": "JavaScript",
        ".ts": "TypeScript", ".go": "Go", ".rs": "Rust", ".cs": "C#", ".kt": "Kotlin",
        ".swift": "Swift", ".rb": "Ruby", ".sql": "SQL", ".sh": "Bash", ".php": "PHP",
        ".scala": "Scala"}


def problem_dirs():
    """Yield (folder, difficulty_hint). Handles flat and Easy/Medium/Hard layouts."""
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith(".") or d.name in IGNORE:
            continue
        if d.name.lower() in {"easy", "medium", "hard"}:
            for c in sorted(d.iterdir()):
                if c.is_dir():
                    yield c, d.name.capitalize()
        else:
            yield d, None


def difficulty(folder, hint):
    if hint:
        return hint
    for f in folder.glob("README*"):
        m = re.search(r"\b(Easy|Medium|Hard)\b", f.read_text(errors="ignore")[:2000])
        if m:
            return m.group(1)
    return "Medium"   # fallback when a folder has no difficulty info


def first_commit_date(folder):
    try:
        out = subprocess.check_output(
            ["git", "log", "--diff-filter=A", "--format=%aI", "--", str(folder.relative_to(ROOT))],
            cwd=ROOT, text=True, stderr=subprocess.DEVNULL).split()
        return dt.date.fromisoformat(out[-1][:10]) if out else None
    except Exception:
        return None


def title_of(folder):
    name = re.sub(r"^\d+[-_.\s]*", "", folder.name)
    return name.replace("-", " ").replace("_", " ").strip().title() or folder.name


def streaks(days):
    if not days:
        return 0, 0
    ordered, best, run, prev = sorted(days), 1, 1, None
    for d in ordered:
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best, prev = max(best, run), d
    today = dt.date.today()
    cur, d = 0, today if today in days else today - dt.timedelta(days=1)
    while d in days:
        cur, d = cur + 1, d - dt.timedelta(days=1)
    return cur, best


def collect():
    problems = []
    for folder, hint in problem_dirs():
        langs = {LANG[f.suffix] for f in folder.iterdir() if f.suffix in LANG}
        problems.append({
            "dir": folder.relative_to(ROOT).as_posix(), "title": title_of(folder),
            "diff": difficulty(folder, hint), "langs": langs,
            "date": first_commit_date(folder),
        })
    return problems


def rank_info(xp):
    idx = max(i for i, r in enumerate(RANKS) if xp >= r[0])
    nxt = RANKS[idx + 1] if idx + 1 < len(RANKS) else None
    return RANKS[idx], nxt


def replace_block(text, name, content):
    pat = rf"(<!--{name}:START-->).*?(<!--{name}:END-->)"
    return re.sub(pat, lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text, flags=re.S)


def build_svg(stats):
    (_, rank, _), nxt = stats["rank"], stats["next"]
    base = stats["rank"][0]
    span = (nxt[0] - base) if nxt else 1
    into = (stats["xp"] - base) if nxt else 1
    frac = max(0.0, min(1.0, into / span))
    bar_w = 460
    goal = "MAX RANK" if not nxt else f"{into}/{span} XP to {nxt[1]}"
    rows = ""
    for i, (k, col) in enumerate([("Easy", "#3fb950"), ("Medium", "#d29922"), ("Hard", "#f85149")]):
        y = 78 + i * 40
        w = int(200 * min(1, stats["count"][k] / GOALS[k]))
        rows += (f'<text x="560" y="{y}" fill="#8b949e" font-size="12">{k.upper()}</text>'
                 f'<rect x="560" y="{y + 8}" width="200" height="10" rx="5" fill="#21262d"/>'
                 f'<rect x="560" y="{y + 8}" width="0" height="10" rx="5" fill="{col}">'
                 f'<animate attributeName="width" from="0" to="{w}" dur="1.4s" begin="{0.2 * i}s" fill="freeze"/></rect>'
                 f'<text x="780" y="{y + 17}" fill="#c9d1d9" font-size="12" text-anchor="end">{stats["count"][k]}</text>')
    stars = "".join(
        f'<circle cx="{x}" cy="{y}" r="1.5" fill="#70a5fd"><animate attributeName="opacity" values="0.1;1;0.1" '
        f'dur="{d}s" repeatCount="indefinite"/></circle>'
        for x, y, d in [(500, 30, 2.1), (520, 200, 3.0), (800, 40, 2.6), (40, 215, 3.4), (300, 28, 2.9), (790, 205, 2.3)])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="240" viewBox="0 0 820 240" font-family="Fira Code, Consolas, monospace">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1117"/><stop offset="1" stop-color="#1a1033"/></linearGradient>
<linearGradient id="xp" x1="0" x2="1"><stop offset="0" stop-color="#70a5fd"/><stop offset="1" stop-color="#bf91f3"/></linearGradient>
</defs>
<rect x="1" y="1" width="818" height="238" rx="16" fill="url(#bg)" stroke="#30363d"/>
{stars}
<text x="30" y="40" fill="#70a5fd" font-size="13" letter-spacing="4">LEETCODE QUEST</text>
<text x="30" y="82" fill="#ffffff" font-size="32" font-weight="700">{PLAYER_NAME}</text>
<text x="30" y="110" fill="#bf91f3" font-size="16">LVL {stats["level"]}  |  {rank.upper()}</text>
<rect x="30" y="128" width="{bar_w}" height="16" rx="8" fill="#21262d"/>
<rect x="30" y="128" width="0" height="16" rx="8" fill="url(#xp)">
<animate attributeName="width" from="0" to="{int(bar_w * frac)}" dur="1.6s" fill="freeze"/></rect>
<text x="30" y="166" fill="#8b949e" font-size="12">{stats["xp"]} XP  -  {goal}</text>
{rows}
<line x1="30" y1="190" x2="790" y2="190" stroke="#30363d"/>
<text x="30" y="218" fill="#c9d1d9" font-size="14">SOLVED <tspan fill="#70a5fd">{stats["total"]}</tspan>     STREAK <tspan fill="#f0883e">{stats["cur"]}d</tspan>     BEST <tspan fill="#f0883e">{stats["best"]}d</tspan></text>
</svg>
'''


def main():
    problems = collect()
    count = Counter(p["diff"] for p in problems)
    total = len(problems)
    xp = sum(XP[p["diff"]] for p in problems)
    days = {p["date"] for p in problems if p["date"]}
    cur, best = streaks(days)
    rank, nxt = rank_info(xp)
    level = int(math.sqrt(xp / 10)) + 1
    langs = Counter(l for p in problems for l in p["langs"])
    stats = dict(count=count, total=total, xp=xp, cur=cur, best=best, rank=rank, next=nxt, level=level)

    # ---- player block
    if nxt:
        span, into = nxt[0] - rank[0], xp - rank[0]
        filled = int(20 * into / span)
        bar = f"[{'█' * filled}{'░' * (20 - filled)}] {into}/{span} XP  ->  {nxt[1]} {nxt[2]}"
    else:
        bar = f"[{'█' * 20}] MAX RANK"
    player = (
        "| 🟢 Easy | 🟡 Medium | 🔴 Hard | ⭐ Total XP | 🔥 Streak | 🏅 Best streak |\n"
        "|:---:|:---:|:---:|:---:|:---:|:---:|\n"
        f"| **{count['Easy']}** | **{count['Medium']}** | **{count['Hard']}** | **{xp}** | **{cur}d** | **{best}d** |\n\n"
        f"```text\nLEVEL {level} · {rank[1]} {rank[2]}\n{bar}\n```")

    # ---- achievements
    ach = [
        ("🩸", "First Blood", "Solve your first problem", total >= 1),
        ("🔥", "Warm-Up", "Solve 10 problems", total >= 10),
        ("🗡️", "Dungeon Crawler", "Solve 50 problems", total >= 50),
        ("💯", "Centurion", "Solve 100 problems", total >= 100),
        ("👹", "Boss Slayer", "Defeat your first Hard problem", count["Hard"] >= 1),
        ("💀", "Hard Mode", "Defeat 10 Hard problems", count["Hard"] >= 10),
        ("⚖️", "Balanced Build", "10+ solved in every difficulty", min(count[k] for k in XP) >= 10),
        ("⚡", "On Fire", "3-day streak", best >= 3),
        ("🚀", "Unstoppable", "7-day streak", best >= 7),
        ("🌙", "Month of Grind", "30-day streak", best >= 30),
        ("🌐", "Polyglot", "Solve in 3+ languages", len(langs) >= 3),
    ]
    got = sum(a[3] for a in ach)
    rows = "\n".join(f"| {a[0] if a[3] else '🔒'} | **{a[1]}** | {a[2]} | {'✅ Unlocked' if a[3] else 'Locked'} |" for a in ach)
    achievements = f"**{got}/{len(ach)} unlocked**\n\n| | Achievement | How to earn | Status |\n|:---:|:---|:---|:---:|\n{rows}"

    # ---- loot (latest solves)
    recent = sorted((p for p in problems if p["date"]), key=lambda p: p["date"], reverse=True)[:8]
    if recent:
        loot = "| Date | Quest | Tier | Weapon |\n|:---|:---|:---:|:---|\n" + "\n".join(
            f"| {p['date']} | [{p['title']}]({quote(p['dir'])}) | {ICON[p['diff']]} {p['diff']} | {', '.join(sorted(p['langs'])) or '-'} |"
            for p in recent)
    else:
        loot = "_No loot yet. Submit a solution on LeetCode and LeetSync will drop it here._"

    # ---- bosses
    bosses = [p for p in problems if p["diff"] == "Hard"]
    boss = "\n".join(f"- 🔴 [{p['title']}]({quote(p['dir'])})" for p in bosses) or \
        "_No boss defeated yet. Pick a 🔴 Hard problem and claim **+60 XP**._"

    # ---- languages
    lang_md = " ".join(
        f"![{l}](https://img.shields.io/badge/{quote(l.replace('-', '--'))}-{n}-70a5fd?style=for-the-badge)"
        for l, n in langs.most_common()) or "_No weapons equipped yet._"

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    for name, content in [("PLAYER", player), ("ACHIEVEMENTS", achievements),
                          ("LOOT", loot), ("BOSS", boss), ("LANGS", lang_md)]:
        text = replace_block(text, name, content)
    readme.write_text(text, encoding="utf-8")

    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / "player-card.svg").write_text(build_svg(stats), encoding="utf-8")
    print(f"Solved {total} | XP {xp} | Level {level} | {rank[1]} | streak {cur}/{best}")


if __name__ == "__main__":
    main()
