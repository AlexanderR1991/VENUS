# Maxwell Montes · Drei Ausschnitte im Vergleich

![Lage und Vergrößerung der drei Bildbereiche](closeup.png)

[Übersicht ohne Markierungen](context.png) · [Detail 3 ohne Markierungen](detail-3.png) · [FMAP-Quelldaten](../../atlas/tiles/PIA00149-Left.png)

Die farbigen Ecken links zeigen die ungefähre Lage von drei Stellen. Die Ausschnitte rechts zeigen das Radarbild mit etwas Umgebung. Die horizontale Skala entspricht jeweils 1 km. Alle drei Vergrößerungen stammen aus derselben Aufnahme.

| Bereich | Mitte, ungefähr | Breite × Höhe der Auswahl |
| --- | --- | --- |
| 1 · zwei dunkle Streifen | 65,13° N · 6,41° O | 5 × 6 km |
| 2 · unterbrochene Bögen und Kanten | 65,05° N · 6,40° O | 13 × 9 km |
| 3 · kurze schräge Striche | 64,92° N · 6,47° O | 3,5 × 2,8 km |

Die Zahlen messen nur die jeweils ausgewählte Bildfläche. In Bereich 1 lassen sich zwei dunkle Streifen über rund 2 und 3 km verfolgen. Das sind visuelle Schätzungen. Auf dieser Aufnahme sind weder ein geschlossener Gebäudeumriss noch eine eindeutige Schrift zu erkennen. Helligkeit und Dunkelheit hängen unter anderem von der Lage des Hangs zum Radar und der Rauheit der Oberfläche ab.

## Maßlinie auf der Startseite

Die helle Klammer im roten Kreis markiert **etwa 3,3 km** entlang der rechten Kontrastkante des mittleren dunklen Streifens. Die beiden Punkte liegen im [Feld A3](../PIA00149-A3.jpg) bei (237, 192) und (251, 234), gezählt ab Pixelmitte (0, 0) links oben. Das Feld beginnt im korrigierten Raster bei (768, 0). Die Darstellung folgt der [Bildtafel](../../tools/stability.py) mit 1536 Spalten und dem BOX-Filter.

Für die beiden Enden haben wir die Zeilen der längeren Messstrecke aus Bereich 1 beibehalten und am Übergang von dunkel nach hell die Spalten bestimmt. Nach Gauß-Glättung mit σ = 1,3 Rasterpunkten ist der horizontale Helligkeitsanstieg an beiden Punkten jeweils der stärkste innerhalb von drei Spalten nach links und rechts. Der [Test](../../tests/test_pyramids_maxwell_edge.py) prüft dies mit dem ursprünglichen Radarbild. Der direkte Abstand beträgt √(14² + 42²) × 75 m ≈ 3,32 km. Auf der Bildtafel sind das rund 66 von 100 Bildpunkten des 5-km-Balkens. Die Maßlinie ist etwas nach rechts versetzt, damit die Kante sichtbar bleibt.

Vor dem unteren Ende hellt der Streifen kurz auf. Endet die Messung schon dort bei (246, 224), beträgt die Spanne rund 2,5 km. Die Wahl der Enden beeinflusst die Schätzung stärker als die Rundung. Das Bild allein belegt weder einen Radarschatten noch eine Bauwerkskante. Der [Keil B](overview.md) liegt außerhalb des Kreises.

## Messweg

Aus dem Magellan-FMAP-Streifen PIA00149-Left mit 3634 × 768 Rasterwerten wird bei 65° N ein Bild mit 1536 × 768 Punkten im lokalen 75-m-Raster. Werte werden in der Breite flächengewichtet gemittelt. Die Übersicht entspricht dem Teilfenster ab Spalte 885 und Zeile 120 mit 240 × 435 Punkten. In dieser Übersicht wurden vor der Vergrößerung folgende Koordinaten ab links oben verwendet (x, y, Breite, Höhe).

- 1 · (94, 34, 66, 83)
- 2 · (37, 127, 169, 123)
- 3 · (138, 353, 47, 38)

Die Strecken in Bereich 1 laufen ungefähr von (93, 78) nach (99, 102) und von (117, 72) nach (128, 114). Die Wahl der Endpunkte ist subjektiv. Der erste Streifen verläuft nahe dem linken Rand der Auswahl. Die Grauwertspreizung 122 bis 208 ist in allen drei Bildern gleich. Die Vergrößerung wiederholt einzelne Rasterpunkte. Es wurden keine Konturen nachgezeichnet.

## Die fünf Rahmen im Atlas

Die [interaktive Ansicht](../../site/maxwell.js) und der Offline-Atlas verwenden dieselben Ausschnitte. Ihr quadratisches Übersichtsbild beginnt bei (854, 124) im korrigierten Raster und umfasst 420 × 420 Punkte. Alle Koordinaten in der Tabelle beziehen sich auf das **gesamte korrigierte Raster** von 1536 × 768 Punkten, gezählt ab (0, 0) links oben. Die Namen beschreiben, woran die Muster erinnern.

| Nr. | Muster | Spalte, Zeile | Breite × Höhe in Rasterpunkten |
| --- | --- | --- | --- |
| 1 | Pyramidenform | 979, 154 | 66 × 83 |
| 2 | Hörner | 922, 247 | 169 × 123 |
| 3 | RX | 1023, 473 | 47 × 38 |
| 4 | Keil | 1178, 257 | 54 × 54 |
| 5 | Knick | 1149, 138 | 76 × 108 |

Die ersten drei Ausschnitte entsprechen den oben beschriebenen Messfenstern. RX liegt südlich des Felds A3, das bei Zeile 383 endet. Die beiden östlichen Fenster zeigen [Keil B und den oberen Abschnitt des Streifens A](overview.md). In der Übersicht und in diesen beiden Fenstern werden die Grauwerte von 108 bis 221 gespreizt. Die Maßstäbe beziehen sich auf das lokale Raster.

**Daten** · NASA/JPL Magellan · [USGS FMAP](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) · [Auflösung](https://pubs.usgs.gov/publication/70016575) · [Interpretation von Radarhelligkeit](https://www.lpi.usra.edu/publications/slidesets/venus/slide_6.shtml)

[Weitere Messstrecken im benachbarten Gelände](overview.md)

## A3 und B3 im selben Bild

Unter [A3 und B3 vergleichen](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3APIA00149&view=1&layers=pyramid&centre=64.779849,6.192885#radar) umrahmt die weiße Linie das Feld A3. Das türkise Quadrat markiert den [stärksten Versuch der Standardsuche](../layers/run.json) in B3. Seine Mitte liegt bei (882,5 / 694,5) im korrigierten Raster. Die 1,95 km geben die Seitenlänge der Schablone an. Der Formwert von 0,51724 beschreibt ausschließlich diese südliche Stelle. Er erlaubt keine Aussage über die Kante in A3.
