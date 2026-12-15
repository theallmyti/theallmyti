#!/usr/bin/env python3
"""Comic-book GitHub profile cards. Stdlib only.

Usage:
  GITHUB_TOKEN=... python scripts/comic.py            # live data
  python scripts/comic.py --demo demo.json            # offline preview
Writes assets/comic-*.svg
"""
import base64, datetime as dt, json, math, os, sys, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("COMIC_USER", "theallmyti")
TAGLINE = "AI & backend dev. Building AI agents and self-hosted systems!"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")

INK, YEL, PAPER, PINK, CYAN, SKY = "#111", "#FFD23F", "#FFF6E0", "#FF3D7F", "#1FB6E8", "#9AD8F5"
SFX = ["ZAP!", "KRAK!", "WHAM!", "POW!", "BOOM!"]

# ---------- data ----------
Q = """query($login:String!){user(login:$login){
 name login createdAt bio avatarUrl(size:400)
 followers{totalCount}
 pullRequests{totalCount}
 repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100,orderBy:{field:STARGAZERS,direction:DESC}){
   totalCount nodes{name description stargazerCount primaryLanguage{name}}}
 pinnedItems(first:3,types:REPOSITORY){nodes{... on Repository{name description stargazerCount primaryLanguage{name}}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}
}}"""


