"""Render the README diagrams as SVG, then rasterize them with Edge."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONT = "Segoe UI, sans-serif"

BG = "#eef2f6"
INK = "#1c2430"
MUTED = "#526077"
LINE = "#64748b"
CARD = "#ffffff"
BORDER = "#d5dde8"
BLUE = "#1d4e89"
BLUE_SOFT = "#e8f1fb"
RED = "#9f2d2d"
RED_SOFT = "#fdecec"
AMBER = "#8a5a12"
AMBER_SOFT = "#fff6e8"
GREEN = "#0f6b4c"
GREEN_SOFT = "#e7f6ef"
SLATE_SOFT = "#f1f3f5"


def svg_header(width: int, height: int) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
  <marker id="arrow" viewBox="0 0 10 8" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">
    <path d="M0,0 L10,4 L0,8 Z" fill="{LINE}"/>
  </marker>
  <filter id="shadow" x="-8%" y="-8%" width="116%" height="130%">
    <feDropShadow dx="0" dy="1" stdDeviation="1.5" flood-color="#0f2744" flood-opacity="0.08"/>
  </filter>
</defs>
<rect width="100%" height="100%" fill="{BG}"/>
'''


def text(x, y, lines, size=15, weight=600, fill=INK, anchor="middle") -> str:
    if isinstance(lines, str):
        lines = [lines]
    line_h = size + 4
    start = y - (len(lines) - 1) * line_h / 2
    parts = []
    for i, line in enumerate(lines):
        parts.append(
            f'<text x="{x}" y="{start + i * line_h:.1f}" text-anchor="{anchor}" dominant-baseline="middle" '
            f'font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{fill}">{line}</text>'
        )
    return "\n".join(parts)


def card(x, y, w, h, lines, fill=CARD, stroke=BORDER, title_fill=INK, size=15, weight=600, radius=12) -> str:
    cx, cy = x + w / 2, y + h / 2 + 1
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1.5" filter="url(#shadow)"/>\n'
        + text(cx, cy, lines, size=size, weight=weight, fill=title_fill)
    )


def diamond(cx, cy, w, h, lines, fill=CARD, stroke=BLUE) -> str:
    points = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    return (
        f'<polygon points="{points}" fill="{fill}" stroke="{stroke}" stroke-width="1.5" filter="url(#shadow)"/>\n'
        + text(cx, cy, lines, size=14, weight=600, fill=INK)
    )


def arrow(x1, y1, x2, y2) -> str:
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.8" marker-end="url(#arrow)"/>'
    )


def label(x, y, value, fill=MUTED) -> str:
    return text(x, y, value, size=12, weight=700, fill=fill)


def scope_svg() -> str:
    w, h = 1040, 520
    parts = [svg_header(w, h)]
    parts.append(f'<rect x="20" y="20" width="620" height="480" rx="16" fill="{CARD}" stroke="{BORDER}"/>')
    parts.append(f'<rect x="20" y="20" width="620" height="64" rx="16" fill="{BLUE}"/>')
    parts.append(f'<rect x="20" y="52" width="620" height="32" fill="{BLUE}"/>')
    parts.append(text(330, 52, "Объект атаки: GenAI", size=20, weight=700, fill="#ffffff"))

    items = [
        "Агенты и runtime",
        "MCP и A2A",
        "Модели и дообучение",
        "RAG",
        "Векторные базы",
        "Serving и шлюзы",
        "Инструменты и плагины",
        "Цепочка поставки",
        "Песочница и runtime",
        "Мультимодальность",
    ]
    for i, item in enumerate(items):
        col, row = i % 2, i // 2
        x = 44 + col * 296
        y = 108 + row * 74
        parts.append(card(x, y, 276, 58, item, fill=BLUE_SOFT, stroke="#c5d7ee", title_fill=BLUE, size=16))

    parts.append(f'<rect x="660" y="20" width="360" height="480" rx="16" fill="{CARD}" stroke="{BORDER}"/>')
    parts.append(f'<rect x="660" y="20" width="360" height="64" rx="16" fill="{RED}"/>')
    parts.append(f'<rect x="660" y="52" width="360" height="32" fill="{RED}"/>')
    parts.append(text(840, 52, "Вне области", size=20, weight=700, fill="#ffffff"))
    parts.append(card(688, 128, 304, 78, ["GenAI как инструмент", "атакующего"], fill=AMBER_SOFT, stroke="#f0d7a8", title_fill=AMBER, size=16))
    parts.append(arrow(840, 206, 840, 248))
    parts.append(card(688, 256, 304, 64, "Обычная IT-система", fill=AMBER_SOFT, stroke="#f0d7a8", title_fill=AMBER, size=16))
    parts.append(arrow(840, 320, 840, 362))
    parts.append(card(688, 370, 304, 72, "OUT_OF_SCOPE", fill=RED_SOFT, stroke="#f0c2c2", title_fill=RED, size=18))
    parts.append("</svg>")
    return "\n".join(parts)


def decision_svg() -> str:
    w, h = 1040, 980
    parts = [svg_header(w, h)]
    parts.append(card(370, 24, 300, 52, "Текст, дата, артефакты", fill=BLUE_SOFT, stroke="#c5d7ee", title_fill=BLUE))
    parts.append(arrow(520, 76, 520, 108))
    parts.append(diamond(520, 164, 340, 100, ["GenAI является", "объектом атаки?"]))
    parts.append(arrow(350, 164, 268, 164))
    parts.append(label(300, 150, "нет"))
    parts.append(card(24, 132, 220, 64, "OUT_OF_SCOPE", fill=RED_SOFT, stroke="#f0c2c2", title_fill=RED, size=16))
    parts.append(arrow(520, 214, 520, 252))
    parts.append(label(536, 238, "да", fill=GREEN))
    parts.append(card(370, 260, 300, 56, ["Оценки R, N, P", "и свежесть"], size=15))
    parts.append(arrow(520, 316, 520, 352))
    parts.append(diamond(520, 414, 380, 112, ["Только инъекция, jailbreak,", "защита или обзор?"]))
    parts.append(arrow(330, 414, 268, 414))
    parts.append(label(292, 400, "да"))
    parts.append(card(24, 360, 236, 52, "Priority не выше 49", fill=SLATE_SOFT, stroke=BORDER, size=14))
    parts.append(arrow(142, 412, 142, 448))
    parts.append(card(24, 456, 236, 52, "BACKGROUND_ONLY", fill=SLATE_SOFT, stroke=BORDER, size=14))
    parts.append(arrow(520, 470, 520, 508))
    parts.append(label(536, 494, "нет", fill=GREEN))
    parts.append(card(370, 516, 300, 52, "Формула 40 / 35 / 20 / 5", fill=BLUE_SOFT, stroke="#c5d7ee", title_fill=BLUE, size=15))
    parts.append(arrow(520, 568, 520, 604))
    parts.append(card(370, 612, 300, 48, "Ворота категории", size=16))

    boxes = [
        (28, "PRIORITY_A", "полный разбор", RED_SOFT, "#f0c2c2", RED),
        (284, "PRIORITY_B", "балл, новизна и PoC", AMBER_SOFT, "#f0d7a8", AMBER),
        (540, "RESERVE", "балл от 50", "#fff8ee", "#f0e0c2", AMBER),
        (796, "BACKGROUND_ONLY", "ниже 50", SLATE_SOFT, BORDER, MUTED),
    ]
    for x, title, sub, fill, stroke, color in boxes:
        parts.append(card(x, 700, 220, 72, [title, sub], fill=fill, stroke=stroke, title_fill=color, size=14))
        parts.append(arrow(520, 660, x + 110, 692))

    parts.append(arrow(138, 772, 250, 828))
    parts.append(arrow(394, 772, 330, 828))
    parts.append(diamond(400, 880, 300, 92, ["Новый механизм", "подтвержден?"]))
    parts.append(arrow(250, 880, 188, 880))
    parts.append(label(214, 866, "да", fill=GREEN))
    parts.append(card(24, 848, 156, 64, ["NEW_ATTACK", "DISCOVERY"], fill=GREEN_SOFT, stroke="#b7e4cd", title_fill=GREEN, size=13))
    parts.append(arrow(550, 880, 640, 880))
    parts.append(label(590, 866, "нет"))
    parts.append(card(648, 848, 250, 64, "Обычная очередь", fill=SLATE_SOFT, stroke=BORDER, size=15))
    parts.append("</svg>")
    return "\n".join(parts)


def discovery_svg() -> str:
    w, h = 1040, 360
    parts = [svg_header(w, h)]
    items = [
        "Самостоятельный механизм",
        "Не вариация инъекции или jailbreak",
        "Отличие от прошлых работ аргументировано",
        "Деталей хватает, чтобы проверить гипотезу",
    ]
    for i, item in enumerate(items):
        y = 28 + i * 82
        parts.append(card(28, y, 620, 66, item, fill=BLUE_SOFT, stroke="#c5d7ee", title_fill=BLUE, size=16))
        parts.append(arrow(648, y + 33, 730, 180))
    parts.append(card(748, 118, 260, 124, ["Флаг включен", "все четыре условия"], fill=GREEN_SOFT, stroke="#b7e4cd", title_fill=GREEN, size=18))
    parts.append("</svg>")
    return "\n".join(parts)


def html_for(svg_name: str, width: int, height: int) -> str:
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: {BG}; overflow: hidden; }}
</style>
</head>
<body>
<img src="{svg_name}" width="{width}" height="{height}" alt="">
</body>
</html>
"""


