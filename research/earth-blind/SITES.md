# Dahschur und Aguada Fénix · Der Test an zwei weiteren Orten

Die Suche markiert **keine der beiden bekannten Pyramiden von Dahschur im gewählten 60-m-Radius**. Bei der Knickpyramide verfehlt sie die Grenze knapp. Die große Plattform von Aguada Fénix bleibt im Suchlauf ebenfalls ohne Markierung. Diese Gegenprobe zeigt, wie leicht selbst bekannte Bauwerke im Höhenraster verloren gehen.

[Messwerte und Prüfsummen](sites.json) · [Datenfenster und Auswertung](../../tools/earth_sites.py) · [Kontrolltests](../../tests/test_pyramids_sites.py) · [Verfahren in Gizeh](README.md)

| Ausschnitt | Geprüfte Fenster pro Fläche | Abgesuchte Fläche je Feld | Markierungen im Zielgebiet | Westlich | Östlich |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dahschur | 253.532 | 25,61 km² | 41 | 28 | 16 |
| Aguada Fénix | 50.260 | 14,60 km² | 0 | 0 | 0 |

**Dahschur.** Für alle drei gleich großen Ausschnitte gelten dieselben zehn Suchbreiten und Schwellen wie in Gizeh. Bei der [Knickpyramide](https://github.com/ryanfb/pleiades-geojson/blob/f01e0bde22b7aa3e2f04215d0fcc24c0d5fc1ffe/geojson/412852518.geojson) liegt die nächste Markierung 62,0 m vom Referenzpunkt entfernt. Sie steht auf Rang 3 und stammt aus der 100-m-Suche. Die Differenz von 2 m zur gewählten Grenze ist viel kleiner als ein Rasterabstand. Bei der [Roten Pyramide](https://github.com/ryanfb/pleiades-geojson/blob/f01e0bde22b7aa3e2f04215d0fcc24c0d5fc1ffe/geojson/412852520.geojson) beträgt der Abstand 367,1 m. Die Vergleichspunkte kommen aus Pleiades nach OpenStreetMap.

**Aguada Fénix.** Die [archäologische Untersuchung](https://doi.org/10.1038/s41586-020-2343-4) beschreibt eine rund 1.400 × 400 m breite und 10–15 m hohe Plattform. Deshalb suchen wir hier gezielt nach gestreckten Profilen mit dem Verhältnis 3,5 zu 1 bei 1.000, 1.200, 1.400 und 1.600 m Länge. Wir vergleichen sie in zwölf Drehungen mit elliptischen Gegenformen. Der [OSM-Ortspunkt über Mapcarta](https://mapcarta.com/N7539076674) ist eine ungefähre Lageangabe. Sein 250-m-Umkreis dient zur Orientierung. Im gesamten Ausschnitt überschreitet keine Form die Schwellen. Die Untersuchung nutzt das heutige Höhenraster mit einer Bogensekunde Abstand. Die archäologischen LiDAR-Daten oder Grabungsbefunde gehen hier nicht ein.

## Was die Nachbarflächen prüfen

Jeder Ausschnitt umfasst 180 × 180 Höhenwerte. Ausgehend von 29,80° N und 31,21° O sowie 17,81° N und 91,14° W verschieben wir je zwei Kopien des Suchfensters um 216 Rasterabstände nach Westen und Osten. In jeder Fläche suchen wir unabhängig von den Ortsmarken. Erst danach vergleichen wir die Rangliste mit den Referenzpunkten beziehungsweise ihren gleich weit verschobenen Gegenstücken. Die Fläche in der Tabelle umfasst alle Zellmitten mit mindestens einem vollständigen Suchfenster. Große Schablonen können am Rand weniger Fläche nutzen.

Die Nachbarflächen sind räumlich getrennt. Ob dort weitere Bauwerke liegen, ist ungeklärt. Die Markierungsdichten liefern daher keine Fehlalarmrate. Die Wahl der Gebiete und der Plattformproportionen nutzt Vorwissen. Dies ist ein Test an anderen Orten mit derselben Methode. Eine sensorunabhängige Prüfung und ein Vergleich mit unveröffentlichten Referenzpunkten stehen aus.

## Reproduktion

```sh
python tools/earth_sites.py --download --cache ~/.cache/venus-skadi > /tmp/earth-sites.json
python tools/earth_sites.py --cache ~/.cache/venus-skadi
python -m unittest discover -s tests -p 'test_pyramids_sites.py'
```

Der erste Aufruf lädt bei Bedarf zwei komprimierte Kacheln. Ohne `--download` liest das Werkzeug ausschließlich den lokalen Cache. Es prüft je 3.601 × 3.601 vorzeichenbehaftete 16-Bit-Werte in Big-Endian-Reihenfolge und die SHA-256-Prüfsumme der entpackten HGT-Datei. Lücken im gesuchten Ausschnitt brechen die Auswertung ab. Die Meterabstände folgen lokal der WGS84-Geometrie. Die Tests verwenden künstliche Kacheln und benötigen keine Netzverbindung. Der Ergebnisbericht enthält keine Rohdaten.

[Mapzen Skadi](https://github.com/tilezen/joerd/blob/master/docs/formats.md#skadi) · [Datenquellen](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) · Höhen aus globalen SRTM- und GMTED2010-Beständen des U.S. Geological Survey sowie für Mexiko INEGI, Continental relief, 2016. Die Herkunft einzelner Zellen ist aus HGT allein nicht ablesbar. Ortsdaten © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright).

## English summary

The nearest square near the Bent Pyramid is 62 m from the reference point, just outside the fixed 60 m threshold. The Red Pyramid is 367.1 m from the closest mark. Elongated searches at Aguada Fénix and two adjacent fields yield no marks. These misses limit the detector. Adjacent fields have no complete inventory of structures, so the counts cannot establish a false-positive rate.
