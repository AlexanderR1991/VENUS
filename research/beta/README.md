# Ein heller Streifen südöstlich von Beta Regio

## Prüfplan vor dem Blick in die Nachbarfenster

Festgelegt am 28.12.2026 UTC. Dies ist ein lokal fixierter Entwurf, keine öffentliche Vorregistrierung.

- Ausgangspunkt ist ausschließlich die erste 10,8-km-Linie (113°) in [PIA00205](../../site/media/radar/lines.json). Wir verlängern die Gerade durch beide gespeicherten Endpunkte im ebenen Kartenausschnitt. Die zweite Markierung wird nicht zur Korrektur genutzt. Ein Fenster misst in dieser Näherung 768 × 512 Schritte zu 75 m. Für alle Fenster gilt die Breitenkorrektur des Ausgangsbilds.
- Wir prüfen drei zusätzliche, disjunkte Fenster im Magellan-Linksblick. Relativ zur linken oberen Ecke des Ausgangsbilds sind sie um (0, −512), (823, 0) und (1646, 384) Originalspalten und Zeilen verschoben. Kein Streifen wird nachträglich verschoben.
- Entlang der verlängerten Linie vergleichen wir alle 75 m die mittleren Grauwerte in der Mitte (−3 bis +3 Schritte) mit den beiden Flanken (7 bis 11 Schritte auf jeder Seite). Der Kontrast ist der Mittelwert in der Mitte minus das Mittel der beiden Flanken. Dieselbe Rechnung erfolgt für parallele Kontrolllinien im Abstand ±16, ±32 und ±48 Schritte. Nur der gemeinsame vollständig gedeckte Bereich zählt.
- Aus 40 aufeinanderfolgenden Messorten entstehen 3-km-Blöcke. Der erste Block liegt am westlichen Ende der gemeinsamen Abdeckung. Ein Block gilt als hell, wenn der mittlere Kontrast mindestens 12 Graustufen beträgt und mindestens 60 % der Orte positiven Kontrast haben. Für eine durchgehende Fortsetzung im Fenster fordern wir mindestens drei vollständige Blöcke, mindestens zwei Drittel helle Blöcke und mehr helle Blöcke als auf jeder der sechs Kontrolllinien. Bei fehlenden Daten bleiben betroffene Blöcke offen.
- Ein zusätzlicher Suchlauf darf seitliche Abweichungen und Knicke untersuchen. Seine Ergebnisse bleiben getrennt von der Prüfung der festgelegten Linie.

## Der Streifen knickt nach Nordwesten ab

