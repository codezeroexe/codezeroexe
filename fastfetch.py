"""Draw the fastfetch card in the style of the portfolio, with live GitHub numbers. Standard library only."""
import json, math, os, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape as _escape

USER = "codezeroexe"

# Yours to edit. The words are the portfolio's. {uptime} is filled in with the age of the account.
ABOUT = [
    ("OS", "Intelligent software"),
    ("Host", "Pune, from Kerala"),
    ("Kernel", "AI and cybersecurity, Symbiosis"),
    ("Uptime", "{uptime} on GitHub"),
    ("Shell", "From the model to the last pixel"),
    ("AI", "Python, TensorFlow, scikit-learn, MLX"),
    ("Agents", "Claude Code, Pi, OpenCode, Goose"),
    ("Front end", "TypeScript, React, Next.js, WebGL"),
    ("Apps", "Swift, SwiftUI, Kotlin, Electron"),
    ("Back end", "Rust, Java, C#, Node.js, FastAPI"),
    ("Display", "Quality design, down to the details"),
    ("Power", "Quick, quiet and clear"),
    ("Running", "Ultron, Dithergrain, Interlude, Ostra"),
    ("Network", "srhxri.runs-on.dev"),
    ("Status", "Open to work"),
]

QUERY = """query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false,
                  orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name pushedAt stargazerCount forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}"""

INK, RED, QUIET, FAINT, LINE = "#ededed", "#f5141d", "#a1a1a1", "#333333", "#2e2e2e"
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
CELL = 4  # a day is four cells by four
PAD, LABEL = 20, 10  # card padding, characters kept for the labels


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def escape(s):  # SVG collapses normal spaces
    return _escape(s).replace(" ", "\u00a0")


def plural(n, word):
    return f"{n} {word}{'s' * (n != 1)}"


def since(ts):
    return (datetime.now(timezone.utc) - datetime.fromisoformat(ts.replace("Z", "+00:00"))).days


def streaks(cal):
    """(current, longest) runs of days with a contribution. Today may still be empty."""
    days = {date.fromisoformat(d["date"]): d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
    longest = run = 0
    for day in sorted(days):
        run = run + 1 if days[day] else 0
        longest = max(longest, run)
    day = max(days)
    if not days[day]:
        day -= timedelta(days=1)
    current = 0
    while days.get(day):
        current, day = current + 1, day - timedelta(days=1)
    return current, longest


def facts(user):
    """The three lists of (label, value): about, short numbers, longer ones."""
    repos, count = user["repositories"]["nodes"], user["repositories"]["totalCount"]
    mine = user["contributionsCollection"]
    age = since(user["createdAt"])
    uptime = f"{plural(age // 365, 'year')}, {plural(age % 365 // 30, 'month')}"
    about = [(label, value.format(uptime=uptime)) for label, value in ABOUT]

    stars, forks = sum(r["stargazerCount"] for r in repos), sum(r["forkCount"] for r in repos)
    short = [
        ("Repos", count, "public"),
        ("Stars", stars, "earned"),
        ("Forks", forks, ""),
        ("Followers", user["followers"]["totalCount"], ""),
        ("Commits", mine["totalCommitContributions"], "this year"),
        ("PRs", mine["totalPullRequestContributions"], ""),
        ("Issues", mine["totalIssueContributions"], ""),
    ]
    short = [(label, f"{n} {word}".strip()) for label, n, word in short if n]  # a zero says nothing

    sizes = Counter()
    for r in repos:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] += e["size"]
    total = sum(sizes.values()) or 1
    langs = [f"{name} {size * 100 // total}%" for name, size in sizes.most_common(3)]
    while len(", ".join(langs)) > 38:
        langs.pop()
    top = max(repos, key=lambda r: r["stargazerCount"])
    now, best = streaks(mine["contributionCalendar"])
    last = next(r for r in repos if r["name"] != USER)  # this card pushes to its own repository
    pushed = since(last["pushedAt"])
    long = [
        ("Streak", f"{plural(now, 'day')} (best {best})"),
        ("Top repo", f"{top['name']} ({plural(top['stargazerCount'], 'star')})"),
        ("Last push", f"{last['name']}, {plural(pushed, 'day') + ' ago' if pushed else 'today'}"),
        ("Top langs", ", ".join(langs)),
        ("Updated", datetime.now(timezone.utc).strftime("%Y-%m-%d")),
    ]
    return about, short, long


