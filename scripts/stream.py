#!/usr/bin/env python3
"""Streaming-catalog GitHub profile cards. Stdlib only.

Usage:
  GITHUB_TOKEN=... python scripts/stream.py          # live data
  python scripts/stream.py --demo demo.json          # offline preview
Writes assets/stream-banner.svg, stream-recent.svg, stream-top.svg
"""
import base64, datetime as dt, hashlib, json, os, sys, urllib.request
from collections import Counter
from xml.sax.saxutils import escape

USER = os.environ.get("STREAM_USER", "theallmyti")
TAGLINE = "AI & backend developer. Building AI agents, automation and self-hosted systems."
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
SKIP = {USER}  # repos never shown as cards

BG, PANEL, ORANGE, GREY, WHITE = "#0b0f12", "#111a1e", "#F26B1D", "#9aa4ab", "#ffffff"
LANG_GRAD = {
    "TypeScript": ("#1f4fd1", "#0aa2a0"), "JavaScript": ("#c9a227", "#d9480f"),
    "Kotlin": ("#6a2bd9", "#c2185b"), "Python": ("#2b5fb3", "#c9a227"),
    "Java": ("#b03a2e", "#e67e22"), "C++": ("#283593", "#00838f"),
    "HTML": ("#d84315", "#ad1457"), "Shell": ("#2e7d32", "#00695c"),
}
DEFAULT_GRAD = ("#8e1b3a", "#d9480f")

Q = """query($login:String!){user(login:$login){
 name login createdAt avatarUrl(size:600)
 followers{totalCount}
 byStars:repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100,orderBy:{field:STARGAZERS,direction:DESC}){
   totalCount nodes{name description stargazerCount pushedAt primaryLanguage{name}}}
 recent:repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:10,orderBy:{field:PUSHED_AT,direction:DESC}){
   nodes{name description stargazerCount pushedAt primaryLanguage{name}}}
}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": Q, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "stream-readme"})
    d = json.load(urllib.request.urlopen(req))
    if "errors" in d:
        sys.exit(d["errors"])
    u = d["data"]["user"]

    def norm(r):
        return {"name": r["name"], "desc": r["description"] or "", "stars": r["stargazerCount"],
                "pushed": r["pushedAt"], "lang": (r["primaryLanguage"] or {}).get("name", "")}
    allr = [norm(r) for r in u["byStars"]["nodes"]]
    langs = Counter(r["lang"] for r in allr if r["lang"])
    return {
        "name": u["name"] or u["login"], "login": u["login"], "since": int(u["createdAt"][:4]),
        "repos": u["byStars"]["totalCount"], "stars": sum(r["stars"] for r in allr),
        "followers": u["followers"]["totalCount"],
        "toplang": langs.most_common(1)[0][0] if langs else "",
        "recent": [norm(r) for r in u["recent"]["nodes"] if r["name"] not in SKIP][:4],
        "top": [r for r in allr if r["name"] not in SKIP][:4],
        "avatar_b64": base64.b64encode(urllib.request.urlopen(u["avatarUrl"]).read()).decode(),
    }

# ---------- helpers ----------
def css():
    out = []
    for fam, f, w in (("Bebas Neue", "BebasNeue.woff2", 400), ("Inter", "Inter.woff2", 400), ("Inter", "Inter-Bold.woff2", 700)):
        b = base64.b64encode(open(os.path.join(ROOT, "fonts", f), "rb").read()).decode()
        out.append(f"@font-face{{font-family:'{fam}';font-weight:{w};src:url(data:font/woff2;base64,{b}) format('woff2')}}")
    out.append(".d{font-family:'Bebas Neue',Impact,sans-serif}.t{font-family:Inter,'Segoe UI',Arial,sans-serif}.bo{font-weight:700}")
    return "<style>" + "".join(out) + "</style>"


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{css()}{body}</svg>')


def k(n):
    return f"{n/1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)


def ago(iso):
    days = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))).days
    if days <= 0: return "updated today"
    if days == 1: return "updated yesterday"
    if days < 30: return f"updated {days}d ago"
    if days < 365: return f"updated {days//30}mo ago"
    return f"updated {days//365}y ago"


def clip(s, n):
    return s if len(s) <= n else s[:n-1].rstrip() + "…"


def wrap(text, width):
    out, line = [], ""
    for w in text.split():
        if len(line) + len(w) + 1 > width and line:
            out.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    return out + ([line] if line else [])

# ---------- banner ----------
def banner(d):
    W, H = 860, 360
    season = dt.date.today().year - d["since"] + 1
    meta, x = [], 40
    badge = f"Season {season}"
    bw = 14 + len(badge) * 8.2
    meta.append(f'<rect x="{x}" y="196" width="{bw:.0f}" height="26" rx="4" fill="none" stroke="{ORANGE}" stroke-width="1.5"/>'
                f'<text x="{x+bw/2:.0f}" y="214" text-anchor="middle" class="t" font-size="14" fill="{ORANGE}">{badge}</text>')
    x += bw + 18
    for item in (f"{d['repos']} repositories", d["toplang"], f"★ {k(d['stars'])}"):
        if not item: continue
        meta.append(f'<text x="{x:.0f}" y="214" class="t" font-size="15" fill="{WHITE}">{escape(item)}</text>')
        x += len(item) * 8.4 + 22
    tag = "".join(f'<text x="40" y="{252+i*22}" class="t" font-size="15" fill="#d6dade">{escape(l)}</text>'
                  for i, l in enumerate(wrap(TAGLINE, 46)[:2]))
    name = d["name"].upper()
    fs = 92 if len(name) <= 14 else int(92 * 14 / len(name))
    return svg(W, H, f"""
