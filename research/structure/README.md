# Tellus Nord · Was bleibt beim zweiten Blick?

**Keine der drei auffälligen Schablonen erreicht im zweiten auswertbaren Bild erneut 0,65.** TN01 und TN02 stammen aus dem Standardverfahren. TN06 kommt durch die feinere Suche hinzu. Die Bilder sind Ausschnitte der Magellan-Radarmosaike. Eine helle Fläche kann unter anderem durch den Blickwinkel auf einen Hang entstehen.

| Fenster | Seite | Links | Rechts | Stereo |
| --- | ---: | ---: | ---: | ---: |
| TN01 | 1,95 km | 0,00900 | **0,66406** | Lücke |
| TN02 | 1,50 km | Lücke | **0,65517** | 0,10345 |
| TN06 | 1,60 km | **0,68174** | 0,10000 | Lücke |

Wir halten Ort, Seitenlänge und Winkel für alle Ansichten fest. Bei TN02 verfehlen auch alle 24 unmittelbar benachbarten Lagen im Stereobild die Schwelle. Diese Zusatzprobe ersetzt keinen fehlenden Messwert im Linksblick. Die Werte sind Formvergleiche zwischen null und eins. Die Daten erlauben keine Aussage über die Wahrscheinlichkeit einer künstlichen Herkunft.

[Koordinaten und Fenstersummen](north-results.json) · [Dritte Ansicht und Lageprüfung](stereo.json) · [Quellraster](../../atlas/sources.json) · [Fenster und SHA-256](../paired/tellus-north.json) · [Standardlauf](../paired/tellus-north-run.json)

## Drei verschiedene Fragen

* **Wie gut decken sich zwei Blicke?** In acht neuen Fenstern der Standardsuche lassen sich 99.492 vorgeschlagene Lagen beidseitig prüfen. Der höchste kleinere Wert ist 0,40000. Zusammen mit [den ersten 56 Paaren](../paired/) sind es 622.065 Vergleiche. Auch die Gittersuche meldet im Nordstreifen keine Form. Mehrere Vorschläge können dasselbe Gelände betreffen.
* **Was übersehen grobe Schablonen?** Die [lokale Nachprüfung](../refine/) verschiebt und dreht die Schablone und variiert ihre Größe. Sie findet in einem [separaten Test auf 56 Paaren](../refine/paired.md) zwei zusätzliche eingesetzte Muster in beiden Ansichten, kostet aber zusätzliche Fehlalarmprüfungen. Der Atlas zeigt weiterhin das einheitliche Standardverfahren. Für die verfeinerte Lage TN06 gelten die Werte oben.
* **Kann man Teile einer Anordnung vorhersagen?** Die [Modulsuche](modules.md) prüft Wiederholung und Zwischenräume. In den acht neuen Linksblicken ergeben sich aus 1.862.339 gültigen Vorschlägen zehn Dreiergruppen. Bei drei fehlen Prüfstellen. Keine der übrigen sieben erfüllt alle Bedingungen für ein viertes Modul. Die Bildpunkte sind im örtlich entzerrten Raster rund 75 m voneinander entfernt. Die gesuchten Formen liegen im Kilometerbereich.

## Wo Fenster enden

Wir setzen die [Ränder](../atlas/) benachbarter Ausschnitte wieder zusammen und untersuchen nur Schablonen, deren Prüfumgebung über eine senkrechte Naht reicht. Diese Vergleiche laufen separat. Sie fügen der Eingangsfläche **0 km²** hinzu. Die Außenränder und die waagerechten Grenzen bleiben offen.

| Gebiet | Nähte | Paarprüfungen | Fehlender Vergleich | Beidseitig über der Schwelle |
| --- | ---: | ---: | ---: | ---: |
| [Tellus](tellus-seams.json) | 23 | 8.876 | 796 | 0 |
| [Artemis](artemis-seams.json) | 31 | 11.365 | 73 | 0 |
| [Tellus Nord](north-results.json) | 7 | 4.219 | 30 | 0 |

Rund 52.991 km² gültige Eingangsfläche kommen durch die acht neuen Fenster hinzu. Die [Flächenbilanz](../scan-progress.md) umfasst jetzt 92 Fenster mit 570.833 km², davon 403.986 km² mit gültigen Daten in beiden Bildern der 64 gepaarten Fenster. Die Fläche ist größer als der Bereich, in dem eine vollständige Schablone Platz hat.