def sign(x, y, size, cols=56):
    """The portfolio's sign, a circle with a stroke through it, set in characters. A light passes over it."""
    adv = size / cols
    font = adv / 0.6
    rows = round(size / font)
    ramp = " .:-=+*#%@"
    lines = []
    for r in range(rows):
        line = ""
        for c in range(cols):
            hit = 0
            for sy in range(4):
                for sx in range(4):
                    u, v = ((c + (sx + 0.5) / 4) / cols * 2 - 1) * 0.84, ((r + (sy + 0.5) / 4) / rows * 2 - 1) * 0.84
                    across = (u + v) / math.sqrt(2)
                    along, ring = (u - v) / math.sqrt(2), math.hypot(u, v)
                    if abs(across) < 0.105 and abs(along) < 1:
                        hit += 1
                    elif abs(across) > 0.2 and 0.54 < ring < 0.76:
                        hit += 0.72 if across < 0 else max(0.16, 0.72 - across * 0.8)
            line += ramp[min(9, round(hit / 16 * 9))]
        lines.append(line.rstrip())
    text = "".join(f'<text x="{x:g}" y="{y + (i + 0.8) * font:.1f}">{escape(l)}</text>' for i, l in enumerate(lines) if l)
    band = size * 0.55
    return (
        f'<defs><linearGradient id="b" gradientTransform="rotate(0)"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<mask id="m" maskUnits="userSpaceOnUse" x="{x}" y="{y}" width="{size}" height="{size}"><g transform="rotate(45 {x + size / 2:g} {y + size / 2:g})"><rect class="light" x="{x + size / 2 - band / 2:g}" y="{y - size / 2:g}" width="{band:g}" height="{size * 2}" fill="url(#b)"/></g></mask>'
        f'<g id="s" font-size="{font:.3f}">{text}</g></defs>'
        f'<use href="#s" fill="#b4b4b4"/><g mask="url(#m)"><use href="#s" fill="#fff"/></g>'
    )


def listing(rows, x, y, step, adv):
    return "".join(
        f'<text x="{x:g}" y="{y + i * step:g}" fill="{QUIET}">{escape(label)}</text>'
        f'<text x="{x + LABEL * adv + adv:g}" y="{y + i * step:g}">{escape(value)}</text>'
        for i, (label, value) in enumerate(rows)
    )


def year(cal, x, y, count):
    """Days as grain: the busier the day, the denser, and the busiest in red."""
    most = max((d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]), default=0) or 1
    dot = f"h{CELL - 1}v{CELL - 1}h-{CELL - 1}z"
    paths = {INK: [], RED: [], FAINT: []}
    for i, week in enumerate(cal["weeks"][-count:]):
        for day in week["contributionDays"]:
            dx, dy, n = x + i * CELL * 4, y + day["weekday"] * CELL * 4, day["contributionCount"]
            if not n:
                paths[FAINT].append(f"M{dx} {dy}{dot}")
                continue
            light = 0.18 + 0.82 * (n / most) ** 0.5
            paths[RED if light > 0.8 else INK] += [
                f"M{dx + c * CELL} {dy + r * CELL}{dot}"
                for r in range(4) for c in range(4) if light > (BAYER[r][c] + 0.5) / 16
            ]
    return "".join(f'<path fill="{colour}" d="{"".join(d)}"/>' for colour, d in paths.items())