<defs>
 <clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath>
 <linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{BG}"/><stop offset=".45" stop-color="{BG}"/><stop offset=".75" stop-color="{BG}" stop-opacity=".35"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></linearGradient>
 <linearGradient id="bot" x1="0" y1="0" x2="0" y2="1"><stop offset=".6" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}" stop-opacity=".9"/></linearGradient>
 <radialGradient id="glow" cx=".85" cy=".1" r=".7"><stop offset="0" stop-color="#ffcf8a" stop-opacity=".35"/><stop offset="1" stop-color="#ffcf8a" stop-opacity="0"/></radialGradient>
</defs>
<g clip-path="url(#r)">
 <rect width="{W}" height="{H}" fill="{BG}"/>
 <image x="300" y="0" width="560" height="{H}" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/jpeg;base64,{d['avatar_b64']}"/>
 <rect width="{W}" height="{H}" fill="url(#glow)"/>
 <rect x="0" width="760" height="{H}" fill="url(#fade)"/>
 <rect width="{W}" height="{H}" fill="url(#bot)"/>
</g>
<text x="40" y="62" class="t bo" font-size="14" letter-spacing="4" fill="{ORANGE}">▶  NOW STREAMING</text>
<text x="38" y="170" class="d" font-size="{fs}" fill="{WHITE}">{escape(name)}</text>
{''.join(meta)}
{tag}
<g transform="translate(40 300)">
 <rect width="150" height="40" rx="6" fill="{WHITE}"/>
 <path d="M22,12 L36,20 L22,28Z" fill="#000"/>
 <text x="46" y="26" class="t bo" font-size="16" fill="#000">View profile</text>
 <rect x="164" width="150" height="40" rx="6" fill="#6d6d6e" fill-opacity=".55"/>
 <circle cx="190" cy="20" r="9" fill="none" stroke="{WHITE}" stroke-width="2"/>
 <rect x="189" y="18" width="2.2" height="7" fill="{WHITE}"/><circle cx="190.1" cy="14.8" r="1.4" fill="{WHITE}"/>
 <text x="208" y="26" class="t bo" font-size="16" fill="{WHITE}">More info</text>
