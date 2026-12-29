# Pyramidensuche auf der Venus

[Weiter zum kombinierten Suchlauf mit 36 Bildern und Fenstern](layers/) · [Neue Vergleichstafel](layers/comparison.svg)

**Kein belastbarer Formtreffer im ersten Lauf.** In den lokalen Radarbildern suchten wir quadratische Umrisse mit vier unterscheidbaren Dreiecksflächen. Im globalen Höhenmodell prüften wir davon getrennt, ob eine quadratische Pyramide das Gelände besser beschreibt als ein Kegel oder eine runde Kuppe. Der Test kann weder Alter noch Absicht oder Herkunft bestimmen.

[Messprotokoll mit Prüfsummen](pyramid-run.json) · [Durchgeführter Lauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52386847366) · [Quellraster](../atlas/sources.json) · [Suchkern](../tools/pyramids.py)

## Welche Größen waren sichtbar?

| Daten | Suchbereich, nominale Seitenlänge | Ergebnis |
| --- | --- | --- |
| Magellan FMAP, 75 m Rasterabstand | Sieben [Atlasfenster](../atlas/registered.json), 1,5 bis 12 km | 8.258.304 Pixel nach Breitenkorrektur. Kein Umriss kam durch die Vorauswahl. |
| FMAP, beide Blickrichtungen | Niobe Planitia, 7,027 bis 7,754° N und 111,975 bis 115,065° O, 1,5 bis 12 km | Ein Umriss im Linksblick scheiterte am Flächentest. Im Rechtsblick gab es keinen Kandidaten. |
| Magellan GTDR, 4,64 km Rasterabstand | Global, 72 überlappende Ausschnitte, ungefähr 93 bis 371 km | 30.773.408 von 33.554.432 Rasterzellen hatten einen Messwert. 51.538 Modellvergleiche einschließlich mehrfach geprüfter Orte und Größen, kein Treffer. |

Die Karte mit der höheren Auflösung deckt in diesem Lauf nur ausgewählte Gebiete ab. 91,7 % gültige Zellen im Höhenraster sind weder ein Flächenanteil noch die effektive Suchabdeckung. Fehlstellen und Ränder schließen je nach Größe weitere Positionen aus. Die Lücke zwischen 12 und 93 km bleibt offen. Ein Bauwerk von 230 m Breite würde nur etwa drei Rasterspalten von 75 m einnehmen. Der Scanner setzt mindestens 20 Pixel voraus.

### Der schwarze Strich in Niobe Planitia

