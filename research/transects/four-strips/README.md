# N20-03 · Was ändert ein Pixel?

[Historische Messreihe aus PR #22](../) · Die Flächenangaben gelten nur für diesen Versuch. Die aktuelle Flächenbilanz bleibt unverändert.

**Ein einzelner Treffer in 64 neuen Radarfenstern.** Die quadratische Prüfschablone erreicht im Linksblick 0,68966. Schon eine Verschiebung um eine Rasterzelle in eine der acht Nachbarrichtungen senkt den Wert unter 0,65. Im Rechtsblick fehlt an diesem Ort die Aufnahme. Der Treffer bleibt offen. Der Formwert ist weder eine Wahrscheinlichkeit noch ein Beleg für ein Bauwerk.

![Oben derselbe Linksblick ohne und mit Prüfecken, darunter die zwei Blickrichtungen für S45-09.](N20-03-S45-09.png)

Alle Ausschnitte sind 6 × 6 km groß. Jede Rasterzelle entspricht näherungsweise 75 m. Graustufen von 0 bis 255 werden einheitlich dargestellt, fehlende Zellen blau. Orange markiert die Ecken der Prüfschablone. Die Messung erfolgt auf dem breitenkorrigierten Raster vor der Darstellung. [Quellen](../../../atlas/sources.json) · [Prüfplan](plan.md) · [Code](../../../tools/pyramid_transects.py)

## N20-03 im Detail

**19,933900° N · 151,070023° O**. Im korrigierten Fenster liegt der Mittelpunkt bei (48,5 / 476,5), die Schablone ist 20 Zellen bzw. 1,50 km breit und um 53,903° gedreht. Damit liegt ihre Größe an der Untergrenze der Suche. Die Koordinaten dienen dem Wiederfinden. Der Unterschied zwischen einer echten Geländekante und einem Helligkeitswechsel im Radar lässt sich aus dieser Schablone allein nicht klären.

| Versatz nach unten und rechts in Zellen | −2 | −1 | 0 | +1 | +2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| −2 | 0,10000 | 0,58971 | 0,27586 | 0,40000 | 0,20000 |
| −1 | 0,10000 | 0,62069 | 0,58621 | 0,27586 | 0,20000 |
| 0 | 0,40000 | 0,62069 | **0,68966** | 0,44828 | 0,24138 |
| +1 | 0,34483 | 0,44828 | 0,48276 | 0,37425 | 0,13433 |
| +2 | 0,00000 | 0,00000 | 0,10000 | 0,21179 | 0,03188 |

Zeilen verschieben nach unten, Spalten nach rechts. Größe und Winkel bleiben gleich. Von 16 weiteren Kontrollstellen mit 80 oder 160 Zellen Achsenversatz liegen zehn vollständig im Fenster. Das Maximum im Linksblick ist dort 0,10000. Der nahe westliche Fensterrand schließt sechs Stellen aus. Für keine der 41 Stellen lässt sich ein Paarwert berechnen. [Alle Kontrollwerte](north20-offsets.json)

**Nachträgliche Prüfung im Stereomosaik.** Für denselben Ort haben wir zusätzlich das [USGS-Stereoraster](../../../tools/pyramid_n20.py) mit identischer Projektion und angepasstem Zeilenursprung abgefragt. Im Streifen sind 228.846 von 245.760 Zellen gültig. An allen 25 Positionen fehlt jedoch mindestens ein Teil der benötigten Prüfumgebung. Damit bleibt der [Stereowert](N20-03-stereo.json) offen. Der Abruf ist eine zusätzliche Diagnose außerhalb der vorab festgelegten Zählung.

Im Linksblick verlaufen helle Bänder über die Ecken der Schablone hinaus. Eine Überlagerung von Geländestrukturen oder richtungsabhängige Radarkontraste kommen als Erklärung infrage. Ein geschlossener Umriss und vier geneigte Flächen lassen sich aus dem Bild nicht verlässlich ableiten. Es gibt keine Höhenbestätigung.

## Gegenprobe S45-09

Das stärkste gemeinsame Ergebnis der zusätzlichen Streifen liegt bei **45,064285° S · 55,436889° O**. Die Prüfschablone ist ebenfalls 1,50 km breit. Links und rechts beträgt der Wert jeweils 0,40000. Bei den 25 kleinen Verschiebungen bleibt 0,40000 das Maximum. An den 16 weiteren Kontrollstellen kommt der gemeinsame Wert höchstens auf 0,10000. In beiden Richtungen geprüft wird immer dieselbe Schablone. Die Kontrollstellen dienen der Einordnung und sind keine unabhängigen Versuche. [Messwerte](south45-offsets.json)

## Was wurde durchsucht?

[64 disjunkte Fenster](plan.md) umfassen 69.258.076 gültige Rasterzellen, also rund 389.577 km² Eingangsfläche. Die Summen werden erst am Ende gerundet. Davon sind nur 11.071.308 Zellen bzw. rund 62.276 km² in beiden Blickrichtungen gültig. Für 54 der neuen Fenster fehlt der Rechtsblick vollständig. Im Südband bei 45° sind erst S45-07 bis S45-16 für einen direkten Vergleich nutzbar. Es wurden keine Felder ersetzt.

| Streifen | Fenster | Vorschläge v1 | Davon beidseitig messbar | Höchster Einzelwert | Höchster Paarwert |
| --- | ---: | ---: | ---: | ---: | ---: |
| [20° N](../north20-run.json) | 16 | 20.775 | 0 | 0,68966 | offen |
| [25° S](../south25-run.json) | 16 | 17.750 | 0 | 0,55172 | offen |
| [50° N](../north50-run.json) | 16 | 18.540 | 0 | 0,53997 | offen |
| [45° S](../south45-run.json) | 16 | 37.794 | 30.593 | 0,59867 | 0,40000 |
| Gesamt | 64 | 94.859 | 30.593 | 0,68966 | 0,40000 |

64.266 Pyramidenvorschläge blieben ohne vollständigen Gegenblick. Keine der 40 Gitterprüfungen lieferte einen Treffer. An 60 inneren Fenstergrenzen kamen 1.531 beidseitige Vergleiche hinzu. Weitere 1.944 blieben ohne vollständige Gegenansicht. Der höchste Paarwert am Rand betrug 0,30000. Die Randprüfungen erhöhen die Fläche um 0 km².

## Kontrollmuster

Der [experimentelle Seitenlichtfilter](../../sidelook/) lieferte in den unveränderten Bildern keine zusätzlichen Treffer. Von 10.960 Vorschlägen ließen sich 3.975 nach Rand- und Maskenprüfung messen. Die folgenden Zahlen betreffen ausschließlich Kopien mit künstlichen Mustern auf den vorab bestimmten Linksblick-Hintergründen.

Von 192 vorgesehenen Plätzen waren 165 gültig. Die übrigen 27 wurden wegen Datenlücken ausgelassen. Alle Zeilen verwenden dieselben Plätze und 40 DN Amplitude. Bei A liegen die hellen Flächen gegenüber, bei B nebeneinander. Die zweifarbigen Quadrate sind Negativkontrollen. Die Zuordnung prüft die Geometrie modulo 90°. Die kleinen Größen werden gemeinsam ausgewertet, weil ihre Verteilung von der Platzfolge abhängt.

| Seitenlänge | Form | v1 | Mit Zusatzfilter | Mit strenger Zusatzprüfung |
| --- | --- | ---: | ---: | ---: |
| 32–104 px | A | 165 | 165 | 165 |
| 32–104 px | B | 2 | 161 | 128 |
| 32–104 px | Zweifarbig, Fehlalarme | 0 | 164 | 4 |
| 20–23 px | A | 162 | 162 | 162 |
| 20–23 px | B | 1 | 163 | 88 |
| 20–23 px | Zweifarbig, Fehlalarme | 0 | 164 | 5 |

Bei kleinen A-Mustern gab es in allen drei Varianten eine zusätzliche Meldung außerhalb der Zuordnungstoleranz. Der strenge Zusatzfilter erkennt 88 von 165 kleinen B-Mustern und akzeptiert fünf Negativkontrollen. Er bleibt ein eigener Versuch. Keine Testform erhöht die Zahl der Atlasbefunde.

| Reihe | Rohfenster und Prüfsummen | Fenstergrenzen | Zusatzversuch |
| --- | --- | --- | --- |
| N20 | [Fenster](../north20.json) | [Ränder](north20-seams.json) | [Kontrollen](north20-extra.json) |
| S25 | [Fenster](../south25.json) | [Ränder](south25-seams.json) | [Kontrollen](south25-extra.json) |
| N50 | [Fenster](../north50.json) | [Ränder](north50-seams.json) | [Kontrollen](north50-extra.json) |
| S45 | [Fenster](../south45.json) | [Ränder](south45-seams.json) | [Kontrollen](south45-extra.json) |

## Wiederholen

Im Projektstamm mit Python 3.11 und DejaVu Sans für die Grafik. Der erste Abruf prüft die Rohwerte gegen die gespeicherten Prüfsummen. Bei vorhandenem Cache entfällt `--download`.

```bash
python -m pip install -r requirements-scan.txt
python -m tools.pyramid_transects north20 --download --jobs 3
python -m tools.pyramid_transects south25 --download --jobs 3
python -m tools.pyramid_transects north50 --download --jobs 3
python -m tools.pyramid_transects south45 --download --jobs 3
python -m tools.pyramid_n20 --download
python -m tools.pyramid_comparison --pair followup --out N20-03-S45-09.png
python -m unittest discover -s tests -p 'test_pyramids*.py' -v
```

Bei der [Erstmessung](https://github.com/AlexanderR1991/VENUS/actions/runs/52518224827) waren alle 20 Protokolle geschrieben, bevor die Grafik an leeren Paarlisten scheiterte. Die angepasste Darstellung trennt die einzige Einzelmeldung vom besten Paar. Die [erneute Messung](https://github.com/AlexanderR1991/VENUS/actions/runs/52519202936) bestätigte für N20-03 und S45-09 die vollständigen v1-Fensterprotokolle und alle Versatzwerte nach erneutem Abruf der vier Rohfenster. Sie umfasst zusätzlich die Stereoprüfung. Für die übrigen 62 Fenster liegt je ein Messlauf vor.

Daten und Bildnachweis · NASA/JPL, Magellan Team, USGS Astrogeology Science Center.
