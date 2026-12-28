# Gizeh 03 · Die Nordprobe

[Farben auf der Venus](https://alexanderr1991.github.io/VENUS/#radar) · [Koordinaten und Bildnachweise](windows.json) · [Alle Messungen](results.json) · [Rechenweg](../../tools/giza_compass.py)

**Vier neue Messfenster, kein Treffer.** Südöstlich von Beta Regio erreicht das beste nordorientierte Quadratpaar 0,465. Es müsste mindestens 0,70 erreichen. Am vorhergesagten Ort des dritten Quadrats liegt der Wert bei 0,209. Das stärkste Paar im gesamten Vergleich taucht bei einer gedrehten Kontrollvorlage im Inneren von Ovda auf. Auch dort bleibt die dritte Position schwach.

## Zwei Orte auf demselben Meridian

[![Bergrücken und Querbrüche am Nordrand von Ovda](../../site/media/radar/PIA00242.jpg)](https://alexanderr1991.github.io/VENUS/VENUS-01.html#PIA00242)

**1° N, 81° O** · Am Nordrand von Ovda schneiden Dehnungsbrüche mehrere Bergrücken rechtwinklig. Ihre Breite von 8 bis 15 km liegt teils im Größenbereich unserer Schablone. [NASA/JPL · PIA00242](https://science.nasa.gov/photojournal/venus-ovda-regio-2/)

[![Schräg gekreuzte Strukturen im Inneren von Ovda](../../site/media/radar/PIA00218.jpg)](https://alexanderr1991.github.io/VENUS/VENUS-01.html#PIA00218)

**1° S, 81° O** · Rund 211 km weiter südlich durchschneiden jüngere Brüche ein älteres System aus Rücken und Tälern. Die beiden Bildmitten sind gerundet. Beide Übersichten stammen aus dem November 1990. [NASA/JPL · PIA00218](https://www.jpl.nasa.gov/images/pia00218-venus-interior-of-ovda-regio/)

Die verlinkten Übersichten zeigen die Landschaft im größeren Zusammenhang. Ein Klick öffnet den jeweiligen **kleineren FMAP-Ausschnitt** im Atlas. Das südliche Fenster liegt im Bereich eines früheren [Mustervergleichs](../motifs/). Hier untersuchen wir die Ausrichtung einer Dreiergruppe. Die Auswahl der vier Orte war gezielt, die Stichprobe ist nicht repräsentativ.

## Was kommt aus Gizeh?

Cheops und Chephren sind mit ihren Seiten bis auf wenige Bogenminuten an den Himmelsrichtungen ausgerichtet. Die Vermessung von [Nell und Ruggles, S. 28–32](https://arxiv.org/pdf/1302.5622#page=28) zeigt zugleich kleine Unterschiede zwischen den Seiten. Fünf Bogenminuten verändern die Lage am Ende einer 12 km langen Seite um etwa 17 m. Das liegt unter einem 75-m-Rasterschritt. Die [physische Radarauflösung](https://ntrs.nasa.gov/citations/19910048870) beträgt etwa 120 bis 300 m.

Wir übertragen deshalb nur einen groben Orientierungstest auf den jeweiligen Kartennorden der Venus. Die historische Messachse aus dem [ersten Versuch](../giza.md) gilt näherungsweise als Nordachse. Die Reihenfolge Cheops → Chephren → Mykerinos bleibt erhalten, die Zentren wandern nach Südwesten. Die Suche prüft stark vergrößerte Grundrisse. Eine Verbindung der Erbauer mit der Venus lässt sich weder aus der Himmelsrichtung noch aus einer Bildähnlichkeit ableiten.

## Ergebnisse auf derselben Skala

Jede Zelle zeigt das Maximum des schwächeren Kantenwerts von A und B. Die letzte Spalte gehört nur zum Nordtest. Werte sind auf drei Nachkommastellen gerundet.

| Messfenster im 3D-Atlas | Nord ±5° | +30° ±5° | −30° ±5° | C / Spiegelort im Nordtest |
| --- | ---: | ---: | ---: | ---: |
| [Ovda · Nordrand](https://alexanderr1991.github.io/VENUS/VENUS-01.html#PIA00242) | 0,438 | 0,405 | 0,413 | 0,042 / 0,218 |
| [Ovda · Inneres](https://alexanderr1991.github.io/VENUS/VENUS-01.html#PIA00218) | 0,399 | 0,485 | 0,481 | 0,053 / 0,335 |
| [Südöstlich von Beta Regio](https://alexanderr1991.github.io/VENUS/VENUS-01.html#PIA00205) | 0,465 | 0,378 | 0,393 | 0,209 / 0,029 |
| [Atla Regio](https://alexanderr1991.github.io/VENUS/VENUS-01.html#PIA00201) | 0,394 | 0,383 | 0,366 | 0,075 / 0,036 |

- Alle vier Messfenster stammen aus dem [Magellan-Linksblick](../../atlas/sources.json). Die PNG-Dateien enthalten die unveränderten Graustufen. Nach Breitenkorrektur umfasst jedes Fenster 768 × 512 Rasterzellen, etwa 57,6 × 38,4 km. Keine Nullstellen. Keine Messung am schwarzen Rand des [JPL-Testbilds bei Beta Regio](https://science.nasa.gov/photojournal/venus-first-radar-test/). [Atla · Übersicht und Lavakanal](https://science.nasa.gov/photojournal/venus-volcanic-features-in-atla-region/).
- Die Suche dreht die gesamte Anordnung in 1°-Schritten. Nominale Seitenlängen von A sind 48 bis 160 Zellen in neun Stufen, pro Stufe neun Größenfaktoren von 0,94 bis 1,06. Pro Winkel und Stufe werden bis zu zwölf starke Vorschläge für A auf einem 3 × 3-Raster mit Schrittweite von 1/48 der nominalen Seitenlänge geprüft.
- Nur A und B bestimmen die beste Lage. Erst danach bewerten wir C und seinen Spiegelort. Die Messfläche muss an allen vier Positionen verfügbar sein. Jedes Quadrat braucht vier kohärente Kanten mit mindestens 0,70. Die [Kantenformel](../../tools/giza_geometry.py) misst Kontrast. Die Werte sind keine Wahrscheinlichkeiten.
- 73.801 auswertbare A/B-Varianten im Nordsektor, 125.603 bei +30° und 71.944 bei −30°. Zusammen 271.348 stark überlappende Varianten. Bildrand und Vorauswahl lassen unterschiedlich viele Paare zu. Aus den Maxima folgt kein Signifikanztest. Der Filter kann schwache oder verdeckte Formen übersehen.

### Gegenproben und Grenzen

Bei sechs künstlichen Dreiergruppen auf demselben Rauschhintergrund fand das grobe Verfahren nur eine vollständig. Daraufhin ergänzten wir das 3 × 3-Raster. Es fand fünf von sechs wieder. Bei 64 Zellen lag C mit 0,688 unter der Schwelle. Ohne das dritte Quadrat gab es in sechs Versuchen keine vollständige Meldung. Das sind Entwicklungsbeispiele mit starkem Kontrast, keine Schätzung der Trefferquote für echte Bauwerke.

Die [vorherige Stichprobe](../giza-edges/) steht getrennt im Protokoll. Unter 36 frei gedrehten, bereits ausgewählten schwachen Paaren lag zunächst keine Achse innerhalb von 5° einer Himmelsrichtung. Nach Verfeinerung war es eine. Hier zählt jede Vierteldrehung gleich. Die neue Messung verlangt zusätzlich die geordnete Lage der Zentren.

### Nachrechnen

Mit Python 3.11, NumPy 1.26.4, Pillow 11.3.0 und SciPy 1.15.3 im Hauptverzeichnis ausführen.

```sh
python -m unittest discover -s tests -p 'test_giza*.py'
python -m tools.giza_compass > compass-run.json
cmp compass-run.json research/compass/results.json
```

Die [eingezeichneten Linien](../lines/) beantworten eine eigene Frage. Sie sind Vorschläge für gerade Bildstrukturen. Die Farbe eines Orts ist Veras persönliche Einschätzung, unabhängig von beiden Berechnungen.
