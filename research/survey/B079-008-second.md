# B079-008 · Ein Pixel Unterschied, dieselbe Beobachtung

**Beim kleinen Oval in V079-010 entscheidet die Größe der Schablone.** Zwei getrennte Sichtungen legen die Prüfmitte 75 m auseinander. Beide zählen mit den ursprünglichen Radien null von zwölf hellen Abschnitten. Erst die nachträglich halbierte Schablone erfasst an beiden Mitten alle zwölf. Beide Sichtungen verwenden dasselbe Magellan-Bild. Die Herkunft der Form bleibt offen.

[Atlasansicht nach Freigabe](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2ba380e8&view=1&layers=visual&centre=40.651778,-165.242193#radar) · [Hauptbericht](B079-008.md) · [Plan vor der zweiten Messung](B079-008-second-plan.md) · [Zweite Bildlesung](B079-008-second.json) · [Prüfmitten](B079-008-arcs.json) · [Messwerte](B079-008-scale.json)

[![Kleines helles Oval mit dunklem Kern und feiner Querlinie, 6,075 km Bildbreite](../../site/media/radar/B079-008-ring-2ba380e8.svg)](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2ba380e8&view=1&layers=visual&centre=40.651778,-165.242193#radar)

Im Atlas schaltet **Bild** die Einteilung aus. Wähle **0°**, dann **Zusatzprobe · 3,5–6 px**. Vergleiche **Atlas** mit **Zweite Sichtung**, anschließend **15°** und **Median**. Nur die Schablone wechselt ihre Position. Ein Pixel entspricht im korrigierten Raster 75 m.

## Wie stark ändert der Maßstab das Ergebnis?

Die unmarkierten Erstnotizen setzen die Sichtmarken bei (410, 367) und (408, 367). Für die Sektoren wurden vor dem jeweiligen Kontrasttest die Mitten A (409, 366) und B (408, 366) gewählt. Die Zählung beginnt bei null. Wir haben die unveränderte [Ausgangsregel](B079-000-arcs.json) an allen sechs bisher dokumentierten Mitten exakt wiederholt. Hinzu kommen vier Mitten der zweiten Sichtung. Nach dem ursprünglichen Test wurden an allen zehn Stellen die Radien halbiert und verdoppelt.

| Kern bis · Rand · Außenband in Pixeln | A · Mittelwert und Median | B · Mittelwert und Median | Beste Kontrollen A¹ | Beste Kontrollen B¹ |
| --- | ---: | ---: | ---: | ---: |
| 4 · 7–12 · 15–21 | 0/12 | 0/12 | 6 · 6 | 6 · 5 |
| 2 · 3,5–6 · 7,5–10,5 | **12/12** | **12/12** | 6 · 6 | 8 · 9 |
| 8 · 14–24 · 30–42 | 0/12 | 0/12 | 6 · 6 | 5 · 6 |

¹ Jeweils Mittelwert und Median. Die acht Kontrollmitten liegen pro veränderter Achse 48 Pixel entfernt. Für jede zählt die schwächere der beiden Einteilungen. An A und B stimmen die Werte bei 0° und 15° in allen drei Größen überein. Das helle Band der kleinen Schablone liegt 262,5–450 m von der Prüfmitte entfernt. Das ist der gewählte Messbereich, keine Durchmesserbestimmung.

Die beiden älteren Beispiele [Oval und Kerbe](B079-000.md) bestehen bei den ursprünglichen Radien auch mit Median. Bei halben und doppelten Radien scheitern beide. Alle sechs offenen Vergleichsstellen scheitern bei allen drei Größen, mit beiden Statistiken.

**Welche Lücken übersieht die Regel?** In einem [synthetischen Test](../../tests/test_pyramids_scale_008.py) liegen im Randband ausschließlich helle Pixel. Kern und Umgebung bleiben dunkel. Entfernen wir einen Winkelbereich von 60°, besteht der verbleibende Bogen die Regel bei normalem und halbem Radius weiterhin. Ein Halbkreis scheitert. Ein durchgehender Wall lässt sich aus einem positiven Sektortest allein nicht ableiten. Vor einer Änderung der Standardsuche müssen weitere Lücken, Rauschen und versetzte Mitten geprüft werden. Danach gehören beide Größen in eine vorab festgelegte Probe an neuen Orten. [Lektion 044](../review/lessons/044-scale-010.json)

## Haben beide Sichtungen dieselbe Stelle markiert?

Die [eingetragene Lesung](../review/runs/visual/B079-008-eb38a0bf35b6cd13.json) und die [zweite Lesung](B079-008-second.json) markieren je fünf der acht Bilder. Vier Fenster sind gemeinsam. In zwei davon liegen die gewählten Bildstellen weit auseinander. Die Links in der letzten Spalte zeigen die jeweilige zweite Markierung im 22,5 km breiten linken Teilbild. Das schwarze rechte Feld kennzeichnet fehlende Daten.

| Fenster | Atlasmarke (x, y) | Zweite Marke (x, y) | Abstand im Raster | Detail der zweiten Lesung |
| --- | --- | --- | ---: | --- |
| V079-008 | 1078, 334 | 348, 612 | 58,59 km | [Fast gerade helle Linie](../../site/media/radar/B079-008-second-0a2c0881.svg) |
| V079-009 | 1374, 337 | 571, 219 | 60,87 km | [Gabel mit querender Spur](../../site/media/radar/B079-008-second-c19f2eff.svg) |
| V079-010 | 410, 367 | 408, 367 | 0,15 km | [Helles Oval mit dunklem Kern](../../site/media/radar/B079-008-second-2ba380e8.svg) |
| V079-011 | — | 516, 594 | — | [Offene Spitze am Rücken](../../site/media/radar/B079-008-second-a191abac.svg) |
| V079-013 | 872, 78 | 878, 80 | 0,47 km | [Großer doppelter Saum bei Unitkak](../../site/media/radar/B079-008-second-9d1230cb.svg) |
| V079-014 | 904, 286 | — | — | [Offene Biegung der Atlaslesung](../../site/media/radar/visual/a8064675-eb38a0bf35b6cd13.svg) |

In V079-012 und V079-015 löst keine der beiden Bildlesungen einen Alarm aus. Die [numerische Auswertung](../review/runs/B079-008-3361b4008074b2fa.json) erfasst in V079-015 trotzdem zwei Richtungsfragen. Die beiden Lesungen bleiben getrennt. Bestehende Prüfprioritäten gelten nur für die eingetragene Stelle. Die Galerie zählt jedes Bild einmal.

![Helle Spitze mit versetzt endenden Rücken in V079-011](../../site/media/radar/B079-008-second-a191abac.svg)

In V079-011 fällt der Zählwert an der offenen Spitze bei 0° von sieben auf drei, wenn wir den Mittelwert durch den Median ersetzen. Bei 15° fällt er von sechs auf fünf. Helle Einzelstellen tragen offenbar zum Kontrast bei. Eine gestufte Hangkante ist plausibel. Im nächsten Blick wäre zu prüfen, ob sich die dünnen Fortsetzungen verfolgen lassen und nur die beleuchtete Seite wechselt.

## Die Winkel wiederholen sich. Was geschieht mit den Abständen?

Die [Vorhersage aus dem vorigen Streifen](../review/lessons/039-transfer-007.json) scheitert. In 64 vollständigen Feldern besteht keines der zwei vorgegebenen Paare und keine Variante mit getauschtem ersten Abstand. V079-005 A2 erreicht nur in V079-013 B1 zwei von neun gemeinsamen Ausschnitten und verfehlt dort beide Ganzfeldfilter. Mit dem Tausch bleiben null. V079-007 A1 und seine Tauschprobe bleiben überall bei null. Die [Vergleichsvorlagen](B079-008-controls.json) Maxwell A3 und Artemis A27-B3 erreichen höchstens 3/9 und 1/9.

Die freie Suche findet vier Paare mit 9/9 und beiden Filtern. Bei Drehung des zweiten Winkels um ±3° hält keines beide Änderungen aus. In V079-008 B2 bleiben bei +3° alle neun erhalten, aber ein Ganzfeldfilter scheitert. [Alle vier lokalen Fragen und 64 feste Vergleiche](B079-008-transfer.json)

![Links V079-007 A1, rechts V079-015 A3. Kein zusammenhängender Bildstreifen.](../../site/media/radar/B079-008-angles.svg)

Beide Bilder sind je 28,8 km breit. Erst nach der freien Suche fiel auf, dass beide Orte die Winkel 75° und 39° teilen. Wir haben die Abstände deshalb an genau diesen Orten gekreuzt.

| 75° in km | 39° in km | Links V079-007 A1 | Rechts V079-015 A3 |
| ---: | ---: | ---: | ---: |
| 5,625 | 4,050 | **9/9** | 0/9 |
| 5,550 | 4,050 | 8/9 | 0/9 |
| 5,625 | 5,775 | 0/9 | 9/9 |
| 5,550 | 5,775 | 0/9 | **9/9** |

Ein Schritt von 75 m im ersten Abstand kostet höchstens einen Ausschnitt. Der Wechsel des zweiten Abstands um 1,725 km lässt die Übereinstimmung an beiden Orten verschwinden. Die Schrittweiten sind unterschiedlich. Daraus folgt keine allgemeine Rangfolge der Winkel. Die neun Ausschnitte überlappen. [Kreuzvergleich](B079-008-scale.json) · [Lektion 045](../review/lessons/045-distance-015.json)

## Wiederholen

Die Grundmessung, der Nachtest und die acht Prüfsummen der Linksbilder sind in beiden Läufen identisch. Rechtsblick und Stereo fehlen weiterhin. Die zweite Sichtung und alle Zusatzproben tragen **0 km²** zur Suchfläche bei. Die Suchschwellen bleiben unverändert.

Nach der [Standardfolge und der Kontrolle der beiden Streifen](B079-008.md) mit den zwischengespeicherten Rohdaten im Projektstamm ausführen.

```bash
PYTHONPATH=. python research/survey/B079-008-scale.py
python -m unittest discover -s tests -p 'test_pyramids_scale_008.py'
python -m tools.survey check
```

Der [Prüflauf](B079-008-scale.py) wiederholt die Bilddiagnostik aller acht Ansichten und prüft die fünf zweiten Detailbilder. Er vergleicht alle ursprünglichen Sektoren und Kontrollen mit [den festen Ausgangswerten](B079-008-rims.json). Die zusätzlichen Größen und die vier gekreuzten Abstandspaare sind als explorativ gekennzeichnet.