[Gerade und nachverfolgte Stücke vergleichen](https://alexanderr1991.github.io/VENUS/?bild=BETA-N&spur=1#radar) · [Vier Fenster im Atlas](https://alexanderr1991.github.io/VENUS/VENUS-01.html#BETA-N) · [Lernversuch](detector.md) · [Gizeh-Gegenprobe](giza.md)

**Die helle Spur reicht über den nördlichen Bildrand hinaus. Die starre Verlängerung mit 113° verfehlt sie.** Im [Nordfenster auf dem Globus](https://alexanderr1991.github.io/VENUS/?bild=BETA-N#radar) folgt eine gesonderte, bewegliche Suche dem hellen Band über zehn aufeinanderfolgende Abschnitte mit zusammen rund 30,3 km. Am westlichen Ende liegt die Mitte des äußersten Abschnitts 3,83 km seitlich der Prognose, am östlichen Ende 0,90 km. Das sind Abstände quer zur Prognoselinie.

[![Die goldene Verlängerung verläuft unterhalb der türkis markierten Stücke im Nordfenster.](../../site/media/beta-verlauf.png)](https://alexanderr1991.github.io/VENUS/media/beta-verlauf.png)

Die Grafik zeigt die untere Hälfte des Nordfensters direkt über der oberen Hälfte des Ausgangsbilds. Beide wurden einzeln im Kontrast verstärkt. Die Punktlinie markiert die gemeinsame Bildkante. Die Lücke zwischen den türkis markierten Teilstücken bleibt offen. Gold gibt die vorhergesagte Richtung wieder, auch dort, wo sie das helle Band verfehlt.

[NASA/JPL](https://science.nasa.gov/photojournal/venus-first-radar-test/) beschreibt eine markante Störung im Gebiet. Alle vier Ausschnitte gehören zum selben Radarmosaik. Die benachbarten Pixel erweitern die räumliche Abdeckung. Eine Bestätigung mit einem zweiten Instrument oder aus einer anderen Blickrichtung steht aus.

| Fenster | Helle Blöcke auf der Prognose | Helle Blöcke auf den sechs Parallelen | Bewegliche Suche |
| --- | ---: | --- | ---: |
| [Ausgangsbild](https://alexanderr1991.github.io/VENUS/?bild=PIA00205#radar) | 5 / 6 | 0, 0, 0, 0, 0, 0 | 5 Abschnitte |
| [Nord](north.png) | 0 / 6 | 1, 1, 0, 0, 0, 0 | 10 Abschnitte |
| [Ost](east.png) | 0 / 18 | 0, 0, 0, 0, 0, 0 | 0 |
| [Weiter östlich](far.png) | 0 / 19 | 0, 0, 0, 0, 0, 0 | 0 |

Die sechs Kontrollen liegen bei −3,6, −2,4, −1,2, +1,2, +2,4 und +3,6 km. Positive Werte zeigen quer zum Verlauf nach Südwesten. Die ursprüngliche Richtung stammt aus dem Ausgangsbild, das daher nur zur Kontrolle dient. In den drei neuen Fenstern erreicht **keiner von 43** gemeinsam messbaren Blöcken auf der Prognoselinie die Schwelle. Durch das gemeinsame Messfeld der Kontrolllinien fehlen die Ränder. Benachbarte Blöcke können voneinander abhängen. Kurze Ansätze, geringerer Kontrast oder größere Richtungswechsel bleiben möglich.

### Was passiert direkt an der gemeinsamen Bildkante?

Wir untersuchten nach Sichtung zusätzlich die obersten Zeilen des Ausgangsbilds und die untersten des Nordfensters. Für jede Zeile korrigieren wir die Lage gemäß der ursprünglichen Richtung. Wir suchen bis 96 Rasterschritte beiderseits der Prognose die sieben benachbarten Spalten mit dem höchsten mittleren Grauwert. Die folgende Tabelle nennt den Mittelpunkt der Gruppe, gemessen in Schritten zu etwa 75 m östlich der Prognose.

| Zeilen je Seite | Nord | Ausgangsbild | Differenz |
| ---: | ---: | ---: | ---: |
| 3 | 24 | 23 | 1 |
| 6 | 25 | 22 | 3 |
| 9 | 25 | 21 | 4 |
| 12 | 25 | 19 | 6 |

Die hellen Zonen treffen an der Bildkante dicht beieinander ein. Die Differenz wächst mit der betrachteten Tiefe. Die Zeilengruppen überlappen sich. Das Raster ist feiner als die [physische Auflösung des Radars](https://ntrs.nasa.gov/citations/19910048870). Die Differenz von einem Rasterschritt belegt daher keine metergenaue Deckung.

### Wie die bewegliche Suche funktioniert

Diese zweite Auswertung entstand **nach Sichtung** der Bilder. Pro 40-Schritt-Intervall darf der Mittelpunkt um bis zu 96 Schritte (7,2 km) quer wandern. Die seitliche Änderung zwischen den Enden reicht von −12 bis +12 Schritten in Zweierschritten. Der Kontrast wird entlang der ursprünglichen Querrichtung gemessen. Die Suche prüft auch je einen Randblock vor und hinter dem rechnerischen Durchgang. Sie lässt nur Abschnitte mit vollständiger Abdeckung und messbarer paralleler Referenz am gleichen seitlichen Versatz zu. Diese letzte Regel vermeidet den in einer künstlichen Gegenprobe beobachteten Scheinknick am Bildrand.

Pro Intervall gewinnt der höchste mittlere Kontrast ab 22 Graustufen, sofern mindestens 80 % der Werte über acht liegen. Ein Abschnitt bleibt nur erhalten, wenn er an einen direkt benachbarten Abschnitt bis auf sechs Schritte (450 m) anschließt. Längen summieren die einzelnen Abschnitte ohne Lückenfüllung. Der freie Suchraum begünstigt Zufallstreffer. Die Schätzung ist vom Suchkorridor abhängig. Der [trainierte Detektor](detector.md) prüft unabhängig davon gerade Teilstücke anderer Längen. Beide Verfahren nutzen dieselben Bilder. Ihre Längen dürfen nicht addiert werden.

### Nachrechnen

[Koordinaten und SHA-256 der neuen Fenster](windows.json) · [Ausgangsfenster](../compass/windows.json) · [FMAP-Quelle und Georeferenzierung](../../atlas/sources.json) · [Messwerte und Bildkoordinaten](results.json) · [Programm](../../tools/beta_trace.py)

Die Spalten jedes Originalfensters werden von 823 auf 768 gemittelt, mit der mittleren Breite des Ausgangsbilds als gemeinsamer Näherung. Die 512 Zeilen bleiben erhalten. Bilineare Abtastung erfolgt an Pixelmitten. Alle normierten Koordinaten beginnen links oben an der Bildkante. Winkel zählen ab Nord im Uhrzeigersinn. Der am Anfang dieser Datei festgehaltene Prüfplan war vor dem ersten Bildvergleich lokal vorhanden (SHA-256 bis einschließlich des letzten Listenpunkts und seines Zeilenumbruchs `e4394148386b9aa22bf45b1bb39c720f12ff74498ac0a341fb98c0bc8ddd2c53`).

Mit Python 3.12, NumPy 1.26.4, SciPy 1.15.3 und Pillow 11.3.0 im Repository ausführen.

```sh
python -m unittest discover -s tests -p 'test_beta_trace.py' -v
python -m tools.beta_trace | cmp - research/beta/results.json
```
