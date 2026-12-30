# Maxwell Montes · Drei Ausschnitte im Vergleich

![Lage und Vergrößerung der drei Bildbereiche](closeup.png)

[Übersicht ohne Markierungen](context.png) · [Detail 3 ohne Markierungen](detail-3.png) · [FMAP-Quelldaten](../../atlas/tiles/PIA00149-Left.png)

**[Fünf dunkle Stellen nordwestlich des Dreiecks](reihen.md)** · Die Abstände liegen um einen Kilometer. An acht aus A3 abgeleiteten Nachbarstellen bleibt die vollständige Reihe aus.

**[57,6 km weiter nach Süden](sueden.md)** · Zwei Siebenerreihen im Linksbild, ein zweiter Radarwinkel und ein Rautenfeld am Westrand von Maxwell.

Die farbigen Ecken links zeigen die ungefähre Lage von drei Stellen. Die Ausschnitte rechts zeigen das Radarbild mit etwas Umgebung. Die horizontale Skala entspricht jeweils 1 km. Alle drei Vergrößerungen stammen aus derselben Aufnahme.

| Bereich | Mitte, ungefähr | Breite × Höhe der Auswahl |
| --- | --- | --- |
| 1 · zwei dunkle Streifen | 65,13° N · 6,41° O | 5 × 6 km |
| 2 · unterbrochene Bögen und Kanten | 65,05° N · 6,40° O | 13 × 9 km |
| 3 · kurze schräge Striche | 64,92° N · 6,47° O | 3,5 × 2,8 km |

Die Zahlen messen nur die jeweils ausgewählte Bildfläche. In Bereich 1 lassen sich zwei dunkle Streifen über rund 2 und 3 km verfolgen. Das sind visuelle Schätzungen. Auf dieser Aufnahme sind weder ein geschlossener Gebäudeumriss noch eine eindeutige Schrift zu erkennen. Helligkeit und Dunkelheit hängen unter anderem von der Lage des Hangs zum Radar und der Rauheit der Oberfläche ab.

## Maßlinie am kleinen Dreieck