Die Kartenmitte bei rund 7,55° N und 114,55° O liegt im geprüften Ausschnitt. Die [FMAP-Dokumentation](https://pds.nasa.gov/ds-view/pds/viewProfile.jsp?dsid=MGN-V-RDRS-5-DIM-V1.0) kennzeichnet fehlende Werte mit Null. Vor jeder Größenänderung prüfen wir die Originalwerte. Acht zusammenhängende Lücken ab acht Pixeln im Linksblick und drei im Rechtsblick schneiden den Rand des Fensters. Bei 114,44° O fehlen beispielsweise in einem Streifen links 269.675 Werte, rechts liegen dort alle 269.675 vor. Die Position eines einzelnen Zeichens im kolorierten Kartenbild lässt sich daraus nicht eindeutig bestimmen.

## Wie empfindlich ist die Suche?

Wir überlagerten jedes der sieben realen Radarfenster mit zwölf künstlichen Quadraten unterschiedlicher Lage, Größe und Ausrichtung. Die vier Dreiecke ändern die Helligkeit abwechselnd in beide Richtungen. Die Hintergrundstruktur bleibt erhalten, die Grauwerte werden auf 1 bis 255 begrenzt. Es handelt sich um einen Bildtest ohne physikalische Simulation der Radarstreuung. Die finalen Zufallsfolgen 749021 bis 749027 unterscheiden sich von den Entwicklungsfolgen. Dieselben 84 Geometrien wurden bei drei Kontrasten geprüft.

| Änderung in Graustufen, maximal | Wiedergefunden | Anteil | Zusätzliche Meldungen ohne Zuordnung |
| --- | --- | --- | --- |
| 80 | 70 von 84 | 83,3 % | 1 |
| 40 | 37 von 84 | 44,0 % | 1 |
| 20 | 10 von 84 | 11,9 % | 0 |

Für eine Zuordnung müssen Mittelpunkt, Seitenlänge und Drehwinkel innerhalb von 15 % der Seitenlänge, 20 % bzw. 10° liegen. Eine Position zählt höchstens einmal. Der Test misst die Empfindlichkeit für diese künstlichen Signale. Die sieben bekannten Hintergründe erlauben keine globale Fehlalarmquote. Auf schwach sichtbare, beschädigte oder teilweise verschüttete Formen ist das Ergebnis nicht übertragbar.

## Wie der Filter arbeitet

1. **Raster prüfen.** Die registrierten FMAP-Fenster werden per SHA-256 verifiziert. Die Breite wird mit dem Kosinus der mittleren geografischen Breite korrigiert. Schon ein fehlender beitragender Pixel sperrt die betreffende Zelle. Gegenblicke liegen für Adivar und Maat Mons bereit. Sie werden bei einem Kandidaten an unveränderter Position und Orientierung ausgewertet.
2. **Formen eingrenzen.** Der Filter halbiert die Rastermaße schrittweise. Kantendetektion und lokaler Kontrast liefern geschlossene, annähernd quadratische Vierecke. Erst dann bewertet er die Unterschiede zwischen vier Dreiecksflächen sowie die Stützung jeder Außenkante. Die schwächste Teilwertung muss mindestens 0,65 betragen. Der Wert ist keine Wahrscheinlichkeit. Ein Radartreffer bliebe zweidimensional.
3. **Höhen vergleichen.** Nach der Suche lokaler Hochpunkte mit Abfall in vier Richtungen wird eine geneigte Ebene herausgerechnet. Auf demselben 61 × 61 Pixel großen Umfeld konkurrieren 198 gedrehte Pyramidenmodelle mit 70 Kegel- und Kuppenmodellen. Die Pyramide benötigt positive Höhe, mindestens 0,90 erklärten Varianzanteil und einen Vorsprung von 0,014. Das globale GTDR wird auf lokale, azimutal längentreue Karten umgerechnet. Pro 30°-Sektor zählen nur die dort liegenden Mittelpunkte. Fehlstellen werden nicht ergänzt.
4. **Doppelzählungen vermeiden.** Fenster überlappen sich, jeder Mittelpunkt hat eine zuständige Kachel. Eine räumlich indizierte Suche unterdrückt verbleibende Mehrfachmeldungen. Alle Grenzwerte sind heuristisch. Vulkanische und tektonische Geländeformen bleiben plausible Erklärungen für jedes künftige Signal.

Im dokumentierten Lauf verarbeitete der Radarfilter die sieben Fenster in **0,286 Sekunden** (28,87 Megapixel/s). Das globale Höhenscreening einschließlich lokaler Projektionen benötigte **5,863 Sekunden**. Das sind Einzelmessungen auf einem GitHub-Runner. Download, Lesen und Breitenkorrektur der Radarfenster sind ausgeklammert. Ergebnisse hängen von Rechner, Dateiformat und Gelände ab.

## Reproduzieren

Im Repository-Stamm mit Python 3.11 in einer eigenen Umgebung ausführen. Die ersten Befehle verwenden nach der Installation nur lokale Daten.

```bash
python -m pip install -r requirements-scan.txt
python -m unittest discover -s tests -p "test_pyramids*.py" -v
python -m tools.pyramid_atlas --out pilot.json
python -m tools.pyramid_injection
```

Der [Workflow](../.github/workflows/pyramids.yml) wiederholt die lokalen Tests und vergleicht den Pilotlauf mit dem Protokoll. Über **Actions → Pyramid checks → Run workflow** werden zusätzlich das Höhenraster und die beiden Niobe-Fenster geprüft. Dieselben externen Prüfungen sind lokal möglich. Das GTDR benötigt einmalig rund 67 MB. Niobe liest nur die Dateiköpfe und je 1.024 Zeilenabschnitte über HTTP-Range-Anfragen mit festem ETag.

```bash
python -m tools.pyramid_global --download
python -m tools.pyramid_region
```

## Eigene Szenen

Für die gemeinsame Lage von drei Grundrissen ergänzt [Gizeh](giza.md#reproduzieren) den Modus `--kind giza`. Bei Höhenmodellen mit ausgewiesener Meterangabe zeigt `--kind dem` für passende Formen auch das Verhältnis von Höhe zu Grundseite und den Vergleich mit den drei rekonstruierten Pyramiden.

[Der Stapellauf](../tools/pyramid_scan.py) verarbeitet lokale Einzelbandraster mit einer für die Region geeigneten Projektion, Nord oben und quadratischen Pixeln in Metern. Globale Längen- und Breitengradkarten müssen zuerst lokal entzerrt werden. Der allgemeine Scanner prüft Rastereinheiten und Achsen, kann aber keine beliebigen Projektionsverzerrungen erkennen. Für die Venus sind die beiden spezialisierten Befehle oben vorzuziehen.

```bash
python -m tools.pyramid_scan --kind radar --nodata 0 --out radar.jsonl radar1.tif radar2.tif
python -m tools.pyramid_scan --kind dem --jobs 2 --tile 2048 --max-side 160 --out heights.jsonl dem1.tif dem2.tif
```

- Radar erwartet 8-Bit-Rückstreuwerte. Nur bei tatsächlich ungültigen Nullen `--nodata 0` verwenden. Eingebaute Masken und nichtendliche Werte werden immer ausgeschlossen.
- Für Höhenmodelle werden Bandmaßstab und Offset angewandt. Die relative Höhe steht in der vertikalen Einheit der Quelle. Seitenlängen und Koordinaten stehen in projizierten Metern. Pixelkoordinaten beginnen links oben bei null, Winkel laufen von rechts im Uhrzeigersinn modulo 90°.
- Jede Zeile enthält eine Szene mit Metadaten, Zählern und Kandidaten oder einer Fehlermeldung. Vorhandene Ergebnisdateien werden nicht überschrieben. Für mehrere Dateien parallel erhöht `--jobs` auch den Speicherbedarf. Es wird nur innerhalb derselben Datei zusammengeführt.
- Bei weiteren NASA-Beständen zuerst Sensortyp, Bodenauflösung, Kalibrierung, Abdeckung und Kontrollflächen festlegen. Schwellenwerte von Magellan lassen sich nicht ungeprüft auf optische Bilder oder andere Radarsensoren übertragen.

Daten von NASA/JPL, Magellan und USGS. [Magellan-Kartenprodukte](https://fdp.astrogeology.usgs.gov/fdp/venus/) · [Grenzen der Interpretation](../docs/pruefung.md)
