"""Draw the fastfetch card in the Nihilum style, with live GitHub numbers. Standard library only."""
import json, math, os, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape as _escape

USER = "codezeroexe"

# Yours to edit. The words are the portfolio's. {uptime} is filled in with the age of the account.
ABOUT = [
    ("OS", "Human, AI/ML edition"),
    ("Host", "Macbook Air (M4)"),
    ("Kernel", "Rust"),
    ("Uptime", "{uptime} on GitHub"),
    ("Shell", "zsh"),
    ("DE","macOS 27.4"),
    ("Terminal","Ghostty"),
    ("Agents", "Claude Code, Pi, OpenCode, Goose"),
    ("CPU","Brain (1 Core) @ 3am boost"),
    ("GPU","ADHD(Caffeine Overclocked)"),
    ("Front end", "TypeScript, React, Next.js, WebGL"),
    ("Back end", "Rust, Java, C#, Node.js, Swift"),
    ("Display", "Android, macOS, Windows, Web"),
    ("Battery", "3% (Redbull on the way)"),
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

INK, PAPER, RED, DEEP, BLUE, WHITE = "#0B0A0B", "#ECEAEB", "#E5301F", "#1F5C96", "#8FB8DE", "#fff"
QUIET, LINE = "#676466", "#0B0A0B29"
DAY = 16  # the space a day takes in the year
PAD, LABEL = 20, 10  # card padding, characters kept for the labels

# The Void mark, set in characters.
VOID = r"""
                :=+*#%%%%%%%%%%%%%%%%##################*+:
             -*%%%%%%%%%%%%%%%%%%%########################+
           +%%%%%%%%%%%%%%%%%%%#########################**+-
         =%%%%%%%%%%%%%%%%*=:       .-*##############*+=: .:
        *%%%%%%%%%%%%%%#=              +##########*=: :-+**=
       #%%%%%%%%%%%%%%*.               :#######*+: -+******.
      #%%%%%%%%%%%%%%+                 =#####*+. =********=
     +%%%%%%%%%%%%##=  -:              *##***: =**********.
    .%%%%%%%%%%####= .*#-             =****+ :***********=
    +%%%%%%%######= :##*             :****= -************.
   :%%%%%%#######= =###:             +***= =************=
   +%%%#########= +###+             :***- =************+.
  :%###########- +####.             ***: =***********++=
  +##########*:.*####=             -*+  =*********+++++.
 :##########= -#####*              ::  -*******+++++++-
 +########= :+######=                 =*****+++++++++=
:######+- :+#####***:               .+****++++++++++=
+##+-: :=*#####*****=              -+**++++++++++++=
:. :=*######*********+:.       :-=**++++++++++++++:
-*#######*************************++++++++++++++-
 +#####************************++++++++++++++-:
  :+************************+++++++++++==-:.
"""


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


def sign(x, y, width):
    """The Void mark. A light passes over it."""
    rows = VOID.strip("\n").split("\n")
    font = width / 60 / 0.6
    text = "".join(f'<text x="{x:g}" y="{y + (i + 0.8) * font:.1f}">{escape(row)}</text>' for i, row in enumerate(rows))
    height, band = len(rows) * font, width * 0.5
    return (
        f'<defs><linearGradient id="b"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<mask id="m" maskUnits="userSpaceOnUse" x="{x}" y="{y:g}" width="{width}" height="{height:g}"><rect class="light" x="{x + width / 2 - band / 2:g}" y="{y:g}" width="{band:g}" height="{height:g}" fill="url(#b)"/></mask>'
        f'<g id="s" font-size="{font:.3f}">{text}</g></defs>'
        f'<use href="#s" fill="{RED}"/><g mask="url(#m)"><use href="#s" fill="{WHITE}"/></g>'
    ), height


def listing(rows, x, y, step, adv, right):
    """Label and value, with a hairline under each row."""
    return "".join(
        f'<text x="{x:g}" y="{y + i * step:g}" fill="{QUIET}">{escape(label)}</text>'
        f'<text x="{x + LABEL * adv + adv:g}" y="{y + i * step:g}">{escape(value)}</text>'
        + (f'<path d="M{x} {y + i * step + 7.5:g}H{right}" stroke="{LINE}"/>' if i < len(rows) - 1 else "")
        for i, (label, value) in enumerate(rows)
    )


def numbers(rows, x, y, width, columns):
    """The short numbers, large."""
    out = []
    for i, (label, value) in enumerate(rows):
        n, _, word = value.partition(" ")
        cx, cy = x + i % columns * width / columns, y + i // columns * 104
        out.append(
            f'<text class="n" x="{cx:g}" y="{cy + 34:g}" font-size="34">{escape(n)}</text>'
            f'<text x="{cx:g}" y="{cy + 58:g}" font-size="13">{escape(label)}</text>'
            f'<text x="{cx:g}" y="{cy + 75:g}" font-size="13" fill="{QUIET}">{escape(word)}</text>'
        )
    return "".join(out)


def year(cal, x, y, count):
    """The busier the day, the larger its square."""
    most = max((d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]), default=0) or 1
    paths = {BLUE: [], WHITE: []}
    for i, week in enumerate(cal["weeks"][-count:]):
        for day in week["contributionDays"]:
            n = day["contributionCount"]
            side = round(5 + 9 * (n / most) ** 0.5) if n else 2
            gap = (DAY - side) / 2
            paths[WHITE if n else BLUE].append(f"M{x + i * DAY + gap:g} {y + day['weekday'] * DAY + gap:g}h{side}v{side}h-{side}z")
    return "".join(f'<path fill="{colour}" d="{"".join(d)}"/>' for colour, d in paths.items())


