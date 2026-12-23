"""Draw stats.svg: the last year of contributions as grain, in the style of the portfolio. Standard library only."""
import json, os, urllib.request
from collections import Counter
from html import escape

USER = "codezeroexe"
QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar {
      totalContributions
      weeks { contributionDays { weekday contributionCount } }
    } }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
  }
}"""
INK, RED, QUIET, FAINT = "#ededed", "#f5141d", "#a1a1a1", "#333333"
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
CELL = 4  # a day is four cells by four
W, TOP = 880, 44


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


def render(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-53:]
    most = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=0) or 1
    size = CELL * 4
    left = (W - len(weeks) * size) // 2
    paths = {INK: [], RED: [], FAINT: []}
    for i, week in enumerate(weeks):
        for day in week["contributionDays"]:
            x, y, n = left + i * size, TOP + day["weekday"] * size, day["contributionCount"]
            if not n:
                paths[FAINT].append(f"M{x} {y}h{CELL - 1}v{CELL - 1}h-{CELL - 1}z")
                continue
            light = 0.18 + 0.82 * (n / most) ** 0.5
            colour = RED if light > 0.8 else INK
            for r in range(4):
                for c in range(4):
                    if light > (BAYER[r][c] + 0.5) / 16:
                        paths[colour].append(f"M{x + c * CELL} {y + r * CELL}h{CELL - 1}v{CELL - 1}h-{CELL - 1}z")

    sizes = Counter()
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    langs = ", ".join(name for name, _ in sizes.most_common(4))
    font = open("assets/geist.b64").read().strip()
    height = TOP + 7 * size + 16
    said = f"{cal['totalContributions']} contributions in the last year"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="{escape(said)}">'
        f"<style>@font-face{{font-family:G;src:url(data:font/woff2;base64,{font})}}text{{font:500 17px G,system-ui,sans-serif;letter-spacing:-.02em}}</style>"
        f'<rect width="{W}" height="{height}" fill="#000"/><rect x=".5" y=".5" width="{W - 1}" height="{height - 1}" fill="none" stroke="#2e2e2e"/>'
        f'<text x="20" y="29" fill="{INK}">{escape(said)}</text>'
        f'<text x="{W - 20}" y="29" fill="{QUIET}" text-anchor="end">{escape(langs)}</text>'
        + "".join(f'<path fill="{colour}" d="{"".join(d)}"/>' for colour, d in paths.items())
        + "</svg>\n"
    )


if __name__ == "__main__":
    open("assets/stats.svg", "w").write(render(fetch()))
