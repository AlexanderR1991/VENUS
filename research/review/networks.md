# Teilen sich zwei Flächen eine Kante?

[Liniennetz in Ovda öffnen](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=c15b9d8bca3f846f&net=1) · [Eigenes Bild lokal prüfen](https://alexanderr1991.github.io/VENUS/aufnahmen.html#network) · [Adivar im Gegenblick](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=b5c6f03f7d3df8e6&net=1) · [English viewer](https://alexanderr1991.github.io/VENUS/images.html?image=c15b9d8bca3f846f&net=1)

Ein Straßenplan kann gekrümmte Verbindungen und unterschiedlich breite Blöcke haben. Die [Gittersuche](../../tools/pyramid_grid.py) prüft regelmäßige Abstände. Diese Zusatzprobe verfolgt auch unregelmäßige Wege durch das Bild. In [Ovda Regio](https://science.nasa.gov/photojournal/venus-ovda-regio-2/) schneiden natürliche Brüche die Bergrücken teils rechtwinklig. Auch ein sauber gezeichnetes Netz lässt seine Entstehung offen.

## Im Bild

Öffne eine Aufnahme und schalte **Liniennetz** ein. Türkis folgt hellen, Orange dunklen Linien, weiße Punkte markieren Verzweigungen. Die Farben gelten nur für diese Zeichnung. Mit **Gröber** halbierst du beide Rastermaße. Vergleiche dasselbe Linienende und seine Nachbarn. Beim Wechsel in den Gegenblick entsteht eine neue Zeichnung. Im beschrifteten Detailpaar und im JPL-Kontext bleibt sie aus. Das verhindert, dass die Software eingezeichnete Ringe als Gelände auswertet.

Die Galerie nutzt kontrastangepasste, komprimierte Vorschaubilder, der Explorer die jeweilige FMAP-Ansicht. Der Browser begrenzt die längere Seite auf 768 Pixel. Transparente Bereiche und bei Radar Graustufen unter 8 gelten als Lücken. Diese Näherung kann dunkles Gelände ausblenden oder Kompressionsreste durchlassen. Ein eigenes JPG, PNG oder WebP bleibt im Browser. Dort zählt auch Schwarz als Bildinhalt. Das lokale Bild wird weder gespeichert noch als Messung eingetragen.

## Rechenweg

1. [Netzsuche](../../site/radar-network.mjs) auf einem Grauraster von 0 bis 255 ausführen. Fehlende Messwerte als NaN übergeben. Jedes Zentrum braucht eine vollständige Umgebung von 13 × 13 Pixeln.
2. Zweimal mit dem separierbaren Filter (1, 2, 1) / 4 glätten. In acht Richtungen beide Flanken in etwa drei Pixel Abstand mit der Mitte vergleichen. Zusätzlich diesen Kontrast über drei entlang der Linie versetzte Positionen mit Gewichten 1, 2, 1 prüfen. Je Richtung zählt der schwächste der vier Kontraste. Helle und dunkle Spuren bleiben getrennt.
3. Der Startwert ist das Maximum aus 9 und dem 1,7-Fachen des unteren Medians der gerundeten absoluten Glättungsreste. Benachbarte Pixel dürfen bis 68 % dieses Werts abfallen. Bei einer Lücke von einem Pixel genügen zwei belegte Pixel auf jeder Seite in gleicher Richtung. Fehlende Daten werden nie überbrückt.
4. Mit Zhang-Suen auf Mittellinien reduzieren. Kurze Endäste bis fünf Schritte und Komponenten unter 18 Pixeln verwerfen. Ein Knoten braucht mindestens drei Nachbarn, diagonale Abkürzungen um eine Ecke zählen einmal. Nahe Verzweigungen werden entlang des Netzes bis vier Schritte zusammengefasst. Der angezeigte Knoten ist der Verzweigungspixel am nächsten zum Gruppenschwerpunkt.
5. Zusammenhängende Innenflächen mit vier Nachbarrichtungen ab 48 Pixeln zählen. Kontakt zum unprüfbaren Bereich schließt aus. Ein Paar braucht mindestens sechs Linienpixel, die in ihrer Achterumgebung an genau diese beiden Innenflächen grenzen. Die Pixel können auf mehrere Abschnitte verteilt sein. Mehrere Paare können eine Fläche teilen.

Die Zählung addiert beide Helligkeitsrichtungen. Dieselbe Geländekante kann dadurch mehrfach erscheinen. Es gibt keine automatische Priorisierung, Datierung oder zusätzliche Suchfläche.

## Auflösung und Gegenproben

[Die Modellprobe](../../tests/network.mjs) verwendet zwei unterschiedlich breite Vierecke mit gemeinsamer Kante. Aus 384 × 384 Abtastungen entstehen durch Flächenmittel sechs Bildgrößen. Für 128, 96, 64, 48 und 32 Pixel Kantenlänge erkennt die Suche in allen acht getesteten Drehungen genau zwei Innenflächen, ein Paar und zwei Knoten. Bei 24 Pixeln gelingt das in keiner Drehung. Die Schwelle gilt nur für diese Zeichnung. Ein Ring ergibt eine Fläche, parallele Striche ergeben keine Verzweigung. Weitere Tests prüfen Gabel, Bogen, Kreuzung, Stufe, Rauschen, Unterbrechung und Datenloch.

Bei Magellan liegen zwischen Rasterpunkten rund 75 m. Die tatsächliche Auflösung liegt je nach Geometrie etwa bei 120 bis 280 m ([USGS, Venus Geologic Mappers’ Handbook](https://pubs.usgs.gov/of/1994/0438/report.pdf#page=8)). Glättung ist kein Modell der [vulkanischen und tektonischen Erneuerung](https://science.nasa.gov/venus/venus-facts/). Mit einem heutigen Stadtplan lässt sich die Lebensdauer eines Netzes über Milliarden Jahre nicht abschätzen.

## Was passiert auf echtem Gelände?

Die erste Fassung fand schon am Nordrand von Ovda [495 Flächenpaare](https://github.com/AlexanderR1991/VENUS/actions/runs/52842090178). Wir haben nach diesem Versuch die Richtungsprüfung ergänzt und die Kontrastanforderung angehoben. Die ersten vier Gebiete (TEST der früheren Liniensuche) sind deshalb Entwicklungsdaten für diese Methode. Erst danach kamen die sieben bereits archivierten Gebiete ab Maxwell hinzu (TRAIN der früheren Suche). Die Rollen gelten jeweils nur für das genannte Verfahren.

[Linksblick auf den metrisch korrigierten Originalrastern](https://github.com/AlexanderR1991/VENUS/actions/runs/52842605638). Die Links öffnen jeweils die verkleinerte Vorschau. Deren Werte können deutlich abweichen.

| Gebiet | Kennung | Knoten | Innenflächen | Paare |
| --- | --- | ---: | ---: | ---: |
| [Ovda · Nordrand](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=c15b9d8bca3f846f&net=1) | PIA00242 | 32 | 0 | 0 |
| [Ovda · Inneres](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=891527c42043cc2a&net=1) | PIA00218 | 216 | 2 | 0 |
| [Südöstlich von Beta Regio](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=e3cf793ef1c7305b&net=1) | PIA00205 | 6 | 0 | 0 |
| [Atla Regio](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=b8be9dd046af32ad&net=1) | PIA00201 | 49 | 0 | 0 |
| [Maxwell Montes](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=68c56e152c6399af&net=1) | PIA00149 | 176 | 2 | 0 |
| [Danu Montes](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=701e85a26cfd9a79&net=1) | PIA00249 | 74 | 1 | 0 |
| [Eistla Regio](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=4d5372715362b5dd&net=1) | PIA00084 | 58 | 2 | 0 |
| [Jeanne](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=81cf806cfbc656e2&net=1) | PIA00472 | 80 | 2 | 0 |
| [Adivar](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=b5c6f03f7d3df8e6&net=1) | PIA00083 | 190 | 4 | 0 |
| [Maat Mons](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=21cb28d12d37e163&net=1) | PIA00106 | 59 | 0 | 0 |
| [Alpha Regio](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=c787d847a118769c&net=1) | PIA00147 | 611 | 12 | 3 |

Weniger gezeichnete Linien zeigen zunächst nur die strengere Auswahl. Wie viele echte Strukturen dadurch entgehen, ist unbekannt. Die Zahlen sind keine Fehlalarmraten. Die Flächen der ersten vier Bilder sind kleiner.

### Gleiche Stelle oder auch nebenan?

In zwei Gebieten gibt es im Vergleichssatz einen registrierten Rechtsblick. Jeder prüfbare Knoten links bekommt drei gleich große Suchfenster rechts. Ein beliebiger heller oder dunkler Knoten im 5 × 5-Fenster genügt. Die Fensterzentren liegen an der Sollstelle und jeweils 16 Pixel links und rechts davon. Nur bei vollständiger Deckung aller drei Fenster mitsamt Filterumgebung zählt der Vergleich. Knoten können denselben Partner haben. Die Zahlen sind deshalb keine unabhängigen Bestätigungen.

| Linksblick → Rechtsblick | Prüfbare Knoten | Sollstelle | −16 px | +16 px | Paare links / rechts |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Adivar](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=b5c6f03f7d3df8e6&net=1) | 190 | 8 | 7 | 4 | 0 / 2 |
| [Maat Mons](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=21cb28d12d37e163&net=1) | 58 | 1 | 0 | 0 | 0 / 66 |

In Adivar liegt die erste Verschiebung nur einen Knoten hinter der Sollstelle. In Maat Mons hängen die geschlossenen Formen stark von der Aufnahme ab. Der Wechsel der Blickrichtung kann die Helligkeit und sichtbare Lage von Hängen verändern. Als Nächstes sollten vorab festgelegte Verzweigungen zusammen mit den Richtungen ihrer Arme auf räumlich getrennten Bildpaaren geprüft werden. Keine der Zahlen belegt eine Straße.

## Südpolarregion · B298-016

[Acht neue Ansichten](../survey/B298-016-network.json) nach Abschluss beider anonymen Lesungen. 51 helle und 39 dunkle Verzweigungen, zwei geschlossene helle Flächen, kein benachbartes Paar. Die Flächen in V298-017 und V298-021 liegen auf körnigen Diagonalen. In V298-017 bleibt bei allen vier Startlagen einer 2 × 2-Mittelung am selben Ort keine geschlossene Fläche erhalten. Die Filterbreite in Metern verändert sich ebenfalls. [Beide Ausschnitte und die Maßstabsprobe](../survey/B298-016.md#zwei-geschlossene-linien) · [Linien im Atlas einblenden](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV298-021&view=1&layers=pyramid&pegel=370#radar).

## Hochland am Äquator · B151-240

Was bleibt, wenn der Detektor Lücken von einem Pixel offen lässt? Der [Prüfplan](../survey/B151-240-plan.md) verlangt für jede Fläche im Standardlauf eine feste Lage und dieselbe Helligkeitsrichtung. Die gemeinsamen Innenpixel müssen mindestens die Hälfte der Vereinigung beider Innenflächen ausmachen. Die größte relative Überdeckung bekommt zuerst einen Partner, bei Gleichstand entscheidet die Rasterfolge. Jede Fläche zählt höchstens einmal. Die Schwelle für den Linienkontrast bleibt in beiden Varianten je Bild gleich.

| Linien in 16 Ansichten | Knoten | Geschlossene Flächen | Benachbarte Paare | Im Gegenblick wiedererkannt / prüfbar |
| --- | ---: | ---: | ---: | ---: |
| Hell, Standard | 5.349 | 182 | 15 | 0 / 165 |
| Dunkel, Standard | 3.308 | 121 | 12 | 0 / 108 |
| Hell, Lücken offen | 2.886 | 40 | 1 | 0 / 33 |
| Dunkel, Lücken offen | 1.725 | 29 | 1 | 0 / 26 |

**65 von 303** Standardflächen erfüllen die Regel auch ohne Lückenschluss im selben Bild, darunter 39 helle und 26 dunkle. In [V151-242 rechts](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=f3afe436d28ddddd&net=1) bleiben bei (1114, 216) alle 54 Innenpixel und 27 Randpixel erhalten. Im Linksblick überlappt dort keine erfasste helle Fläche. Die Galerie verwendet eine verkleinerte Vorschau. Die Koordinaten beziehen sich auf das metrische Raster.

Der Gegenblick verlangt gültige Filterzentren auf der gesamten Ausgangsfläche. Das fehlt im [Standardlauf](../survey/B151-240-network.json) bei 30 Flächen und im [Lauf ohne Lückenschluss](../survey/B151-240-bridge.json) bei zehn. Die größte Überdeckung im Standardlauf findet sich nachträglich in [V151-244](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=bd9a5b1896ae34ff&net=1) bei (1139, 735). Beide hellen Flächen teilen 69 von 202 Pixeln der Vereinigung. Drei Randpixel stimmen überein. Ohne Lückenschluss überlappt in beiden Ansichten keine erfasste helle Fläche mehr die jeweilige Ausgangsfläche. Die beiden Blickrichtungen zählen als getrennte Prüfungen derselben Stelle.

[Bericht](../survey/B151-240.md) · [Vergleich wiederholen](../survey/B151-240-bridge.py)

## Wiederholen

Mit Node und den Python-Paketen aus `requirements-scan.txt` im Hauptverzeichnis ausführen.

```sh
node tests/network.mjs
python -m tools.network_trial --controls
python -m unittest discover -s tests -p 'test_pyramids_network.py'
```

[Auswertung](../../tools/network_trial.py) für ein weiteres, bereits visuell abgeschlossenes Paket mit `python -m tools.network_trial --id B153-016`. Nur bei fehlenden Originalen `--download` ergänzen. Die Ausgabe enthält Prüfsummen, beide Helligkeitsrichtungen und für verfügbare Bildpaare beide Vergleichsrichtungen. Ein fehlender Gegenblick oder keine prüfbaren Knoten ergeben `null`. Kein Eintrag im Atlas wird geändert.

**English.** Toggle **Line network** on an image, then compare **Coarser** and **Opposite look** when available. Cyan traces bright ridges, amber traces dark ones. White dots are junctions. Cell pairs share at least six boundary pixels. Preview compression, fractures and radar geometry can create or erase apparent networks. Local image tests run in your browser. The tables above refer to verified metric rasters. This tool cannot identify roads or date a feature.
