# Wie ungewöhnlich ist die Umgebung?

Die [Zusatzmessung](../../tools/terrain_predict.py) beschreibt Muster im Radarbild nach der ersten Sichtung. Sie ändert weder Prüfpriorität noch Flächenbilanz. Eine geometrische Ähnlichkeit kann durch natürliche Rippen, Bildverarbeitung oder Zufall entstehen. Die [Gegenproben](../review/counterchecks.md) helfen bei der Prüfung.

## Was wird gemessen?

Alle Koordinaten beginnen links oben mit null. Die erste Zahl ist die Spalte, die zweite die Zeile. Die Messung arbeitet auf demselben metrischen Raster wie die [Punktmatrix](../review/matrix.md). Fehlende Werte müssen als NaN vorliegen. Jedes ausgewertete Zentrum braucht ein vollständiges Umfeld von 13 × 13 Pixeln. Bei weniger als 256 geeigneten Zentren oder fehlenden Nachbarpaaren bleiben die Messwerte leer. Die Kanten entstehen durch Gauß-Glättung mit σ = 1,1 Pixeln und einen Canny-Filter mit beiden Schwellen bei 40.

| Feld | Messung und Grenze |
| --- | --- |
| `boxes` | In vollständig prüfbaren 16er-Blöcken zählen wir Quadrate mit mindestens einem Kantenpixel bei Seitenlängen von 2, 4, 8 und 16 Pixeln. Bei mindestens vier belegten 16er-Blöcken messen wir die Steigung von log₂(Anzahl) gegen −log₂(Seite). Vier Skalen genügen für einen Texturvergleich. Fraktalität ist damit offen. |
| `network` | Bis zu 128 der längsten Hough-Segmente ab 17 Pixeln mit höchstens zwei Pixeln Lücke. Schnittpunkte ab 30° innerhalb beider Segmente werden im Umkreis von fünf Pixeln zusammengefasst. Der erste Winkel zählt. 80° bis 90° gelten als näherungsweise rechtwinklig. Benachbarte Knoten auf einem Segment ergeben eine Verbindung. Eine reale Kreuzung kann mehrere Kantenschnitte liefern. |
| `spaces` | Wir verbreitern Kanten um einen Pixel und suchen eingeschlossene Flächen mit vier Nachbarschaftsrichtungen. Kontakt zu Datenlücken oder zum unprüfbaren Rand schließt aus. Mindestgröße 48 Pixel, beide Seiten des umgebenden Rechtecks mindestens vier Pixel, Belegung ab 35 %. Die Beispiele nennen x, y, Breite, Höhe und Pixelzahl. Auch Kraterränder können solche Bereiche umschließen. |
| `triangles` | Bis zu 160 helle lokale Maxima mit mindestens acht Graustufen Abstand zum Mittel im 11er-Quadrat bilden mit ihren zwei nächsten Nachbarn Dreiecke. Seiten von 8 bis 120 Pixeln, Summe der beiden kürzeren mindestens 1,1-mal die längste. Jeder Vergleich braucht zwei Gruppen mit Schwerpunktabstand von mindestens zwei langen Seiten und Größenverhältnis ab 0,67. Die beiden kürzeren Seiten dividiert durch die längste dürfen jeweils um bis zu 0,03 abweichen. Drehung und Spiegelung bleiben möglich. Gruppen können an mehreren Vergleichen teilnehmen. |
| `strips` | Wir suchen gleichgerichtete Helligkeitssprünge entlang ganzer Zeilen oder Spalten. Mindestens 32 und mindestens 75 % der möglichen Nachbarpaare müssen prüfbar sein. Bei mindestens 65 % davon müssen sich die ungeglätteten Rasterwerte um mindestens acht Graustufen im selben Sinn ändern. Der Index zeigt die zweite Zeile oder Spalte des Sprungs. Schräge oder schwache Nähte können entgehen. |

Bei einer Streifenwarnung zuerst die benachbarten Zeilen oder Spalten entlang der vermuteten Naht prüfen. Anschließend die Stelle mit den [Magellan-Bahnbildern im PDS](https://pds-geosciences.wustl.edu/missions/magellan/fbidr/) vergleichen. Dasselbe Bahnbild in zwei Mosaiken zählt nur einmal.

## Vergleich mit anderen Gebieten

Vor der Auswertung räumlich getrennte Kontrollgebiete in derselben Blickrichtung und im selben Maßstab auswählen. Soweit möglich auch Relief und geologische Einheit abgleichen. Als Eingabe dienen bereits geprüfte Raster mit Grauwerten zwischen 0 und 255.

```python
from tools.terrain_predict import scan, compare

target = scan(target_grid)
controls = [scan(grid) for grid in control_grids]
summary = compare(target, controls)
```

Der Vergleich entfernt das Zielbild und exakte Wiederholungen anhand des Rasterinhalts. Verschiedene Ausschnitte desselben Gebiets müssen vorab ausgeschlossen werden. Die Zahl der geeigneten Zentren darf zwischen dem 0,8- und 1,25-Fachen liegen. Die Helligkeitsmediane dürfen höchstens 25 Graustufen auseinanderliegen. Als lokales Texturmaß verwenden wir den Median der absoluten Differenzen direkter horizontaler und vertikaler Nachbarn. Nach Addition von eins zu beiden Werten muss ihr Verhältnis zwischen 0,625 und 1,6 liegen. Diese Bildmerkmale bestimmen keine Gesteinsart.

`matched` zählt passende Vergleichsbilder. Je Messwert zählt `n` die verfügbaren Vergleiche und `atLeast` die mindestens ebenso hohen Werte. Bei weniger als fünf vergleichbaren Werten oder fehlender Zielmessung bleibt `atLeast` leer. Das Ergebnis beschreibt diese einzelne Stichprobe. Überlappungen, viele Suchversuche und die feste Auswahl der stärksten Merkmale begrenzen die Aussage. Eine globale Fehlalarmquote ist daraus nicht ableitbar.

[Tests](../../tests/test_pyramids_terrain_predict.py) prüfen unter anderem ein gedrehtes Dreieckspaar, Lücken in einer geschlossenen Fläche, Streifen in beiden Richtungen und das Verwerfen doppelter Kontrollen.
