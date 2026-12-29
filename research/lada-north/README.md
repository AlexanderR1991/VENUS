# Lada Nord · Drei Formen in einem Kontrollfenster

**Keine der 120.213 beidseitig prüfbaren Pyramidenlagen besteht in beiden Blickrichtungen.** Das Auffällige liegt im Kontrollfenster LN04. Hier überschreiten drei verschiedene Stellen die Schwelle von 0,65 in jeweils einer Ansicht. Der Gegenblick bleibt selbst bei kleinen Ortsverschiebungen weit darunter. Kein regelmäßiges Gitter erfüllt alle Anforderungen.

> Diese historische Messreihe aus [Beitrag 18](https://github.com/AlexanderR1991/VENUS/pull/18) bleibt getrennt vom [aktuellen Suchregister](../survey/status.json). Für eine Aufnahme ins Register fehlen die vollständige Sichtprüfung aller auswertbaren Ansichten nach dem heutigen [Protokoll](../review/visual.md) und die dazugehörigen Belege. Die Integration dieses Berichts erhöht die Atlasfläche um **0 km²**.

![LN04. Jede Zeile zeigt von links nach rechts den Linksblick, die Schablone auf dem auslösenden Bild und den Rechtsblick.](LN04.png)

**Spalten** · Links ist der Linksblick zu sehen, in der Mitte das Bild mit der Prüfschablone, rechts der Rechtsblick. Die mittlere Spalte wiederholt in Zeile 1 das linke und in den Zeilen 2 und 3 das rechte Bild. Die mintfarbenen Linien zeigen die getestete Geometrie.

**Zeilen** · Von oben nach unten L, R1 und R2. Jedes Feld zeigt 80 × 80 Zellen des lokal breitenkorrigierten Rasters, etwa 6 × 6 km. Norden ist oben. Für die Abbildung sind die Grauwerte 60 bis 210 einheitlich auf Schwarz bis Weiß verteilt. Die Messung arbeitet mit den ursprünglichen Helligkeiten. Quelle sind die beiden USGS-Mosaike der Mission Magellan, NASA/JPL.

| Stelle und Rohwerte | Breite | Länge Ost | Seite | Winkel | Linksblick | Rechtsblick |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [L](ln04-L-dn.json) | 50,403984° S | 12,533587° | 1,725 km | 47,947° | **0,65517** | 0,00000 |
| [R1](ln04-R1-dn.json) | 50,046063° S | 12,862447° | 1,500 km | 50,580° | 0,00000 | **0,66429** |
| [R2](ln04-R2-dn.json) | 50,237807° S | 13,011322° | 1,500 km | 7,369° | 0,18771 | **0,65517** |

Koordinaten dienen dem Wiederfinden der Schablone im Raster. Seitenlängen sind nominal, Winkel im Uhrzeigersinn gegen die Bildwaagerechte. R1 und R2 liegen an der kleinsten getesteten Seitenlänge. Alle drei Vorschläge stammen aus der Innenflächensuche. Der Konturfilter fand in LN04 in keiner Ansicht einen geschlossenen quadratischen Umriss.

## Warum der erste Vorschlag scheitert

Bei L erreicht die schwächste Kante im Linksblick gerade die Mindestzahl von 19 Stützpunkten. Im Rechtsblick weist die schwächste Diagonale keinen einzigen Stützpunkt auf. An allen drei Stellen sind beide archivierten Ausschnitte vollständig und ohne Sättigung bei 255. Der Wert null ist hier ein Messergebnis.

| Kriterium bei L | Erforderlich | Linksblick | Rechtsblick |
| --- | ---: | ---: | ---: |
| Durch die Flächenmittel erklärte Varianz | ≥ 0,65 | 0,66973 | 0,03224 |
| Schwächste Außenkante | ≥ 19 / 29 | 19 / 29 | 10 / 29 |
| Schwächste Diagonale | ≥ 7 / 10 | 9 / 10 | 0 / 10 |
| Kleinster Kontrast benachbarter Dreiecke | ≥ 13 Graustufen | 16,36527 | 0,08041 |

**Nachprüfung an 25 Positionen je Blick.** Bei gleicher Größe und Drehung verschoben wir die Schablone auf beiden Achsen von −2 bis +2 Pixeln. Bei L erreichen im auslösenden Bild 2 von 25 Positionen die Schwelle, bei R1 und R2 jeweils nur eine. Im jeweiligen Gegenblick besteht keine der 75 Positionen. Die besten Werte betragen 0,19551, 0,06541 und 0,20779. Diese Diagnose ändert die Auswahl nicht. Die [Einzelwerte](ln04.json) enthalten zusätzlich Varianten mit ±1° Drehung und ±1 Pixel Seitenlänge. Der Nachtest verwendet den gespeicherten Winkel auf drei Nachkommastellen, wodurch einzelne Teilwerte leicht abweichen können.

In den unmarkierten Ausschnitten laufen helle und dunkle Bänder über die Schablonen hinaus. Ausschnitte längerer Geländestrukturen und wechselnde Rückstreuung an Hängen sind plausible Erklärungen. Wie viel davon die Blickrichtung verursacht, bleibt offen. Das [Stereomosaik](../../tools/pyramid_t13.py) endet nach 173.307 Zeilen. Selbst die nördlichste der drei Proben beginnt nach Abzug des Versatzes von 9.764 Zeilen erst bei Zeile 178.934. Eine dritte Ansicht fehlt. Aussagen über Baukörper, Höhe, Alter oder Herkunft lassen sich nicht ableiten.

## Was vollständig untersucht wurde

Der [vorab festgelegte Streifen](plan.md) liegt nördlich der ersten [Lada-Serie](../layers/), ungefähr zwischen 50,00° und 50,55° S und 7,24° bis 34,54° O. Die 16 damaligen Rechtecke überschneiden sich nicht mit den 28 registrierten FMAP-Fenstern aus dem ersten kombinierten Lauf. Andere Bildprodukte können dasselbe Gelände enthalten. Ungerade Fenster sind Suchflächen, gerade Fenster die jeweils östlich benachbarten Kontrollen.

| Gruppe | Auswertbare Pyramidenlagen | Davon mit Gegenblick | Nur im Einzelbild bestanden | In beiden bestanden |
| --- | ---: | ---: | ---: | ---: |
| 8 Suchflächen | 70.023 | 56.869 | 0 | 0 |
| 8 Kontrollflächen | 79.045 | 63.344 | 3 | 0 |
| **Gesamt** | **149.068** | **120.213** | **3** | **0** |

- Im [ersten Lauf](run.json) kamen die Vorschläge aus dem Linksblick. In der [Erweiterung nach #16](lada-north-run.json) wurde jede prüfbare Lage vor der Aussortierung im anderen Bild nachgemessen und auch das rechte Bild vollständig durchsucht. Die 96.463 linken Lagen zählen einmal, dazu kommen 52.605 rechte. Eine Lage umfasst Position, Größe und Winkel. Mehrere Lagen können denselben Ort betreffen. Die Stichproben sind räumlich abhängig.
- Der gemeinsame Wert ist der kleinere der beiden Einzelwerte. Der höchste gemeinsame Wert beträgt **0,44828** in LN03 bei 50,084412° S und 11,440350° O. Er bleibt deutlich unter 0,65. Aus 240 Gittervorschlägen blieben nach 108 Ausschlüssen 132 prüfbare Vorschläge, keiner bestand.
- Die 16 Linksbilder und 13 zumindest teilweise erfassten Rechtsbilder liefern Messwerte. In LN14 bis LN16 fehlen alle Rechtsdaten. Insgesamt sind 28.855 Lagen im jeweiligen Gegenbild nicht prüfbar. Sie gehen nicht als gescheiterte Bestätigungen ein. Weitere 32.259 Vorschläge waren schon im Ausgangsbild durch Rand oder Maske gesperrt. In LN12 sperrte die zusätzliche Nahtprüfung links 13.056 und rechts 21.504 Zellen. Kurze und schräge Nähte können dieser Regel entgehen.
- In den getrennten Vollsuchen auf den bekannten Rechtsbildern von Adivar und Maat Mons bestand keine der 3.366 Pyramidenlagen und kein Gitter. Diese Daten gehen nicht in die Tabelle ein.

**Fläche innerhalb dieser Messreihe.** Beide Blickrichtungen zusammen ergeben 18.874.008 verschiedene gültige Rasterzellen vor dem größenabhängigen Randabzug, nominell rund 106.166 km². Gezählt sind 18.861.312 links und 13.905.448 rechts abzüglich 13.892.752 gemeinsamer Zellen. In LN12 kommen durch den Rechtsblick 12.696 Zellen hinzu. Die beiden bekannten Vergleichsbilder erhöhen diese Fläche nicht. [Fenster und Prüfsummen](lada-north.json) und [beide Blickrichtungen](lada-north-run.json) verwenden das Format der Tellus- und Artemis-Suche.

**Künstliche Kontrollen.** Bei 20 Graustufen wurden 131 von 192 eingesetzten Formen wiedergefunden, bei 40 Graustufen 185 von 192. In beiden Durchläufen verblieb in LN04 je eine nicht zugeordnete Meldung. Das unveränderte Bild enthält dort bereits ein Muster. Die künstlichen Seiten waren 32 bis 112 Pixel lang. Die Quote beschreibt daher weder die Empfindlichkeit für die drei kleineren Formen noch die Wahrscheinlichkeit eines echten Objekts.

## Reproduktion

Die [Quellen](../../atlas/sources.json), Prüfsummen pro Quellfenster und [Nachmessungen der sechs Ausschnitte](ln04.json) ermöglichen getrennte Prüfungen. Die ersten beiden Prüfungen nach der Installation laufen offline auf den sechs Ausschnitten und dem Projektbestand. Die Tests vergleichen zusätzlich die gespeicherten Werte und prüfen, dass diese Serie keinen Eingang in den Flächenzähler findet. Der vollständige Lauf liest je Blick einen TIFF-Kopf und 768 Zeilenabschnitte. Ohne `--download` genügen die lokal zwischengespeicherten Streifen.

```sh
python -m pip install -r requirements-scan.txt
python -m unittest discover -s tests -p 'test_pyramids_north*.py' -v
python -m tools.pyramid_north_detail
python -m tools.pyramid_north --download --check
python -m tools.pyramid_north_pairs
```

[Erster Lauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52486452111) · [Wiederholung](https://github.com/AlexanderR1991/VENUS/actions/runs/52486910173) · [Beide Richtungen](https://github.com/AlexanderR1991/VENUS/actions/runs/52487426941) · [Drei Nachprüfungen](https://github.com/AlexanderR1991/VENUS/actions/runs/52487805312)

Die KI-gestützte Auswertung folgt dem [Kandidatenprotokoll](../../docs/pruefung.md). Der nächste sinnvolle Kontrollversuch ist eine Empfindlichkeitsmessung mit Seiten zwischen 20 und 23 Pixeln auf bislang ungenutzten Hintergründen.