def swatches(x, y):
    """Fastfetch's colour blocks, as six steps of grain and the red."""
    out = []
    for i in range(7):
        light = (i + 1) / 6
        d = "".join(
            f"M{x + (i * 8 + c) * CELL} {y + r * CELL}h{CELL}v{CELL}h-{CELL}z"
            for r in range(4) for c in range(8) if light > (BAYER[r][c % 4] + 0.5) / 16
        )
        out.append(f'<path fill="{RED if i == 6 else INK}" shape-rendering="crispEdges" d="{d}"/>')
    return "".join(out)


def render(user, wide):
    about, short, long = facts(user)
    cal = user["contributionsCollection"]["contributionCalendar"]
    W, size, step = (880, 15, 23) if wide else (440, 13.5, 22)
    adv = size * 0.6
    rule = lambda y: f'<path d="M0 {y - .5}h{W}" stroke="{LINE}"/>'
    title = lambda x, y: f'<text x="{x}" y="{y}" fill="{RED}">{escape(USER + "@github")}</text>'
    out = [f'<text x="{PAD}" y="{PAD + 14}"><tspan fill="{QUIET}">$</tspan>{escape(" fastfetch")}</text>', rule(52)]
    y = 52
    if wide:
        right = 350
        out += [sign(PAD, y + 52, 292), title(right, y + 36), listing(about, right, y + 36 + step + 4, step, adv)]
        y += 36 + step * (len(about) + 1) + 8
        out += [rule(y), listing(short, PAD, y + 34, step, adv), listing(long, right, y + 34, step, adv)]
        y += 34 + step * max(len(short), len(long)) + 2
    else:
        out += [sign(90, y + 24, 260), title(PAD, y + 326), listing(about, PAD, y + 326 + step + 4, step, adv)]
        y += 326 + step * (len(about) + 1) + 8
        out += [rule(y), listing(short + long, PAD, y + 34, step, adv)]
        y += 34 + step * len(short + long) + 2
    weeks = min(len(cal["weeks"]), (W - 2 * PAD) // (CELL * 4))
    said = f"{cal['totalContributions']} contributions in the last year"
    out += [rule(y), f'<text x="{PAD}" y="{y + 32}">{escape(said)}</text>', year(cal, PAD, y + 50, weeks)]
    y += 50 + 7 * CELL * 4 + 16
    out += [
        rule(y),
        f'<text x="{PAD}" y="{y + 33}" fill="{QUIET}">$</text><rect class="cursor" x="{PAD + 2 * adv:g}" y="{y + 19}" width="{adv:g}" height="18" fill="{RED}"/>',
        swatches(W - PAD - 7 * 8 * CELL, y + 20),
    ]
    H = y + 56
    font = open("assets/geist-mono.b64").read().strip()
    said = ". ".join([f"fastfetch for {USER}"] + [f"{a}: {b}" for a, b in about + short + long] + [said])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{_escape(said)}">'
        f"<style>@font-face{{font-family:G;src:url(data:font/woff2;base64,{font})}}"
        f"svg{{font:500 {size}px G,ui-monospace,Menlo,Consolas,monospace}}"
        f".light{{animation:l 7s cubic-bezier(.45,0,.55,1) infinite}}@keyframes l{{0%{{transform:translateX(-340px)}}70%,to{{transform:translateX(340px)}}}}"
        f".cursor{{animation:c 1.1s steps(2,jump-none) infinite}}@keyframes c{{to{{opacity:0}}}}"
        f"@media(prefers-reduced-motion:reduce){{.light,.cursor{{animation:none}}}}</style>"
        f'<rect width="{W}" height="{H}" fill="#000"/><g fill="{INK}">{"".join(out)}</g>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{LINE}"/></svg>\n'
    )


if __name__ == "__main__":
    user = fetch()
    open("assets/fastfetch.svg", "w").write(render(user, wide=True))
    open("assets/fastfetch-narrow.svg", "w").write(render(user, wide=False))
