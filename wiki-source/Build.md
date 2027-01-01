# Build und Entwicklung

## Lokal bauen

Voraussetzungen sind Python 3.11 und die Pakete aus `requirements.txt`. Im Projektverzeichnis:

```sh
python -m pip install -r requirements.txt
python scripts/build.py
```

Das Build-Script führt den NML-Patcher auf `GETS2.pnml` aus und kompiliert die erzeugte Datei anschließend mit `nmlc`. Das Ergebnis landet im ignorierten Verzeichnis `build/`; der Dateiname wird aus `VERSION` gebildet. Die große `GETS2.nml` ist ein abgeleitetes Build-Artefakt und muss nicht von Hand gepflegt werden.

Bei unveränderten Eingaben überspringt das Script die Kompilierung. Es prüft dafür NML-Quellen, Grafiken, Sprachdateien und Build-Werkzeuge über einen Fingerprint. NMLs Sprite-Cache liegt in `.nmlcache/`.

## GitHub Actions

- Pull Requests führen die automatisierten Tests aus. Sie bauen kein GRF.
- Pushes auf `main` oder `master` führen zuerst die Tests und danach den GRF-Build aus. Wenn die Versionsnummer noch nicht veröffentlicht wurde, wird anschließend ein GitHub-Release erstellt.
- Pushes auf andere Branches aktualisieren nur dieses Wiki; sie starten weder Tests noch den GRF-Build.
- Der Wiki-Job generiert Fahrzeugkatalog und Bestandszahlen aus den aktuellen Quelldateien. Zum Schreiben ins separate Wiki-Repository benötigt er das Actions-Secret `WIKI_TOKEN`.

## Relevante Dateien

- `GETS2.pnml` bindet die NML-Quellen ein.
- `src/` enthält Fahrzeugdefinitionen und Templates.
- `gfx/` enthält die Sprite- und Zoomgrafiken.
- `lang/` enthält Fahrzeugnamen und Texte.
- `scripts/build.py` steuert den lokalen Build.
- `scripts/generate_vehicle_catalog.py` erzeugt den Katalog aus den Fahrzeugdefinitionen.
