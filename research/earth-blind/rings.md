# Ägypten · Wie stark fällt das Gelände ringsum ab?

**In Sakkara liegt die stärkste von zwei Markierungen 56,1 m vom Kartenpunkt der Djoser-Pyramide entfernt.** Damit bleibt sie knapp innerhalb des gewählten 60-m-Radius. Der Algorithmus reagiert auch auf runde Hügel. Er kann weder den Grundriss bestimmen noch natürliche und gebaute Erhebungen unterscheiden.

[Messwerte](rings.json) · [Berechnung](../../tools/earth_rings.py) · [Tests](../../tests/test_pyramids_rings.py) · [Quadratische Schablonen](README.md) · [Dahschur und Mexiko](SITES.md)

| Gebiet | Abgesuchte Fläche | Markierungen | Referenzpunkte im 60-m-Radius | Westlich / östlich |
| --- | ---: | ---: | --- | --- |
| Gizeh | 21,13 km² | 11 | Cheops, Rang 2, 32,5 m | keine Vergleichsfenster |
| Dahschur | 21,17 km² | 2 | Rote Pyramide, Rang 1, 14,5 m und Knickpyramide, Rang 2, 35,9 m | 4 / 0 Markierungen |
| Sakkara | 21,15 km² | 2 | Djoser, Rang 1, 56,1 m | 0 / 4 Markierungen |

In Gizeh liegt die stärkste Erhebung 78,2 m vom Referenzpunkt für Chephren entfernt. Mykerinos bleibt 453,2 m von der nächsten Markierung entfernt. Die vier Nachbarfelder enthalten zusammen acht Markierungen. Keine liegt innerhalb von 60 m um einen entsprechend verschobenen Vergleichspunkt. Welche Erhebungen sich dort befinden, wurde nicht einzeln geprüft.

## Wie der Vergleich funktioniert

1. Wir glätten die Höhen mit einem Gaußfilter mit 20 m Standardabweichung. Ein Kandidat muss im geglätteten Raster ein lokales Maximum unter 5 × 5 Zellen sein.
2. Um jeden Kandidaten legen wir zwei Ringe mit 120–180 und 210–270 m Radius. Jeden Ring teilen wir in acht gleich große Winkelsektoren. Vom geglätteten Gipfelwert ziehen wir jeweils den Median der ursprünglichen Höhen im Sektor ab.
3. In jedem Ring müssen mindestens sieben Sektoren einen Abfall von 10 m oder mehr zeigen. Die beiden Werte in `fall_m` sind die jeweils zweitkleinsten Abfälle. Der schwächere der beiden bestimmt den Rang. Bei weniger als 180 m Abstand behalten wir den höher gereihten Kandidaten.
4. Erst danach vergleichen wir die Rangliste mit den Kartenpunkten. Die Referenzen in [Gizeh](README.md) und [Dahschur](SITES.md) entsprechen den früheren Versuchen. Für Sakkara dient der [ungefähre Kartenpunkt der Djoser-Pyramide](https://mapcarta.com/13049780/Map) bei 29,87122° N und 31,21657° O als Referenz. Quelle der Ortsdaten ist [OpenStreetMap](https://www.openstreetmap.org/copyright) über Mapcarta. Die Abstände beschreiben den Rechenweg. Die Genauigkeit des Kartenpunkts und die Abtastung alle rund 27 bis 31 m begrenzen ihre Aussagekraft.

## Wie unabhängig ist das Ergebnis?

Wir haben die Methode nach Sichtung der Ergebnisse von Gizeh und Dahschur entwickelt. In Dahschur erreicht sie beide bekannten Orte, während die [Schablonensuche](SITES.md) beide verfehlte. Der direkte Vergleich ist eingeschränkt, weil die nutzbaren Randflächen und die gesuchte Eigenschaft verschieden sind. Sakkara war der erste weitere Ort mit vorher festgelegten Ringen und Schwellen. Die kleine Stichprobe und die gemeinsame Höhenquelle erlauben keine allgemeine Trefferquote.

Für Dahschur und Sakkara nutzen wir dieselbe [Mapzen-Skadi-Kachel N29E031](SITES.md) mit 180 × 180 Messpunkten je Ausschnitt. Die Bezugspunkte der Ausschnitte liegen bei 29,80° N und 31,21° O sowie 29,87° N und 31,22° O. Für die Vergleichsfelder verschieben wir den Ausschnitt und die Ortsmarken zusammen um 216 Bogensekunden oder 0,06° nach Westen und Osten. Alle sechs Flächen sind räumlich getrennt. Nur Punkte mit vollständigen Ringfenstern zählen. Die beiden Tests auf verschobenen Kontrollpunkten und an einem künstlichen Rundhügel lassen sich ohne Netzzugang wiederholen.

## Reproduktion

Im Projektverzeichnis mit NumPy und SciPy ausführen. Der erste Befehl befüllt bei Bedarf den Cache für die [Standortversuche](SITES.md). Bei bereits vorhandener Kachel N29E031 kann er entfallen.

```sh
python tools/earth_sites.py --download --cache ~/.cache/venus-skadi
python -m tools.earth_rings --cache ~/.cache/venus-skadi
python -m unittest discover -s tests -p 'test_pyramids_rings.py'
```

## English summary

The strongest of two peaks at Saqqara is 56.1 m from the approximate Djoser map point. The two-ring method also accepts round hills. Giza and Dahshur informed development. Saqqara was the first additional site tested with frozen settings.