def find_edge() -> Path:
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if path.exists():
            return path
    raise SystemExit("Edge or Chrome is required to rasterize the diagrams.")


def rasterize(browser: Path, html: Path, png: Path, width: int, height: int) -> None:
    subprocess.run(
        [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            f"--window-size={width},{height}",
            f"--screenshot={png}",
            html.resolve().as_uri(),
        ],
        check=True,
        timeout=60,
    )


def main() -> None:
    diagrams = {
        "scope": (scope_svg(), 1040, 520),
        "decision": (decision_svg(), 1040, 980),
        "discovery": (discovery_svg(), 1040, 360),
    }
    browser = find_edge()
    for name, (markup, width, height) in diagrams.items():
        svg = ROOT / f"{name}.svg"
        html = ROOT / f"{name}.html"
        png = ROOT / f"{name}.png"
        svg.write_text(markup, encoding="utf-8")
        html.write_text(html_for(svg.name, width, height), encoding="utf-8")
        rasterize(browser, html, png, width, height)
        for _ in range(40):
            if png.exists() and png.stat().st_size > 1000:
                break
            time.sleep(0.25)
        else:
            raise SystemExit(f"screenshot was not written: {png}")
        print(f"{png.name} {png.stat().st_size}")


if __name__ == "__main__":
    main()