</g>
<text x="{W-24}" y="{H-18}" text-anchor="end" class="t" font-size="12" fill="#cfd4d8" fill-opacity=".8">github.com/{escape(d['login'])}</text>
""")

# ---------- rows ----------
def card(x, y, w, r, idx, ranked, maxstars):
    h = 112
    g1, g2 = LANG_GRAD.get(r["lang"], DEFAULT_GRAD)
    hsh = int(hashlib.md5(r["name"].encode()).hexdigest(), 16)
    cx, cy = x + 40 + hsh % (w - 60), y + 10 + (hsh >> 8) % 60
    gid = f"g{idx}{'t' if ranked else 'r'}"
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="2"/>' for rr in (18, 36, 56, 78))
    blob = f'<circle cx="{x + w - 30 - (hsh >> 16) % 50}" cy="{y + h - 20}" r="44" fill="{g2}" fill-opacity=".55"/>'
    title = r["name"].upper()
    fs = 34 if len(title) <= 10 else max(20, int(34 * 10 / len(title)))
    if ranked:
        prog = max(0.08, r["stars"] / maxstars) if maxstars else 0.08
        meta = f"★ {k(r['stars'])}" + (f" · {r['lang']}" if r["lang"] else "")
        rank = (f'<text x="{x+w-10}" y="{y+44}" text-anchor="end" class="d" font-size="46" fill="none" stroke="#fff" stroke-width="1.6">{idx+1:02d}</text>')
    else:
        prog = 1.0
        meta = f"S1:E{idx+1} · {ago(r['pushed'])}"
        rank = ""
    return f"""
<clipPath id="c{gid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/></clipPath>
<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{g1}"/><stop offset="1" stop-color="{g2}"/></linearGradient>
<g clip-path="url(#c{gid})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{gid})"/>{blob}{rings}
<rect x="{x}" y="{y+h-50}" width="{w}" height="50" fill="#000" fill-opacity=".25"/></g>
{rank}
<text x="{x+12}" y="{y+h-14}" class="d" font-size="{fs}" fill="{WHITE}">{escape(title)}</text>
<rect x="{x}" y="{y+h+6}" width="{w}" height="4" rx="2" fill="#3a3f44"/>
<rect x="{x}" y="{y+h+6}" width="{w*prog:.0f}" height="4" rx="2" fill="{ORANGE}"/>
<text x="{x}" y="{y+h+30}" class="t bo" font-size="13" fill="{WHITE}">{escape(meta)}</text>
<text x="{x}" y="{y+h+49}" class="t" font-size="12" fill="{GREY}">{escape(clip(r['desc'] or 'No description yet', 30))}</text>"""


def row(title, sub, repos, ranked, login):
    W, H = 860, 240
    n = 4
    pad, gap = 20, 14
    cw = (W - 2 * pad - gap * (n - 1)) / n
    maxstars = max((r["stars"] for r in repos), default=0)
    cards = "".join(card(round(pad + i * (cw + gap)), 56, round(cw), r, i, ranked, maxstars) for i, r in enumerate(repos[:n]))
    return svg(W, H, f"""
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="{PANEL}" stroke="#22303a"/>
<text x="{pad}" y="38" class="t bo" font-size="21" fill="{WHITE}">{escape(title)}<tspan class="t" font-weight="400" font-size="14" fill="{GREY}" dx="10">{escape(sub)}</tspan></text>
<text x="{W-pad}" y="36" text-anchor="end" class="t" font-size="12" fill="{GREY}">github.com/{escape(login)}</text>
{cards}
""")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        d = json.load(open(sys.argv[2]))
        d["avatar_b64"] = base64.b64encode(open(d.pop("avatar_file"), "rb").read()).decode()
    else:
        d = fetch()
    os.makedirs(OUT, exist_ok=True)
    files = {
        "stream-banner.svg": banner(d),
        "stream-recent.svg": row("Continue building", "most recently updated", d["recent"], False, d["login"]),
        "stream-top.svg": row("Top on GitHub", "ranked by stars", d["top"], True, d["login"]),
    }
    for n, s in files.items():
        open(os.path.join(OUT, n), "w", encoding="utf-8").write(s)
    print("wrote", ", ".join(files))


if __name__ == "__main__":
    main()