def swatches(x, y):
    """Fastfetch's colour blocks: the palette."""
    return "".join(f'<rect x="{x + i * 24}" y="{y}" width="24" height="16" fill="{c}"/>' for i, c in enumerate((RED, DEEP, BLUE, PAPER, WHITE)))


def render(user, wide):
    about, short, long = facts(user)
    cal = user["contributionsCollection"]["contributionCalendar"]
    W, size, step = (880, 15, 25) if wide else (440, 13.5, 24)
    adv = size * 0.6
    box = lambda y, h, fill, w=W: f'<rect y="{y:g}" width="{w}" height="{h:g}" fill="{fill}"/>'
    title = lambda x, y: f'<text class="n" x="{x}" y="{y}" font-size="{26 if wide else 24}">{escape(USER + "@github")}</text>'
    out = [box(0, 52, INK), f'<text x="{PAD}" y="33" fill="{WHITE}"><tspan fill="{BLUE}">$</tspan>{escape(" fastfetch")}</text>']
    y = 52
    if wide:
        left, tall = 330, 60 + step * (len(about) + len(long)) + 34
        art, high = sign(PAD, 0, left - 2 * PAD)
        out += [box(y, tall, INK, left), f'<g transform="translate(0 {y + (tall - high) / 2:g})">{art}</g>', title(left + 28, y + 42)]
        out += [listing(about + long, left + 28, y + 76, step, adv, W - PAD)]
        y += tall
        out += [f'<path d="M0 {y + .5}h{W}" stroke="{LINE}"/>', numbers(short, PAD, y + 24, W - 2 * PAD, len(short))]
        y += 120
    else:
        art, high = sign(PAD + 30, 0, W - 2 * PAD - 60)
        out += [box(y, high + 72, INK), f'<g transform="translate(0 {y + 36})">{art}</g>']
        y += high + 72
        out += [title(PAD, y + 42), listing(about + long, PAD, y + 76, step, adv, W - PAD)]
        y += 60 + step * (len(about) + len(long)) + 34
        out += [f'<path d="M0 {y + .5}h{W}" stroke="{LINE}"/>', numbers(short, PAD, y + 24, W - 2 * PAD, 3)]
        y += 14 + 104 * -(-len(short) // 3)
    weeks = min(len(cal["weeks"]), (W - 2 * PAD) // DAY)
    n = cal["totalContributions"]
    said = f"{n} contributions in the last year"
    tall = 82 + 7 * DAY + 22
    out += [
        box(y, tall, DEEP),
        f'<text x="{PAD}" y="{y + 52}" fill="{WHITE}"><tspan class="n" font-size="34">{n}</tspan>{escape("  contributions in the last year")}</text>',
        year(cal, PAD, y + 78, weeks),
    ]
    y += tall
    out += [
        box(y, 56, INK),
        f'<text x="{PAD}" y="{y + 33}" fill="{BLUE}">$</text><rect class="cursor" x="{PAD + 2 * adv:g}" y="{y + 19}" width="{adv:g}" height="18" fill="{RED}"/>',
        swatches(W - PAD - 5 * 24, y + 20),
    ]
    H = round(y + 56)
    mono, wordmark = (open(f"assets/{f}.b64").read().strip() for f in ("geist-mono", "nihilum"))
    said = ". ".join([f"fastfetch for {USER}"] + [f"{a}: {b}" for a, b in about + short + long] + [said])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{_escape(said)}">'
        f"<style>@font-face{{font-family:G;src:url(data:font/woff2;base64,{mono})}}@font-face{{font-family:N;src:url(data:font/woff2;base64,{wordmark})}}"
        f"svg{{font:500 {size}px G,ui-monospace,Menlo,Consolas,monospace}}.n{{font-family:N,sans-serif;font-weight:400}}"
        f".light{{animation:l 7s cubic-bezier(.45,0,.55,1) infinite}}@keyframes l{{0%{{transform:translateX(-340px)}}70%,to{{transform:translateX(340px)}}}}"
        f".cursor{{animation:c 1.1s steps(2,jump-none) infinite}}@keyframes c{{to{{opacity:0}}}}"
        f"@media(prefers-reduced-motion:reduce){{.light,.cursor{{animation:none}}}}</style>"
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/><g fill="{INK}">{"".join(out)}</g></svg>\n'
    )


if __name__ == "__main__":
    user = fetch()
    open("assets/fastfetch.svg", "w").write(render(user, wide=True))
    open("assets/fastfetch-narrow.svg", "w").write(render(user, wide=False))
