"""Draws a snake that eats my contribution graph. It is 3 blocks long, plus one per day of my current streak.

In GitHub Actions:  python scripts/snake.py <user> <out-dir>      (needs GITHUB_TOKEN)
With saved data:    python scripts/snake.py <user> <out-dir> data.json
"""
import json, os, sys, urllib.request

QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
COLORS = dict(cells=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"], snake="#ff6fb5", head="#ff9ccc",
              eye="#0d1117", text="#e6edf3", dim="#8b949e", card="#0d1117", border="#30363d")
CELL, SIZE, TOP, STEP = 15, 11, 52, 0.09  # grid pitch, square size, header height, seconds per block


def load(user, path=None):
    if path:
        data = json.load(open(path, encoding="utf-8"))
    else:
        body = json.dumps({"query": QUERY, "variables": {"u": user}}).encode()
        req = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
        data = json.load(urllib.request.urlopen(req, timeout=30))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def current_streak(days):
    counts = [d["contributionCount"] for d in days]
    if counts and counts[-1] == 0:
        counts.pop()  # today isn't over yet
    n = 0
    while counts and counts.pop() > 0:
        n += 1
    return n


def route(food):
    """Visit every square with contributions, nearest first, then go home around the edge."""
    start = (-2, 3)
    path, pos, left = [start], start, set(food)

    def go(to):
        nonlocal pos
        while pos[0] != to[0]:
            pos = (pos[0] + (1 if to[0] > pos[0] else -1), pos[1]); path.append(pos)
        while pos[1] != to[1]:
            pos = (pos[0], pos[1] + (1 if to[1] > pos[1] else -1)); path.append(pos)

    while left:
        go(min(left, key=lambda c: (abs(c[0] - pos[0]) + abs(c[1] - pos[1]), c)))
        left -= set(path)
    go((pos[0], 7)); go((-2, 7)); go(start)
    return path


def draw(cal):
    t, weeks = COLORS, cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    streak = current_streak(days)
    grid = {(x, d["weekday"]): LEVELS.index(d["contributionLevel"]) for x, w in enumerate(weeks) for d in w["contributionDays"]}
    path = route([c for c, level in grid.items() if level])
    length, steps = 3 + min(streak, 30), len(path) - 1
    total = steps * STEP
    ox, width, height = 40, len(weeks) * CELL + 56, TOP + 8 * CELL + 10
    xy = lambda c: (ox + c[0] * CELL, TOP + c[1] * CELL)

    eaten = {}
    for i, c in enumerate(path):
        eaten.setdefault(c, i)
    css, cells = [], []
    for c, level in sorted(grid.items()):
        x, y = xy(c); cls = ""
        if level:
            p = eaten[c] / steps * 100
            css.append(f"@keyframes e{c[0]}_{c[1]}{{0%,{p:.2f}%{{fill:{t['cells'][level]}}}{p + .01:.2f}%,99%{{fill:{t['cells'][0]}}}}}")
            cls = f' style="animation:e{c[0]}_{c[1]} {total:.2f}s linear infinite"'
        cells.append(f'<rect x="{x}" y="{y}" width="{SIZE}" height="{SIZE}" rx="2" fill="{t["cells"][level]}"{cls}/>')

    corners = [0] + [i for i in range(1, steps) if (path[i][0] - path[i-1][0], path[i][1] - path[i-1][1]) != (path[i+1][0] - path[i][0], path[i+1][1] - path[i][1])] + [steps]
    css.append("@keyframes go{" + "".join(f"{i / steps * 100:.2f}%{{transform:translate({xy(path[i])[0]}px,{xy(path[i])[1]}px)}}" for i in corners) + "}")
    css.append(f".s{{animation:go {total:.2f}s linear infinite}}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.s{{display:none}}}}")
    body = []
    for k in reversed(range(length)):
        pad = 0 if k == 0 else min(2.5, .4 + k * 2 / length)
        s = SIZE - 2 * pad
        face = f'<rect x="3" y="3" width="2" height="2" fill="{t["eye"]}"/><rect x="7" y="3" width="2" height="2" fill="{t["eye"]}"/>' if k == 0 else ""
        body.append(f'<g class="s" style="animation-delay:{k * STEP - total:.2f}s"><rect x="{pad:.2f}" y="{pad:.2f}" width="{s:.2f}" height="{s:.2f}" rx="3" fill="{t["head"] if k == 0 else t["snake"]}"/>{face}</g>')

    left = f"\U0001F525 {streak}-day streak" if streak else "\U0001F4A4 no streak right now, the snake is hungry"
    font = "font-family=\"ui-monospace,SFMono-Regular,Menlo,Consolas,monospace\""
    label = f"Contribution snake. {streak}-day streak. {cal['totalContributions']} contributions in the last year."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{label}"><style>{"".join(css)}</style>'
            f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>'
            f'<text x="{ox}" y="32" {font} font-size="16" font-weight="700" fill="{t["text"]}">{left}</text>'
            f'<text x="{width - 20}" y="32" text-anchor="end" {font} font-size="13" fill="{t["dim"]}">{cal["totalContributions"]} snacks this year \u00b7 snake length {length}</text>'
            + "".join(cells) + "".join(body) + "</svg>")


if __name__ == "__main__":
    user, out = sys.argv[1], sys.argv[2]
    calendar = load(user, sys.argv[3] if len(sys.argv) > 3 else None)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "snake.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(draw(calendar))
