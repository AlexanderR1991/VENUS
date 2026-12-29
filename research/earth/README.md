# Gizeh · Derselbe Ort in vier Rasterweiten

[Vergleich öffnen](https://alexanderr1991.github.io/VENUS/#massstab) · [English](https://alexanderr1991.github.io/VENUS/en.html#massstab)

Wo erscheint der höchste Wert, wenn wir die gemessenen Höhen über größere Flächen mitteln? Wir halten Kartenausschnitt, Farbskala und die drei bekannten Pyramidenmitten fest. Der weiße Rhombus markiert die Mitte der Zelle mit dem höchsten Mittelwert. Die Ortsmarken lassen sich ausblenden.

| Rasterweite | Zellen | Höchster Mittelwert | Spalte und Zeile ab 1 |
| ---: | ---: | ---: | ---: |
| 30 m | 70 × 50 | 120,4 m | 37 · 26 |
| 75 m | 28 × 20 | 111,4 m | 15 · 11 |
| 150 m | 14 × 10 | 100,8 m | 2 · 5 |
| 300 m | 7 × 5 | 99,2 m | 1 · 3 |

Bei 30 und 75 m liegt die höchste Zelle nahe Chephren. Bei 150 und 300 m liegt sie weiter westlich. Im 300-m-Raster bleiben 35 statt 3.500 Zellen. Der höchste Mittelwert sinkt um 21,2 m, obwohl der Flächenmittelwert mit rund 57,65 m gleich bleibt. Die Lage der Rastergrenzen beeinflusst diese Zahlen.

**Grenze des Vergleichs.** Wir verwenden heutige SRTM-Höhen der Erde. Die Werte beschreiben die gemessene Oberfläche. Sie geben weder die Bauhöhe noch die antike Geländeform an. Das 75-m-Raster veranschaulicht einen Abstand. Die Bildhelligkeit eines Magellan-Radarbilds der Venus wird hier nicht simuliert. Die bekannten Orte sind Orientierungshilfen. Dieser Versuch misst keine Trefferquote eines Suchalgorithmus.

## Daten und Rechenweg

- [SRTM-Kachel über CNES/CARS](https://github.com/CNES/cars/blob/0bfcdf0491a6fbb286606ab21399d65c921792dd/tests/data/input/phr_gizeh/srtm_dir/N29E031_KHEOPS.tif) aus dem [TERRA-Versuch](https://github.com/AlexanderR1991/TERRA/blob/d4664b13128ec53aa19c280144ac277a9d69dae6/research/gizeh-01.md). Der [Konverter](../../tools/plateau.py) prüft den SHA-256-Wert. Das Modul liest die [lokal gespeicherten Werte](../../site/plateau-data.js) und zieht den Speicheraufschlag von 2 m ab. Es ergänzt keine idealisierten Baukörper.
- [GIZA 07](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json) liefert die relativen Lagen. Den angenäherten Cheops-Anker bei 29,979180° N und 31,134204° O sowie die lokale Umrechnung übernehmen wir vom [Plateau](../plateau/README.md). Die erste Pixelmitte liegt bei 30° N und 31,1° O. Eine Bogensekunde entspricht hier rund 26,81 m ostwärts und 30,79 m südwärts.
- Der Kartenausschnitt beginnt 1.365 m westlich und 375 m nördlich des Ankers. Er misst 2.100 × 1.500 m. Norden ist oben. Für jede Zielzelle gewichten wir die Ausgangswerte nach der überdeckten Fläche. So entsteht auch das 75-m-Raster ohne Zwischenstufe. Alle vier Darstellungen nutzen dieselbe Farbskala von 0 bis 125 m.

[Rechnung](../../site/giza-scale.js) und [Test](../../tests/test_giza_scale.mjs) laufen lokal. Im Stammverzeichnis mit Node.js 22.7 oder neuer `node tests/test_giza_scale.mjs` ausführen. Die [Python-Prüfung](../../tests/test_pyramids_giza_scale.py) ruft denselben Test in der automatischen Pyramidensuche auf. Der Test prüft Ortsmarken, Zellzahlen, Maxima, Gesamtmittel und die Übereinstimmung der ineinander teilbaren Blöcke.

## English · What moves when pixels get larger?

Each map covers the same 2.1 × 1.5 km of present-day Giza. North is up. We average local SRTM elevations by area, using the same 0–125 m colour scale throughout. The three survey markers are known locations. The white diamond marks the cell with the highest mean elevation. At 30 and 75 m it lies near Khafre. At 150 and 300 m it lies farther west. The highest cell mean falls from 120.4 m to 99.2 m. The overall mean stays at 57.65 m.

The result depends on grid alignment. These values describe the measured surface. Building heights remain unknown from this comparison. The 75 m option illustrates cell size only. This experiment neither simulates Magellan radar brightness nor measures detection accuracy on Venus.
