# Maxwell Montes · Größen im Radarbild

![Drei Messstrecken in einem Ausschnitt von Maxwell Montes](measure.png)

[Ohne Maßlinien](base.png) · [Knick und dunkler Keil, dreifach vergrößert](tip.png) · [Unteres Drittel, zweifach vergrößert](lower.png) · [FMAP-Ausgangsbild](../../atlas/tiles/PIA00149-Left.png)

Der abgebildete Bereich ist rund **54 × 48 km** groß und liegt um 65,017° N und 6,432° O. Er umfasst Teile mehrerer Atlasfelder. Die Kreise markieren visuell gewählte Endpunkte. Die Maßlinien sind seitlich versetzt. Gemessen wurde die direkte Entfernung auf der Karte, ohne Geländehöhen. Die Bildränder begrenzen die Auswahl.

| Strecke | Beobachtung | Start (x, y) | Ende (x, y) | Abstand, gerundet |
| --- | --- | --- | --- | --- |
| A | Heller, geknickter Streifen rechts oben | 506, 115 | 538, 320 | 16 km |
| B | Dunkler Keil neben dem Streifen | 524, 228 | 557, 261 | 3,5 km |
| C | Unterbrochenes diagonales Band bis zum unteren Bildrand | 161, 333 | 410, 638 | 30 km |

Die Strecken beschreiben die Spannweite von Kontrasten im Radarbild. Wo ein Geländeobjekt anfängt oder endet und ob alle Abschnitte einer Linie zusammengehören, ist damit nicht geklärt. Besonders bei B können andere plausible Endpunkte die Schätzung um mehrere hundert Meter ändern.

## Maßstab und Darstellung

Die Koordinaten in der Tabelle beziehen sich auf Pixelmittelpunkte in [base.png](base.png) ab (0, 0) links oben. Das Bild hat 724 × 644 Rasterpunkte. Ausgangspunkt ist die in [registered.json](../../atlas/registered.json) beschriebene Kachel PIA00149-Left mit 3634 × 768 Werten. Wie im Atlas wird die Breite bei 65° N auf 1536 Spalten korrigiert. Aus der ursprünglichen Kachel wurde ab Spalte 1570 und Zeile 39 gelesen. Für jede Zielspalte x wurden die Quellwerte im Intervall von 1570 + x × 3634/1536 bis 1570 + (x+1) × 3634/1536 anteilig gemittelt. Die Zeilen bleiben unverändert.

Ein Rasterabstand entspricht hier näherungsweise 75 m. Für die Messung wurden die Endpunkte zusätzlich über die Grenzen der Kachel in Breite und Länge umgerechnet und die kürzeste Strecke auf einer Kugel mit 6051 km Radius berechnet. Die Auflösung des Radars ist gröber als der Rasterabstand. Die Darstellung spreizt die Grauwerte 108 bis 221 linear. Außerhalb dieses Bereichs werden sie schwarz oder weiß dargestellt. Bei der Vergrößerung bleiben die einzelnen Rasterzellen sichtbar.

**Daten** · NASA/JPL Magellan SAR, [USGS FMAP Left Look](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) · [Bildauflösung](https://pubs.usgs.gov/publication/70016575) · [Wie Radarkontraste entstehen](https://www.lpi.usra.edu/publications/slidesets/venus/slide_6.shtml)
