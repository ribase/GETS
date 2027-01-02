# Projektumfang

GETS ist ein OpenTTD-NewGRF mit deutschen Lokomotiven, Triebwagen, Triebzügen sowie Personen- und Güterwagen. Die Grafiken sind als 32bpp-Sprites mit 4×-Zoom angelegt und orientieren sich farblich an der klassischen OpenTTD-Darstellung. Die Fahrzeuge und Zugverbände sind an realen deutschen Vorbildern aus verschiedenen Epochen ausgerichtet.

Der Katalog wird bei jedem Push aus den NML-Dateien und den Namen in `lang/english.lng` neu erzeugt. Die Zahlen unten zählen benannte NML-Fahrzeugeinträge; verschiedene Lackierungen und kaufbare Varianten zählen einzeln.

<!-- AUTO:STATS:START -->
Die Bestandszahlen werden beim Veröffentlichen automatisch ergänzt.
<!-- AUTO:STATS:END -->

## Daten und Grafikquellen

- `src/` enthält die Fahrzeugwerte wie Einführungsjahr, Leistung und Geschwindigkeit sowie die NML-Logik.
- `gfx/` enthält die Grafiken für die Zoomstufen und Farbtiefen.
- `lang/english.lng` liefert die im Katalog verwendeten Namen.
- `docs/vehicles.md` und die Wiki-Seite [[Fahrzeugkatalog]] werden durch `scripts/generate_vehicle_catalog.py` erzeugt.

Leistung und Geschwindigkeit im Katalog sind die im Spiel definierten Werte. Ein Gedankenstrich bedeutet, dass der betreffende Wert im NML-Eintrag nicht direkt als Zahl angegeben ist, etwa bei nicht angetriebenen Wagen.
