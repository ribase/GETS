#!/usr/bin/env python3
"""Generate the train catalogue and sprite thumbnails from the NML sources."""

from __future__ import annotations

import re
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
LANG = ROOT / "lang" / "english.lng"
TEMPLATES = SRC / "TEMPLATE.pnml"
DOCS = ROOT / "docs"
IMAGE_DIR = DOCS / "vehicle-images"
OUTPUT = DOCS / "vehicles.md"

CATEGORY_ORDER = (
    ("Lokomotiven", "Dampfloks", "STEAM"),
    ("Lokomotiven", "Elektroloks", "ELECTRIC"),
    ("Lokomotiven", "Dieselloks", "DIESEL"),
    ("Triebwagen und Triebzüge", "Dieseltriebwagen und -züge", "DMU"),
    ("Triebwagen und Triebzüge", "Elektrotriebwagen und -züge", "EMU"),
    ("Triebwagen und Triebzüge", "Akkutriebwagen", "ETA"),
    ("Wagen", "Personenwagen", "PASSENGER"),
    ("Wagen", "Güterwagen", "GOODS"),
)


def uncomment(text: str) -> str:
    return re.sub(r"//.*", "", text)


def blocks(text: str, start_pattern: re.Pattern[str]):
    """Yield balanced-brace blocks beginning at each matching declaration."""
    for match in start_pattern.finditer(text):
        opening = text.find("{", match.end())
        if opening < 0:
            continue
        depth = 0
        for pos in range(opening, len(text)):
            if text[pos] == "{":
                depth += 1
            elif text[pos] == "}":
                depth -= 1
                if depth == 0:
                    yield text[match.start() : pos + 1]
                    break


def parse_languages() -> dict[str, str]:
    result = {}
    for line in LANG.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\s*(STR_NAME_[A-Z0-9_]+)\s*:\s*(.*?)\s*$", line)
        if match:
            result[match.group(1)] = match.group(2)
    return result


def parse_templates() -> dict[str, list[tuple[int, int, int, int]]]:
    text = uncomment(TEMPLATES.read_text(encoding="utf-8"))
    result = {}
    pattern = re.compile(r"template\s+(\w+_4x)\s*\([^)]*\)\s*\{(.*?)\}", re.S)
    for match in pattern.finditer(text):
        rects = [tuple(map(int, values)) for values in re.findall(
            r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,[^]]*\]", match.group(2)
        )]
        if rects:
            result[match.group(1)] = rects
    return result


def sprite_for(source: Path, templates: dict[str, list[tuple[int, int, int, int]]], cache: dict[Path, str]) -> str:
    if source in cache:
        return cache[source]
    text = uncomment(source.read_text(encoding="utf-8", errors="replace"))
    # Use the first declared spriteset's 4x image and its first side-on sprite.
    declaration = re.search(r"spriteset\s*\(\s*\w+\s*,\s*\"([^\"]+)\"\s*\)\s*\{(.*?)\}", text, re.S)
    if not declaration:
        cache[source] = ""
        return ""
    body_end = declaration.end()
    next_decl = re.search(r"spriteset\s*\(", text[body_end:])
    region_end = body_end + next_decl.start() if next_decl else min(len(text), body_end + 1800)
    region = text[body_end:region_end]
    alt = re.search(r'alternative_sprites\s*\([^\n]*?"([^\"]+_4x_32bpp\.png)"[^\n]*\)\s*\{\s*(\w+_4x)\s*\(([^)]*)\)', region, re.S)
    if not alt:
        cache[source] = ""
        return ""
    image_path = ROOT / alt.group(1)
    template = templates.get(alt.group(2))
    if not image_path.exists() or not template:
        cache[source] = ""
        return ""
    try:
        x_offset, y_offset = [int(value.strip()) for value in alt.group(3).split(",")[:2]]
        # Index 2 is the horizontal view for the standard train templates.
        x, y, width, height = template[min(2, len(template) - 1)]
        with Image.open(image_path) as sheet:
            crop = sheet.crop((x + x_offset, y + y_offset, x + x_offset + width, y + y_offset + height))
            crop.thumbnail((220, 70), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (230, 80), (245, 245, 245, 255))
            canvas.alpha_composite(crop.convert("RGBA"), ((230 - crop.width) // 2, (80 - crop.height) // 2))
            image_name = f"{source.parent.name.lower()}_{source.stem.lower()}.png"
            destination = IMAGE_DIR / image_name
            destination.parent.mkdir(parents=True, exist_ok=True)
            canvas.save(destination, optimize=True)
        cache[source] = f"vehicle-images/{image_name}"
    except (OSError, ValueError):
        cache[source] = ""
    return cache[source]


def main() -> None:
    names = parse_languages()
    templates = parse_templates()
    sprite_cache: dict[Path, str] = {}
    item_pattern = re.compile(r"item\s*\(\s*FEAT_TRAINS\b[^)]*\)", re.I)
    rows = []
    for source in sorted(SRC.glob("*/*.pnml")):
        text = uncomment(source.read_text(encoding="utf-8", errors="replace"))
        for item in blocks(text, item_pattern):
            name_match = re.search(r"\bname\s*:\s*string\s*\(\s*(STR_NAME_[A-Z0-9_]+)", item)
            if not name_match or name_match.group(1) not in names:
                continue
            key = name_match.group(1)
            date = re.search(r"introduction_date\s*:\s*date\s*\(\s*(\d{4})", item)
            speed = re.search(r"\bspeed\s*:\s*([\d.]+)\s*km/h", item)
            power = re.search(r"\bpower\s*:\s*([\d.]+)\s*hp", item)
            rows.append((names[key], date.group(1) if date else "—", power.group(1) if power else "—", speed.group(1) if speed else "—", source))

    rows.sort(key=lambda row: (row[4].parent.name, row[0].casefold(), row[4].as_posix()))
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Fahrzeugkatalog", "",
        "Automatisch aus den NML-Quelldateien und `lang/english.lng` erzeugt. Die Einträge sind nach Fahrzeugart gruppiert; `—` bedeutet, dass der Wert im NML-Eintrag nicht direkt angegeben ist.", "",
        f"{len(rows)} benannte Einträge.", "",
    ]
    current_group = None
    for parent, heading, folder in CATEGORY_ORDER:
        category_rows = [row for row in rows if row[4].parent.name == folder]
        if not category_rows:
            continue
        if parent != current_group:
            lines.extend([f"## {parent}", ""])
            current_group = parent
        lines.extend([f"### {heading}", "", f"{len(category_rows)} Einträge.", "",
                      "| Zug / Variante | Baujahr im Spiel | Leistung (hp) | Geschwindigkeit (km/h) |", "|---|---:|---:|---:|"])
        for name, year, power, speed, source in category_rows:
            sprite = sprite_for(source, templates, sprite_cache)
            label = name.replace("|", "\\|")
            if sprite:
                label = f"![{label}]({sprite}) {label}"
            lines.append(f"| {label} | {year} | {power} | {speed} |")
        lines.append("")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} with {len(rows)} entries and {len(sprite_cache)} source sprites.")


if __name__ == "__main__":
    main()
