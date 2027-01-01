#!/usr/bin/env python3
"""Generate the wiki content bundle from the current repository sources."""

from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
BUILD_WIKI = ROOT / "build" / "wiki"
SOURCE_WIKI = ROOT / "wiki-source"
CATALOG = ROOT / "docs" / "vehicles.md"


def main() -> int:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_vehicle_catalog.py")],
        cwd=ROOT,
        check=True,
    )
    if BUILD_WIKI.exists():
        shutil.rmtree(BUILD_WIKI)
    BUILD_WIKI.mkdir(parents=True)

    for page in SOURCE_WIKI.glob("*.md"):
        shutil.copy2(page, BUILD_WIKI / page.name)
    shutil.copy2(CATALOG, BUILD_WIKI / "Fahrzeugkatalog.md")
    shutil.copytree(ROOT / "docs" / "vehicle-images", BUILD_WIKI / "vehicle-images")

    project_page = BUILD_WIKI / "Projektumfang.md"
    content = project_page.read_text(encoding="utf-8")
    catalog = CATALOG.read_text(encoding="utf-8")
    category_lines = []
    for match in re.finditer(r"^### (.+)\n\n(\d+) Einträge\.$", catalog, re.M):
        category_lines.append(f"| {match.group(1)} | {match.group(2)} |")
    total_entries = sum(
        int(match.group(2))
        for match in re.finditer(r"^### (.+)\n\n(\d+) Einträge\.$", catalog, re.M)
    )
    vehicle_source_count = len(list((ROOT / "src").glob("*/*.pnml")))
    sprite_count = len(list((ROOT / "gfx").rglob("*.png")))
    stats = [
        "| Fahrzeuggruppe | Benannte Einträge |",
        "|---|---:|",
        *category_lines,
        "",
        f"Der Katalog enthält insgesamt **{total_entries} benannte Einträge** aus **{vehicle_source_count} NML-Fahrzeugdateien**. Im Grafikordner liegen **{sprite_count} PNG-Dateien** für Fahrzeuge und Zoomstufen.",
    ]
    content = re.sub(
        r"<!-- AUTO:STATS:START -->.*?<!-- AUTO:STATS:END -->",
        "\n".join(["<!-- AUTO:STATS:START -->", *stats, "<!-- AUTO:STATS:END -->"]),
        content,
        flags=re.S,
    )
    project_page.write_text(content.rstrip() + "\n", encoding="utf-8")
    print(f"Prepared {len(list(BUILD_WIKI.glob('*.md')))} wiki pages in {BUILD_WIKI.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