## Nachrechnen

Im Projektstamm mit Python 3.11 oder 3.12 ausführen. Die Messdaten werden anhand der hinterlegten Prüfsummen kontrolliert. Für die Stereoprüfung gelten dieselben Rasterparameter wie bei [T13](../../tools/pyramid_t13.py). Der Befehl liest die hier archivierten Kandidaten. Bei vollständigem Cache entfällt jeweils `--download`.

```bash
python -m pip install -r requirements-scan.txt
python -m tools.pyramid_expedition --download --jobs 4 --baseline-out standard.json --out zusatz.json
python -m tools.pyramid_north_stereo --download > stereo-lokal.json
python -m unittest discover -s tests -p 'test_pyramids*.py'
```

Die zusätzlichen Nähte der ersten beiden Streifen benötigen vorher den [Cache von Tellus und Artemis](../paired/README.md#reproduktion).

```bash
python -m tools.pyramid_strip tellus --out tellus-seams.json
python -m tools.pyramid_strip artemis --out artemis-seams.json
```

[Vergleich mit realen Höhen auf der Erde](../earth-blind/rings.md) · [Gizeh und die Messung an beiden Gangrändern](../earth-blind/field-notes.md)

## Eigene Ausschnitte untersuchen

Mit [pattern_scan.py](../../tools/pattern_scan.py) lassen sich einzelne, lokale GeoTIFF-Ausschnitte prüfen. Das Werkzeug liest ein nordorientiertes Band in einem projizierten Koordinatensystem mit Metereinheiten. Es akzeptiert 64 bis 2.048 Zeilen und Spalten. Vorher entzerren und auf denselben Rasterursprung bringen. Der Befehl skaliert Werte und Positionen nicht automatisch.

```bash
python -m tools.pattern_scan radar ansicht.tif --opposite gegenblick.tif --out radar.json
python -m tools.pattern_scan relief hoehen.tif --out relief.json
```

* **Radar.** Quadratische Zellen mit Helligkeiten von 0 bis 255. Datenlücken über NoData kennzeichnen. Null ist sonst ein zulässiger Grauwert. Die verfeinerte Pyramidensuche und die Modulreihen starten im ersten Bild. Die optionale zweite Ansicht dient zur Nachmessung an festen Positionen. Für eine eigenständige Suche aus der anderen Richtung beide Dateinamen tauschen und ein neues Ausgabeziel wählen. Das Raster muss exakt übereinstimmen. Ein Duplikat ist kein Gegenblick.
* **Relief.** Vollständige Höhen in Metern und 1 bis 40 m Zellabstand. Der gesamte äußere Ring muss in den Ausschnitt passen. Die Suche prüft die Ringregel aus Ägypten. Eine hoch aufgelöste Karte braucht daher auch einen ausreichend großen Bildausschnitt.
* **Ergebnis.** Die JSON-Datei enthält Rasterparameter, Prüfsummen der eingelesenen Werte und die Lage jeder Meldung unter `xy_m` im ursprünglichen Koordinatensystem. Bei Reihen werden alle vier Mittelpunkte ausgegeben. Die Seitenlängen der Radarschablonen entsprechen 20 bis 160 Zellen. Bei anderer Zellgröße oder anderer Radiometrie die Erkennung neu mit Kontrollbildern prüfen. Die Schwellen sind für diese Daten noch nicht kalibriert.

## Musterlabor zum Mitnehmen

Das [Programm](../../tools/pattern_lab.py) baut aus den Messprotokollen und den geprüften lokalen Daten eine eigenständige HTML-Datei. Sie vergleicht sechs Radarstellen, vier verworfene Reihen, zwei künstliche Beispiele und die Höhen aus drei Gebieten Ägyptens. Das Ein- und Ausblenden der Schablone verändert keine Messwerte.

Nach den drei Streifenläufen, den Stereoprüfungen für T13 und Tellus Nord und dem [Download der Höhen](../earth-blind/SITES.md) im Projektstamm ausführen.

```bash
python -m tools.pattern_lab --out VENUS-Musterlabor.html
```