def fetch():
    tok = os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": Q, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {tok}", "User-Agent": "comic-readme"})
    d = json.load(urllib.request.urlopen(req))
    if "errors" in d:
        sys.exit(d["errors"])
    u = d["data"]["user"]
    days = [x for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for x in w["contributionDays"]]
    longest = cur = 0
    for x in days:
        cur = cur + 1 if x["contributionCount"] > 0 else 0
        longest = max(longest, cur)
    repos = u["repositories"]["nodes"]
    pinned = u["pinnedItems"]["nodes"] or repos[:3]
    avatar = urllib.request.urlopen(u["avatarUrl"]).read()
    return {
        "name": u["name"] or u["login"], "login": u["login"],
        "since": u["createdAt"][:4],
        "followers": u["followers"]["totalCount"],
        "prs": u["pullRequests"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "contrib": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "streak": longest,
        "chapters": [{"name": r["name"], "desc": r["description"] or "",
                      "stars": r["stargazerCount"],
                      "lang": (r["primaryLanguage"] or {}).get("name", "")} for r in pinned[:3]],
        "avatar_b64": base64.b64encode(avatar).decode(),
    }

# ---------- helpers ----------
def font_css():
    css = []
    for fam, f in (("Bangers", "Bangers.woff2"), ("Comic Neue", "ComicNeue-Bold.woff2")):
        b = base64.b64encode(open(os.path.join(ROOT, "fonts", f), "rb").read()).decode()
        css.append(f"@font-face{{font-family:'{fam}';font-weight:400 700;src:url(data:font/woff2;base64,{b}) format('woff2')}}")
    css.append(".h{font-family:Bangers,Impact,sans-serif;letter-spacing:1px}"
               ".b{font-family:'Comic Neue','Comic Sans MS',cursive;font-weight:700}")
    return "<style>" + "".join(css) + "</style>"


def k(n):
    return f"{n/1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)


def wrap(text, width):
    out, line = [], ""
    for w in text.split():
        if len(line) + len(w) + 1 > width and line:
            out.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    if line:
        out.append(line)
    return out


def sunburst(cx, cy, r, n, color, clip):
    rays = []
    for i in range(n):
        a1, a2 = 2 * math.pi * i / n, 2 * math.pi * (i + 0.5) / n
        rays.append(f"M{cx},{cy}L{cx+r*math.cos(a1):.1f},{cy+r*math.sin(a1):.1f}"
                    f"L{cx+r*math.cos(a2):.1f},{cy+r*math.sin(a2):.1f}Z")
    return f'<path d="{"".join(rays)}" fill="{color}" clip-path="url(#{clip})"/>'


def starburst(cx, cy, ro, ri, n=12):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = math.pi * i / n - math.pi / 2
        pts.append(f"{cx+r*math.cos(a):.1f},{cy+r*math.sin(a):.1f}")
    return " ".join(pts)


DOTS = ('<pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse">'
        '<circle cx="4" cy="4" r="1.3" fill="#000" opacity=".12"/></pattern>')


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{w}" height="{h}" viewBox="0 0 {w} {h}">{font_css()}<defs>{DOTS}</defs>{body}</svg>')

# ---------- cards ----------
def cover(d):
    W, H = 860, 440
    year = dt.date.today().year
    issue = year - int(d["since"]) + 1
    chs = " · ".join(c["name"].upper() for c in d["chapters"])
    bub = wrap(TAGLINE.upper(), 26)
    cy = 172
    by = cy - (len(bub) - 1) * 13 + 6
    bubble_txt = "".join(f'<text x="205" y="{by+i*26}" text-anchor="middle" class="b" font-size="19" fill="{INK}">{escape(l)}</text>' for i, l in enumerate(bub))
    return svg(W, H, f"""
<defs><clipPath id="pan"><rect x="500" y="100" width="330" height="270"/></clipPath>
<clipPath id="av"><rect x="545" y="130" width="240" height="210"/></clipPath></defs>
<rect x="4" y="4" width="{W-8}" height="{H-8}" rx="10" fill="{PAPER}" stroke="{INK}" stroke-width="6"/>
<rect x="4" y="4" width="{W-8}" height="{H-8}" rx="10" fill="url(#dots)"/>
<path d="M7,14 a8,8 0 0 1 8,-8 H{W-15} a8,8 0 0 1 8,8 V92 H7Z" fill="{YEL}" stroke="{INK}" stroke-width="5"/>
<text x="26" y="34" class="h" font-size="18" fill="{INK}">@{escape(d['login'].upper())} PRESENTS</text>
<text x="30" y="80" class="h" font-size="50" fill="#fff" stroke="{INK}" stroke-width="7" paint-order="stroke" transform="skewX(-8)">{escape(d['name'].upper())}</text>
<rect x="{W-170}" y="18" width="146" height="64" fill="#fff" stroke="{INK}" stroke-width="4"/>
<text x="{W-97}" y="39" text-anchor="middle" class="h" font-size="18" fill="{INK}">ISSUE</text>
<text x="{W-97}" y="66" text-anchor="middle" class="h" font-size="30" fill="{PINK}" stroke="{INK}" stroke-width="1">#{issue}</text>
<text x="{W-97}" y="78" text-anchor="middle" class="b" font-size="10" fill="{INK}">{year} EDITION</text>
<rect x="500" y="100" width="330" height="270" fill="{SKY}"/>
{sunburst(665, 235, 260, 24, "#fff", "pan")}
<rect x="500" y="100" width="330" height="270" fill="none" stroke="{INK}" stroke-width="5"/>
<image x="545" y="130" width="240" height="210" preserveAspectRatio="xMidYMid slice" clip-path="url(#av)" xlink:href="data:image/jpeg;base64,{d['avatar_b64']}"/>
<rect x="545" y="130" width="240" height="210" fill="url(#dots)"/>
<rect x="545" y="130" width="240" height="210" fill="none" stroke="{INK}" stroke-width="4"/>
<ellipse cx="205" cy="{cy}" rx="180" ry="{30 + len(bub)*12}" fill="#fff" stroke="{INK}" stroke-width="4"/>
<path d="M372,{cy-14} L520,{cy+20} L370,{cy+14}Z" fill="#fff" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
<path d="M366,{cy-12} L366,{cy+12}" stroke="#fff" stroke-width="8"/>
{bubble_txt}
<polygon points="{starburst(135, 312, 72, 48, 13)}" fill="{PINK}" stroke="{INK}" stroke-width="4" stroke-linejoin="round" transform="rotate(-8 135 312)"/>
<g transform="rotate(-10 135 312)">
<text x="135" y="312" text-anchor="middle" class="h" font-size="32" fill="#fff" stroke="{INK}" stroke-width="5" paint-order="stroke">★ {k(d['stars'])}</text>
<text x="135" y="340" text-anchor="middle" class="h" font-size="26" fill="{YEL}" stroke="{INK}" stroke-width="4" paint-order="stroke">STARS!</text></g>
<text x="250" y="300" class="h" font-size="22" fill="{INK}">SINCE {d['since']}</text>
<text x="250" y="326" class="b" font-size="15" fill="{INK}">{d['repos']} repos · {d['followers']} followers</text>
<rect x="20" y="384" width="{W-40}" height="38" fill="{YEL}" stroke="{INK}" stroke-width="4"/>
<text x="36" y="410" class="h" font-size="20" fill="{INK}">IN THIS ISSUE: {escape(chs)}!</text>
""")


def power(d):
    W, H = 420, 250
    stats = [("CONTRIBUTIONS", d["contrib"], 2000), ("STARS", d["stars"], 500),
             ("PULL REQUESTS", d["prs"], 200), ("LONGEST STREAK", d["streak"], 100),
             ("REPOSITORIES", d["repos"], 100), ("FOLLOWERS", d["followers"], 500)]
    rows = []
    for i, (lab, v, goal) in enumerate(stats):
        y = 72 + i * 28
        n = max(1, min(10, round(10 * math.log1p(v) / math.log1p(goal)))) if v else 0
        segs = "".join(
            f'<rect x="{235+j*17}" y="{y-13}" width="14" height="14" fill="{(PINK if j>=7 else CYAN) if j<n else "#fff"}" stroke="{INK}" stroke-width="1.5"/>'
            for j in range(10))
        rows.append(f'<text x="22" y="{y}" class="b" font-size="14" fill="{INK}">{lab}</text>'
                    f'<text x="222" y="{y}" text-anchor="end" class="b" font-size="15" fill="{INK}">{k(v)}</text>{segs}')
    return svg(W, H, f"""
<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="{PAPER}" stroke="{INK}" stroke-width="5"/>
<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="url(#dots)"/>
<rect x="4" y="4" width="250" height="38" fill="{YEL}" stroke="{INK}" stroke-width="4"/>
<text x="18" y="34" class="h" font-size="28" fill="#fff" stroke="{INK}" stroke-width="5" paint-order="stroke">POWER STATS</text>
{''.join(rows)}
""")


def chapter(i, c):
    W, H = 420, 250
    lines = wrap(c["desc"] or "Top secret project. Details classified!", 40)[:2]
    if len(lines) == 2 and len(c["desc"]) > 80:
        lines[1] = lines[1][:37] + "..."
    txt = "".join(f'<text x="34" y="{150+j*22}" class="b" font-size="15" fill="{INK}">{escape(l)}</text>' for j, l in enumerate(lines))
    meta = f"★ {k(c['stars'])}" + (f" · {c['lang'].upper()}" if c["lang"] else "")
    name = c["name"].upper()
    fs = 46 if len(name) <= 12 else max(28, int(46 * 12 / len(name)))
    return svg(W, H, f"""
<defs><clipPath id="c"><rect x="4" y="4" width="{W-8}" height="{H-8}"/></clipPath></defs>
<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="#fff"/>
{sunburst(W-40, H+20, 500, 30, SKY, "c")}
<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="url(#dots)"/>
<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="none" stroke="{INK}" stroke-width="5"/>
<rect x="4" y="4" width="130" height="32" fill="{YEL}" stroke="{INK}" stroke-width="4"/>
<text x="16" y="28" class="h" font-size="20" fill="{INK}">CHAPTER {i}</text>
<text x="{W-22}" y="40" text-anchor="end" class="h" font-size="30" fill="{PINK}" stroke="{INK}" stroke-width="5" paint-order="stroke" transform="rotate(6 {W-60} 30)">{SFX[(i-1) % len(SFX)]}</text>
<text x="26" y="{100}" class="h" font-size="{fs}" fill="#fff" stroke="{INK}" stroke-width="7" paint-order="stroke" transform="skewX(-8)">{escape(name)}</text>
<rect x="20" y="{122}" width="{W-40}" height="{24+len(lines)*22}" rx="{(24+len(lines)*22)//2}" fill="#fff" stroke="{INK}" stroke-width="3"/>
{txt}
<text x="26" y="{H-22}" class="h" font-size="22" fill="{INK}">{escape(meta)}</text>
""")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        d = json.load(open(sys.argv[2]))
        d["avatar_b64"] = base64.b64encode(open(d.pop("avatar_file"), "rb").read()).decode()
    else:
        d = fetch()
    os.makedirs(OUT, exist_ok=True)
    files = {"comic-cover.svg": cover(d), "comic-stats.svg": power(d)}
    for i, c in enumerate(d["chapters"], 1):
        files[f"comic-ch{i}.svg"] = chapter(i, c)
    for n, s in files.items():
        open(os.path.join(OUT, n), "w", encoding="utf-8").write(s)
    print("wrote", ", ".join(files))


if __name__ == "__main__":
    main()
