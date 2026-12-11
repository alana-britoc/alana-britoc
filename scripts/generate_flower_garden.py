import json
import os
import random
import sys
import urllib.request
from datetime import date

API_URL = "https://github-contributions-api.jogruber.de/v4/{user}?y=last"
OUT = "assets/flower-garden.svg"

FLOWERS = ["🌸", "🌷", "🌻", "🌺", "🌹", "🌼", "💐"]
SIZES = {1: 7.5, 2: 8.5, 3: 9.5, 4: 11}  # flor maior nos dias com mais commit

TEXT_COLOR = "#848d97"
CELL_COLOR = "#8b949e"  # com opacidade baixa serve no tema claro e no escuro

CELL, GAP, RADIUS = 10, 3, 2
PAD_LEFT, PAD_TOP = 26, 18
MONTHS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

# em segundos: varre o ano, segura o jardim cheio e recomeça
SWEEP, BLOOM, HOLD, FADE = 4.0, 0.6, 6.0, 0.8


def fetch(user):
    req = urllib.request.Request(API_URL.format(user=user), headers={"User-Agent": "flower-garden"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)["contributions"]


def weeks_of(days):
    first = date.fromisoformat(days[0]["date"])
    padded = [None] * ((first.weekday() + 1) % 7) + days
    return [padded[i:i + 7] for i in range(0, len(padded), 7)]


def month_labels(weeks):
    labels, last_month, last_col = {}, None, -99
    for col, week in enumerate(weeks[:-2]):  # nada colado na borda direita
        day = next((d for d in week if d), None)
        if day is None:
            continue
        month = int(day["date"][5:7])
        if month != last_month and col - last_col >= 2:
            labels[col] = MONTHS[month - 1]
            last_month, last_col = month, col
    return labels


def build_svg(weeks):
    cols = len(weeks)
    width = PAD_LEFT + cols * (CELL + GAP)
    height = PAD_TOP + 7 * (CELL + GAP) + 6
    total = SWEEP + BLOOM + HOLD + FADE

    def pct(t):
        return f"{t / total * 100:.2f}%"

    css = [
        f".l{{font-size:9px;fill:{TEXT_COLOR}}}",
        f".c{{fill:{CELL_COLOR};fill-opacity:.15}}",
        ".f{transform-box:fill-box;transform-origin:center}",
        "@media (prefers-reduced-motion:reduce){.f{animation:none!important}}",
    ]
    body = []

    for col, label in month_labels(weeks).items():
        body.append(f'<text class="l" x="{PAD_LEFT + col * (CELL + GAP)}" y="12">{label}</text>')
    for row, label in ((1, "Seg"), (3, "Qua"), (5, "Sex")):
        body.append(f'<text class="l" x="0" y="{PAD_TOP + row * (CELL + GAP) + CELL - 2}">{label}</text>')

    for col, week in enumerate(weeks):
        x = PAD_LEFT + col * (CELL + GAP)
        bloomed = False
        for row, day in enumerate(week):
            if day is None:
                continue
            y = PAD_TOP + row * (CELL + GAP)
            body.append(f'<rect class="c" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RADIUS}"/>')
            level = day.get("level", 0)
            if level:
                bloomed = True
                flower = random.Random(day["date"]).choice(FLOWERS)
                body.append(
                    f'<text class="f w{col}" x="{x + CELL / 2}" y="{y + CELL / 2}" font-size="{SIZES[level]}" '
                    f'text-anchor="middle" dominant-baseline="central">{flower}</text>'
                )
        if bloomed:
            # cada semana abre um pouco depois da anterior, todas fecham juntas
            start = SWEEP * col / max(cols - 1, 1)
            css.append(
                f"@keyframes w{col}{{0%,{pct(start)}{{opacity:0;transform:scale(.2)}}"
                f"{pct(start + BLOOM)},{pct(total - FADE)}{{opacity:1;transform:scale(1)}}"
                f"100%{{opacity:0;transform:scale(.2)}}}}"
                f".w{col}{{animation:w{col} {total}s ease-in-out infinite}}"
            )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'font-family="-apple-system,\'Segoe UI\',Roboto,Helvetica,Arial,sans-serif">'
        f'<style>{"".join(css)}</style>{"".join(body)}</svg>'
    )


def main():
    user = os.environ.get("GITHUB_USERNAME") or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not user:
        sys.exit("passa o usuário em GITHUB_USERNAME ou como argumento")

    svg = build_svg(weeks_of(fetch(user)))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"jardim salvo em {OUT}")


if __name__ == "__main__":
    main()
