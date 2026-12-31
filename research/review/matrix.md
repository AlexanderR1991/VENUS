# V194-106 · Sind die hellen Punkte ein Gitter?

[Stelle im Atlas öffnen](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A27d6549e&view=1&layers=visual&centre=-22.171184,-54.779372#radar) · [Neun Markierungen](targeted.json) · [Messprogramm](../../tools/point_matrix.py)

Im Atlas **„Punktmatrix unten rechts untersuchen“** öffnen und die neun Kreise ein- und ausblenden. Die Markierungen liegen oberhalb des nach rechts abknickenden Bogens, rund 10,5 km südöstlich des ursprünglichen Kreuzes. Der Schwerpunkt liegt ungefähr bei **22,226° S, 305,310° O**. Der Ausschnitt ist 4,8 km breit.

![Linksblick, 3 × 3 gemittelt, ohne Markierungen](../../site/media/radar/matrix-27d6549e.png)

**Blau wurde für die Nachprüfung dieser Aufnahme von Hand gesetzt.** Die ursprüngliche [Sichtprüfung zur Doppellinie](../survey/B194-104.md) bleibt im automatischen Verfahren Grün. Die beiden Stellen haben verschiedene Prüfaufgaben. Die Flächenbilanz bleibt unverändert.

## Was bleibt vom Muster?

Im 75-m-Raster wurde das Bildschirmbild anhand des Kreuzes und des Ausschnittrands zugeordnet und an den Grauwerten kontrolliert. Die neun roten Punkte sind eine von Hand getroffene Auswahl. Im Atlas schaltet „Glättung 3 × 3“ zwischen dem [ungeglätteten Raster](../../site/media/radar/matrix-27d6549e-raw.png) und dem Mittel um. Beide Ansichten verwenden denselben Kontrast und dieselben Markierungen. Sie verteilen sich auf ungefähr 1,1 × 1,4 km. Das Messprogramm verwendet die unmarkierten FMAP-Daten. Spalten und Zeilen beginnen bei null, x wächst nach rechts, y nach unten.

| Messung der rechten Spalte | Helligkeitsspitzen (x, y) | Ergebnis |
| --- | --- | --- |
| Mittel über 3 × 3 Pixel | (657, 581), (657, 587), (657, 593), (657, 599) | Drei Abstände von je sechs Rasterpunkten, rund 450 m |
| Ohne Glättung, nächste Maxima im Umkreis von einem Pixel je Achse | (657, 581), (657, 586), (656, 592), (656, 598) | Die Punkte verschieben sich. Der Abstand in Zeilen ist 5, 6 und 6. |
| Gauß-Filter, σ = 1,2 Pixel | (657, 581), (657, 587), (657, 594), (656, 598) | Alle vier bleiben nahe ihrer Ausgangslage. Der genaue Takt entfällt. |

**Die Fortsetzung nach links ist lückenhaft.** Bei gleicher Schrittweite liegen bei x = 651 und x = 645 jeweils nur zwei von vier erwarteten Stellen nahe einer Spitze. Nach rechts sind es zwei und null. Im selben Bild beginnt bei (1203, 488) eine weitere senkrechte Viererreihe mit sechs Pixeln Abstand im 3 × 3-Mittel. Radarkörnung, lokale Rippen und die Filterung bleiben mögliche Erklärungen. Ein auswertbarer FMAP-Gegenblick fehlt. Als nächste Kontrolle bietet sich eine weitere Aufnahme mit vergleichbarer Auflösung an, geprüft an den neun festgehaltenen Stellen ohne Nachjustierung.

## Wie häufig ist der Eindruck?

| Linksbilder | Viererreihen im 3 × 3-Mittel | Davon mit allen vier Maxima in beiden Filterkontrollen in der Nähe | Vollständige quadratische 3 × 3-Muster |
| --- | ---: | ---: | ---: |
| [B194-104 · Ausgangsgebiet](runs/matrix/B194-104.json), 8 Bilder | 60 | 14 | 0 |
| [B195-104 · südlicher Anschluss](runs/matrix/B195-104.json), 8 Bilder | 65 | 12 | 0 |

Die Suche nach diesen Abständen entstand am Ausgangsbild. Im Folgegebiet blieb die Einstellung gleich. Die 125 Viererreihen sind mögliche Ausgangspositionen, können sich überlappen und zählen keine Objekte. Auch die Filter nutzen dieselbe Aufnahme. Andere Winkel, Größen, dunkle Punkte und unvollständige Raster bleiben bei der Sichtprüfung wichtig.

Von den 125 Reihen bleiben bei 26 alle vier Maxima unter beiden Filterkontrollen in der Nähe. Bei dreien davon treffen zudem die ersten beiden parallelen Linien auf derselben Seite jeweils mindestens zwei von vier erwarteten Positionen. Dies sind V194-104 bei (346, 344), V194-106 bei (657, 581) und V194-111 bei (1486, 615). Im südlichen Anschluss erfüllt keine Reihe diese Kombination. Das Kriterium wurde nach Sichtung gewählt. Es beschreibt eine Ähnlichkeit und liefert keine statistische Signifikanz.

## Nachträgliche Gegenprobe in der Kontrollfläche

Für [B180-048](../survey/B180-048.md) war die Bildsichtung bereits abgeschlossen, als der Punkttest hinzukam. Mit unverändertem Verfahren finden sich in den [acht Linksbildern](runs/matrix/B180-048.json) 36 Viererreihen. Bei acht liegen alle vier Spitzen auch ungeglättet und im Gauß-Filter innerhalb der Toleranz. Ein vollständiges 3 × 3-Quadrat findet sich bei den geprüften Schritten in keinem Bild.

In V180-051 beginnt bei (328, 145) die einzige Reihe dieses Pakets, die zusätzlich auf derselben Seite in beiden Nachbarreihen mindestens zwei von vier erwarteten Positionen trifft. Im 3 × 3-Mittel folgen rechts von der ersten Spitze drei weitere in Schritten von sieben Pixeln, rund 525 m. Die beiden parallelen Reihen darunter besetzen jeweils nur die letzten beiden Positionen innerhalb der Toleranz. Im Gauß-Filter fehlt die zweite dieser Nachbarreihen ganz. Die nur teilweise gefüllten Reihen treten also auch im räumlich getrennten Kontrollgebiet auf.

Die drei Pakete enthalten unterschiedlich viele gültige Bildstellen. Rohe Anzahlen sind keine Häufigkeiten pro Fläche. Die Zusatzprobe ändert weder die erste Lesung noch die Farbe oder die Flächenbilanz. Zur Wiederholung mit lokalem Cache dient `python -m tools.point_matrix --id B180-048 --check`.

## Nördlicher Anschluss · B193-104

[Die vorab festgelegte Probe und das Bild](../survey/B193-104.md) zeigen zwei Viererreihen mit lückenhaften Parallelreihen unter 88 Ausgangsreihen. Keine der beiden steht senkrecht. In V193-104 fallen elf von zwölf Plätzen im geglätteten Bild auf, davon fünf exakt. In der vierten Reihe bleibt nur ein naher Treffer. Die Filter verwenden dieselbe Aufnahme. Rechtsblick und Stereo fehlen.

## Vierte Reihe · B186-024

[Die vorab festgelegte Fortsetzung](../survey/B186-024.md) prüft beide Seiten von 71 Viererreihen. Rechts liegt die vierte Reihe mit 60 von 256 Plätzen vor den versetzten Kontrollen mit 43 und 37. Links liegen 70 von 312 zwischen 82 und 69. Der [nachträgliche Übertrag](../survey/B186-024-opposite.json) vergleicht dieselben Stellen im anderen Blick. Dort treffen bei 30 von rechts übertragenen Reihen 47 von 240 Plätzen gegenüber 45 und 54. Von 69 vergleichbaren Startreihen zeigen im Gegenbild null alle vier Spitzen. Der [nächste Test](lessons/131-four-030.json) soll den Bildversatz außerhalb der Muster bestimmen.

## Vierte Reihe · B151-240

Im [Hochland](../survey/B151-240.md) bleiben von 86 Viererreihen links und 40 rechts nach dem Filtervergleich 13 und 7 übrig. Alle 40 Seiten sind auswertbar. Nur links erfüllen drei Seiten die [Voraussetzung](../survey/B151-240-plan.md) von mindestens zwei nahen Spitzen in jeder der beiden nächsten Reihen. Die [vierte Reihe](../survey/B151-240-rows.json) erreicht diese Zahl an keiner der drei vorhergesagten Stellen. Um drei Pixel zurückversetzt gelingt das zweimal, vorwärts einmal. Rechts gibt es keine vierte Reihe zu prüfen.

In V151-245 starten die vier Punkte bei (1494, 413) mit Schritt (0, 5). Die vierte Reihe liegt 15 Pixel weiter links. Beim nachträglichen Abgleich treffen beide Versätze dieselbe Spitze bei (1479, 425). Die Zielpunkte bei y = 425 und 426 liegen innerhalb der Toleranz von einem Pixel. Die Kontrollen sind also voneinander abhängig. Wiederholung nach der Punktmatrix mit `PYTHONPATH=. python research/survey/B151-240-rows.py`.

## Vierte Reihe · B192-104

Nördlich von B193-104 lassen sich 84 von 86 Viererreihen samt beiden Kontrollen prüfen. Bei den Diagonalen treffen in der vierten Reihe 59 von 288 Plätzen gegenüber 85 und 83 in den versetzten Kontrollen. Im [Bildvergleich](../survey/B192-104-four.svg) bleiben beim Abgleich aller drei Filter nur die vier Startplätze übrig. Die [Aufteilung nach Richtungen](../survey/B192-104.md) zeigt auch die kleinen Vorsprünge der waagerechten und senkrechten Reihen.

Der Rechtsblick fehlt. In der zusätzlichen [Lageprobe an B186-024](../survey/B192-104-alignment.json) lassen sich 57 frühere Reihen vor und nach Anpassung an ihre Umgebung vergleichen. In keinem der beiden Durchgänge kehrt eine volle Viererreihe im Gegenblick wieder. Nur zehnmal stimmen mindestens drei Außenfelder mit dem jeweiligen Median innerhalb der Toleranz überein.

## Vierte Reihe · B062-016

Im [Kontrollgebiet bei 50° Nord](../survey/B062-016.md) liegen die Diagonalen mit 27 von 104 Treffern vor den Kontrollen mit 21 und 19. Senkrechte und waagerechte Startreihen bleiben jeweils dahinter. Insgesamt ergeben sich 133 von 528 Treffern gegenüber 136 und 135. Zwei Seiten filterstabiler Reihen erreichen auf den ersten beiden Parallelen jeweils mindestens zwei Treffer. Nur die Diagonale in V062-020 erreicht auch in der vierten Reihe zwei. Im [senkrechten Beispiel V062-017](../survey/B062-016-four.svg) bleibt einer. Für beide fehlt der Rechtsblick.

## Ablauf bei jedem weiteren Paket

1. Zunächst auf den unmarkierten Tafeln Punkte, Reihen und Spalten beschreiben. Fehlende Stellen und durchgehende Streifen beachten. Die erste Notiz festhalten, bevor die Messung sichtbar wird.
2. Nach `visual_review focus` die Datei `point-matrix.json` neben `diagnostics.json` öffnen. Das Programm prüft jede auswertbare Blickrichtung. Ein helles Maximum muss alle acht direkten Nachbarn und den Mittelwert im Quadrat mit 29 Pixeln Seitenlänge übertreffen. Nur Mittelpunkte mit vollständigem Umfeld von 39 × 39 Pixeln zählen. Eine Lücke sperrt die Prüfung.
3. Das Programm sucht im 3 × 3-Mittel neun exakte Maxima im Quadrat sowie gerade Viererreihen. Es testet waagerechte und senkrechte Schritte von 5, 6 oder 7 Pixeln und Diagonalen mit Komponenten von 4 oder 5 Pixeln. `counts` enthält die Zahl exakter Viererreihen je Richtung und Filter. `squares` listet vollständige Quadrate. Bei `anchors` steht `near` für die Zahl wiedergefundener Maxima innerhalb eines Pixels pro Achse. `sides` zählt Treffer auf den zwei parallelen Nachbarlinien je Seite. Bei Schritt (dx, dy) werden zuerst (dy, −dx) und dann (−dy, dx) für jeweils einen und zwei Schritte geprüft. Eine nicht vollständig prüfbare Seite enthält `null`.
4. Auffällige Stellen ohne Markierung öffnen, die beiden Achsen über den Ausschnitt hinaus verfolgen und Kontrollbilder an der festen Position prüfen. Zusatzmessung mit lokalem FMAP-Cache sichern und wiederholen. Dafür hier die Paketkennung ersetzen. Bei vorhandenem Beleg nur die zweite Zeile ausführen.

```bash
python -m tools.point_matrix --id B195-104
python -m tools.point_matrix --id B195-104 --check
```

[USGS · Magellan FMAP](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) · [Auflösung der Radarmessung](https://www.usgs.gov/publications/magellan-radar-performance-and-data-products) · [Farben](colours.md)