Die helle Klammer auf der [Startseite](https://alexanderr1991.github.io/VENUS/) zeigt die **etwa 700 m lange linke Kante des kleinen dunklen Dreiecks**. Ein hellerer Zwischenraum trennt es vom langen Streifen darüber. Für die Messung zählen die beiden markierten Pixelmitten im [Feld A3](../PIA00149-A3.jpg). Sie liegen bei (241, 227) und (243, 236), gezählt ab (0, 0) links oben. Das Feld beginnt im korrigierten Raster bei (768, 0).

Die [Bildtafel](../../tools/stability.py) verwendet 1536 Spalten und den BOX-Filter. Nach Gauß-Glättung mit σ = 1,3 Rasterpunkten haben wir in den Spalten 238 bis 246 jeder Zeile den stärksten Helligkeitsabfall von links nach rechts gesucht. In den Zeilen 227 bis 236 übersteigt dieser Abfall fünf Grauwertstufen pro Rasterpunkt. In den direkt benachbarten Zeilen 226 und 237 fällt er schwächer aus. Der [Test am Radarbild](../../tests/test_pyramids_maxwell_edge.py) prüft diese Abgrenzung.

Der direkte Abstand beträgt √(2² + 9²) × 75 m ≈ 691 m. Bei schwächerer Glättung mit σ = 1,0 oder 0,7 verschiebt sich der obere Punkt um eine Spalte nach links, auf (240, 227). Dann sind es rund 712 m. Die Wahl des Bildbereichs und der Schwelle beeinflusst das Ergebnis. Die gerundete Länge beschreibt den Helligkeitsübergang im Bild. Ob ein Radarschatten vorliegt und welche Form das Gelände hat, bleibt offen.

## Ursprüngliche Bildtafel

Die folgenden Angaben beziehen sich auf die [statische Tafel oben](closeup.png). Die interaktive Ansicht zeigt inzwischen größere, teils verschobene Ausschnitte.

Aus dem Magellan-FMAP-Streifen PIA00149-Left mit 3634 × 768 Rasterwerten wird bei 65° N ein Bild mit 1536 × 768 Punkten im lokalen 75-m-Raster. Werte werden in der Breite flächengewichtet gemittelt. Die Übersicht entspricht dem Teilfenster ab Spalte 885 und Zeile 120 mit 240 × 435 Punkten. In dieser Übersicht wurden vor der Vergrößerung folgende Koordinaten ab links oben verwendet (x, y, Breite, Höhe).

- 1 · (94, 34, 66, 83)
- 2 · (37, 127, 169, 123)
- 3 · (138, 353, 47, 38)

Die Strecken in Bereich 1 laufen ungefähr von (93, 78) nach (99, 102) und von (117, 72) nach (128, 114). Die Wahl der Endpunkte ist subjektiv. Der erste Streifen verläuft nahe dem linken Rand der Auswahl. Die Grauwertspreizung 122 bis 208 ist in allen drei Bildern gleich. Die Vergrößerung wiederholt einzelne Rasterpunkte. Es wurden keine Konturen nachgezeichnet.

## Die drei Rahmen im Atlas

Die [interaktive Ansicht](../../site/maxwell.js) und der [3D-Atlas](https://alexanderr1991.github.io/VENUS/VENUS-01.html#PIA00149) zeigen dieselben drei Bereiche mit mehr Umgebung. Ihr quadratisches Übersichtsbild beginnt bei (854, 124) im korrigierten Raster und umfasst 420 × 420 Punkte. Alle Koordinaten in der Tabelle beziehen sich auf das **gesamte korrigierte Raster** von 1536 × 768 Punkten, gezählt ab (0, 0) links oben. Die Namen beschreiben, woran die Muster erinnern.

| Nr. | Muster | Spalte, Zeile | Breite × Höhe in Rasterpunkten |
| --- | --- | --- | --- |
| 1 | Pyramidenform | 964, 154 | 100 × 100 |
| 2 | Hörner | 904, 270 | 184 × 144 |
| 3 | RX | 998, 446 | 84 × 84 |

Im ersten Rahmen liegen die Messpunkte des kleinen Dreiecks bei (45, 73) und (47, 82), bezogen auf seine linke obere Ecke. Der zweite Rahmen reicht über den unteren Rand von A3 bei Zeile 383 hinaus. RX liegt vollständig südlich von A3. Die Übersicht spreizt die Grauwerte von 108 bis 221. Die Maßstäbe beziehen sich auf das lokale Raster.

## Filter der Nahansicht

Alle Modi verwenden dieselben flächengewichteten Rasterwerte der Aufnahme. Die Übersicht und die Messpunkte bleiben beim Wechsel unverändert. „Original“ zeigt die Grauwerte nach der Korrektur der Bildbreite. Bei 0 % Stärke liefert jeder Filter genau diese Ansicht.

- **Kontrast** spreizt die Helligkeit um den Grauwert 165. Helle oder dunkle Einzelheiten können dabei an den Grenzen der Darstellung verschwinden.
- **Glätten** mittelt in beiden Achsen mit den Gewichten 1, 4, 6, 4, 1 geteilt durch 16 und verstärkt den Kontrast. Das mindert die Körnung. Eng benachbarte Linien können dabei verschmelzen.
- **Kanten** färbt starke Helligkeitsänderungen in der geglätteten Aufnahme türkis. Der Betrag des Gradienten stammt aus zentralen Differenzen. Die Anzeige verbindet keine getrennten Konturen. Auch Körnung und natürliche Hänge erzeugen deutliche Übergänge.

Die Regler verändern nur das Bild rechts. Die Begriffe Pyramidenform, Hörner und RX beschreiben den visuellen Eindruck. Wer einer Linie folgen will, sollte denselben Abschnitt auch in der Originalansicht prüfen.

**Daten** · NASA/JPL Magellan · [USGS FMAP](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) · [Auflösung](https://pubs.usgs.gov/publication/70016575) · [Interpretation von Radarhelligkeit](https://www.lpi.usra.edu/publications/slidesets/venus/slide_6.shtml)

[Weitere Messstrecken im benachbarten Gelände](overview.md)

## A3 und B3 im selben Bild

Unter [A3 und B3 vergleichen](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3APIA00149&view=1&layers=pyramid&centre=64.779849,6.192885#radar) umrahmt die weiße Linie das Feld A3. Das türkise Quadrat markiert den [stärksten Versuch der Standardsuche](../layers/run.json) in B3. Seine Mitte liegt bei (882,5 / 694,5) im korrigierten Raster. Die 1,95 km geben die Seitenlänge der Schablone an. Der Formwert von 0,51724 beschreibt ausschließlich diese südliche Stelle. Er erlaubt keine Aussage über die Kante in A3.
