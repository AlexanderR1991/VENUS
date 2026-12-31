# Wiederholen sich die Außenkanten im Inneren?

Eine offene Außenkontur kann zwei kürzere, ähnlich geneigte Linien enthalten. Wir suchen in den gemessenen Grauwerten nach diesen Linien. Eine fehlende Verbindung bleibt offen. Der Befund beschreibt Richtungen im Bild. Er erlaubt keine Aussage über Bauwerke, Höhe oder Alter.

## Im Suchlauf

Nach den festgehaltenen Blindnotizen schreibt `python -m tools.visual_review focus --id JOB` neben den übrigen Hilfswerten `nested-edges.json` in den lokalen Ordner der Sichtung. Prüfe jede gemeldete Stelle am unmarkierten Raster. Dokumentiere neue Beobachtungen getrennt. Das Zusatzverfahren ändert weder Flächen noch Farben, Reihenfolge oder frühere Messbelege.

Für einen versiegelten Lauf mit lokal vorhandenen FMAP-Streifen und für die sieben registrierten Linksblicke lässt sich die Messung wiederholen.

```bash
python -m tools.nested_edges --id B151-240
python -m tools.nested_edges --pilot
python -m unittest discover -s tests -p 'test_pyramids_nested_edges.py' -v
```

Der Bericht enthält die Quellprüfsummen, Methodenversion und je Ansicht bis zu fünf räumlich getrennt ausgewählte Vorschläge. Die Zahlen `tested` und `supported` zählen Kombinationen vor der Zusammenfassung. Mehrere Kombinationen können dieselbe Stelle beschreiben. Die Koordinaten beziehen sich auf das entzerrte Messraster in Pixeln, x nach rechts, y nach unten. Winkel laufen von der positiven x-Achse im Uhrzeigersinn modulo 180°. Für die Abweichung im Inneren zählt die nähere der zwei zueinander senkrechten Achsen.

## Was die Messung verlangt

1. OpenCV LSD sucht nach einer Gauß-Glättung (5 × 5, σ 1,1) Strecken ab 12 Pixeln. Eine äußere Strecke von 42 bis 320 Pixeln braucht an beiden Enden jeweils einen annähernd senkrechten Schenkel auf derselben Seite. Er darf 32 bis 160 Prozent ihrer Länge haben. Die äußeren Ecklücken dürfen 12 Prozent der Basislänge betragen, begrenzt auf 5 bis 12 Pixel. Die Winkeltoleranz beträgt 9°. Die längere Seite bestimmt die Suchtiefe. Eine vierte Kante wird nicht vorausgesetzt.
2. Zwei eigenständige innere Strecken müssen zur selben Achse passen und untereinander parallel sein. Beide Enden bleiben mindestens 9 Prozent der kleineren Außenabmessung oder 6 Pixel vom Rand entfernt, je nachdem, was größer ist. Die längere Innenstrecke misst 14 bis 64 Prozent der zugehörigen Ausdehnung, die kürzere mindestens 10 Prozent. Beide überlappen in der Projektion um mindestens 40 Prozent der kürzeren Länge. Ihr Querabstand beträgt 12 bis 60 Prozent der Querausdehnung und mindestens 9 Pixel.
3. `parallelOnly` bezeichnet dieses Richtungspaar. Für `innerU` muss eine weitere annähernd senkrechte Strecke mit beiden Enden bis auf 5 Pixel an die inneren Linienenden reichen. Die Öffnungen dürfen in unterschiedliche Richtungen zeigen. Die Segmentfolge im Bericht ist Außenbasis, zwei Schenkel, inneres Paar und gegebenenfalls Querverbindung.
4. An jeder Strecke vergleichen wir beidseits im Abstand von 2,5 Pixeln das ungeglättete Raster. Mindestens 60 Prozent der Abtastungen müssen einen Sprung von mindestens 8 Graustufen mit gleichem Vorzeichen zeigen. Das Vorzeichen darf von Linie zu Linie und mit dem Blick wechseln. Lücken im umschließenden Prüfrechteck einschließlich 5 Pixel Rand schließen die Messung aus.
5. Zuerst kommen Vorschläge mit Querlinie, dann entscheiden die schwächste Kante, das Mittel und die Größe. Erst nach der Auswahl messen wir an denselben Endpunkten im Gegenblick und an vier um die längere Prüfrechteckseite versetzten Orten im Ausgangsbild. Eine Verschiebung der Suche zur Verbesserung des Gegenwerts ist ausgeschlossen. `null` bedeutet fehlende Abdeckung. Bei hohem Versatzwert die Umgebung auf durchgehende Streifen prüfen.

## Grenzen und Gegenproben

Auch Störungen, breite Bänder und sich kreuzende Bruchsysteme können passende Kanten liefern. Eine schwache oder unterbrochene Ecke kann der Suche entgehen. Geometrisch verschobene Radaransichten können im festen Vergleich scheitern. Die Grenzwerte sind explorativ. Ein Maximalwert nach vielen Versuchen ist keine Signifikanzangabe.

Die Tests trennen offene Paare von Querlinien und prüfen Spiegelung, Drehung, Rauschen, Kontrastumkehr, versetzte Muster, Lücken, Einzelnaht und parallele Rücken. Auf dem vorab festgelegten Mittelausschnitt von PIA00147 vergleichen wir ein künstlich eingeblendetes, kontrastreiches Muster mit dem unveränderten Gelände. Das prüft die technische Wiederfindung. Das separate Siebenerpanel einschließlich PIA00084 hat keine vorgegebenen Trefferzahlen und liefert keine Fehlalarmrate.

**English.** After blind review, inspect `nested-edges.json` against the original FMAP grids. `parallelOnly` marks a pair of aligned interior lines. `innerU` also requires a measured transverse connection. Opposite and displaced checks reuse the measured segments without refitting. Missing coverage remains unknown. No colour, area or origin is inferred.
