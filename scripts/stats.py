"""Gera dist/stats-dark.svg e dist/stats-light.svg com os dados do GitHub."""
import json, math, os, sys, urllib.request
from html import escape

USER = os.environ.get("GH_USER", "Elton-code7")

THEMES = {
    "dark":  dict(bg="#0A0807", border="#3A2416", text="#F4F1EC", dim="#B9AEA3",
                  a="#FFCD8C", b="#EB823C", hole="#000000",
                  langs=["#EB823C", "#FFCD8C", "#FF9650", "#A8552A", "#F4F1EC", "#6E4A35"]),
    "light": dict(bg="#F6EFE9", border="#D8C4EC", text="#3B3050", dim="#6D6284",
                  a="#8A5FC7", b="#C2508A", hole="#3B3050",
                  langs=["#8A5FC7", "#C2508A", "#4FA892", "#B496F0", "#E882B4", "#6D6284"]),
}

QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount nodes{stargazerCount languages(first:10){edges{size node{name}}}}}}}"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})
    res = json.load(urllib.request.urlopen(req, timeout=30))
    if res.get("errors"):
        sys.exit(f"Erro da API: {res['errors']}")
    u = res["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    repos = u["repositories"]
    langs = {}
    for r in repos["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return dict(total=cal["totalContributions"],
                days=[d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]],
                repos=repos["totalCount"],
                stars=sum(r["stargazerCount"] for r in repos["nodes"]),
                langs=langs)

def streaks(days):
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    seq = days if days and days[-1] else days[:-1]  # hoje ainda pode receber commit
    cur = 0
    for n in reversed(seq):
        if not n:
            break
        cur += 1
    return cur, best

def render(d, t):
    cur, best = streaks(d["days"])
    o = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="420" viewBox="0 0 900 420" role="img" aria-label="Estatísticas do GitHub de {escape(USER)}: {d["total"]} contribuições no último ano">
<style>
text{{font-family:'JetBrains Mono','Fira Code',Consolas,monospace}}
.o{{animation:spin 6s linear infinite}}@keyframes spin{{to{{stroke-dashoffset:-100}}}}
.l{{stroke-dasharray:1;animation:draw 2.4s ease-out}}@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
.s{{animation:tw 4s ease-in-out infinite}}@keyframes tw{{50%{{opacity:.15}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect x=".5" y=".5" width="899" height="419" rx="18" fill="{t["bg"]}" stroke="{t["border"]}"/>''']

    def txt(x, y, s, size, color, extra=""):
        o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {extra}>{escape(str(s))}</text>')

    for i in range(34):  # estrelas em posições fixas
        o.append(f'<circle class="s" style="animation-delay:{i % 7 * .5}s" cx="{(i*263+41) % 870 + 15}" cy="{(i*97+23) % 250 + 12}" r="{1 + (i % 3 == 0) * .5}" fill="{t["a"]}" opacity=".5"/>')

    txt(32, 44, f"@{USER}", 18, t["a"], 'font-weight="700"')
    txt(32, 112, d["total"], 52, t["text"], 'font-weight="700"')
    txt(32, 136, "contribuições no último ano", 13, t["dim"])
    for i, (val, label) in enumerate([(cur, "sequência atual"), (best, "maior sequência"),
                                      (d["repos"], "repositórios"), (d["stars"], "estrelas")]):
        x, y = 32 + (i % 2) * 180, 190 + (i // 2) * 62
        txt(x, y, val, 26, t["b"], 'font-weight="700"')
        txt(x, y + 20, label, 12, t["dim"])

    # linguagens: disco de acreção em volta do buraco negro
    top = sorted(d["langs"].items(), key=lambda kv: -kv[1])
    if len(top) > 6:
        top = top[:5] + [("Outras", sum(v for _, v in top[5:]))]
    total = sum(v for _, v in top) or 1
    cx, cy, off = 500, 148, 0
    o.append(f'<g transform="rotate(-90 {cx} {cy})">')
    for i, (_, v) in enumerate(top):
        c = 2 * math.pi * 82  # comprimento real do círculo
        p = v / total * c
        dash = max(p - 3, 2)
        o.append(f'<circle cx="{cx}" cy="{cy}" r="82" fill="none" stroke="{t["langs"][i]}" stroke-width="18" stroke-dasharray="{dash:.2f} {c - dash:.2f}" stroke-dashoffset="{-off:.2f}"/>')
        off += p
    o.append('</g>')
    o.append(f'<circle class="o" cx="{cx}" cy="{cy}" r="62" fill="none" stroke="{t["a"]}" stroke-width="1.5" pathLength="100" stroke-dasharray="14 6"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="46" fill="{t["hole"]}" stroke="{t["a"]}" stroke-width="3"/>')
    o.append(f'<ellipse class="o" cx="{cx}" cy="{cy}" rx="108" ry="24" transform="rotate(-14 {cx} {cy})" fill="none" stroke="{t["b"]}" stroke-width="1.5" pathLength="100" stroke-dasharray="6 4" opacity=".8"/>')

    for i, (name, v) in enumerate(top):
        y = 82 + i * 28
        o.append(f'<circle cx="660" cy="{y - 4}" r="5" fill="{t["langs"][i]}"/>')
        txt(674, y, name[:16], 13, t["text"])
        txt(866, y, f"{v / total * 100:.1f}%".replace(".", ","), 13, t["dim"], 'text-anchor="end"')
    if not top:
        txt(660, 150, "sem linguagens ainda", 13, t["dim"])

    # últimos 60 dias
    last = d["days"][-60:]
    peak = max(last + [1])
    step = 836 / max(len(last) - 1, 1)
    pts = [(32 + i * step, 390 - n / peak * 66) for i, n in enumerate(last)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    txt(32, 304, "últimos 60 dias", 12, t["dim"])
    txt(868, 304, f"pico: {max(last + [0])} por dia", 12, t["dim"], 'text-anchor="end"')
    o.append(f'<polygon points="32,390 {line} 868,390" fill="{t["b"]}" opacity=".18"/>')
    o.append(f'<polyline class="l" pathLength="1" points="{line}" fill="none" stroke="{t["a"]}" stroke-width="2" stroke-linejoin="round"/>')
    if pts:
        o.append(f'<circle class="s" cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4" fill="{t["b"]}"/>')
    o.append("</svg>")
    return "\n".join(o)

if __name__ == "__main__":
    if "--demo" in sys.argv:
        data = dict(total=347, repos=8, stars=5,
                    days=[max(0, int(4 * math.sin(i / 3) + (i * 7 % 5) - 1)) for i in range(365)],
                    langs={"Java": 42, "C": 25, "JavaScript": 18, "HTML": 9, "CSS": 4, "Python": 2})
    else:
        data = fetch()
    os.makedirs("dist", exist_ok=True)
    for name, theme in THEMES.items():
        with open(f"dist/stats-{name}.svg", "w", encoding="utf-8") as f:
            f.write(render(data, theme))
