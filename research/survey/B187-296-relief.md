# B187-296 · Drei Lesungen und 4.595 Meter Höhendifferenz

[Höhenprofil öffnen](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV187-296&view=1&layers=pyramid&pegel=310&centre=-18.26,160.93#radar) · [16 Radaransichten](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B187-296) · [Erster Bericht](B187-296.md) · [Zweiter Prüfplan](B187-296-relief-plan.md) · [Zweite Auswahl](B187-296-relief-selection.json)

Die Suchläufe in [#61](https://github.com/AlexanderR1991/VENUS/pull/61) und dieser Ergänzung begannen getrennt auf demselben Stand `be3d7d0`. Beide folgten dem ersten weltweiten Vorschlag. Das Grundregister und die Nachprüfung sind bytegleich. Die erste Übernahme bestimmt alle sieben Kartenmarken. Die Zusatzlesungen zählen **0 km²**. Dieser Bericht beschreibt die insgesamt einmal gezählte Fläche.

Am 30. Dezember 2026 kam der siebte von 48 Suchsektoren hinzu. Der Weltmodus wählte ein stark gegliedertes Gebiet zwischen 159,91° und 169,09° Ost bei rund 18,26° Süd aus. Es liegt auf dem [USGS-Kartenblatt Diana Chasma V–37](https://pubs.usgs.gov/imap/i2752/). Die Karte beschreibt unter anderem Gräben und Bruchzonen. Die Zuordnung zu einem einzelnen Bruch lässt sich daraus für die folgenden Bildpunkte allein nicht ableiten.

**53.084 km² neue gültige Eingangsfläche**, davon 52.100 km² in beiden Blickrichtungen. Insgesamt 1.471.732 km², rund 0,31986 % der Venus. Gerundet wird nach dem Addieren. 17 von 8.713 Rasterpaketen sind bearbeitet. Die 92 historischen Fenster werden getrennt geführt.

## Ein Längengrad, drei Höhen

Wähle im [Profil](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV187-296&view=1&layers=pyramid&pegel=310&centre=-18.26,160.93#radar) **Größter Höhenunterschied**. Bei 160,927734° Ost sinken die Höhen von Norden nach Süden von 3.489 über 126 auf −1.106 m. Zwischen den äußeren Zellmitten liegen 37,13 km. Das ist der größte Unterschied der 52 verglichenen Spalten. Die Linien verbinden Messpunkte. Wie steil eine einzelne Kante dazwischen ist, bleibt offen.

| Globale Wasserschicht im Modell | 100 m | 300 m | 310 m | 320 m | 500 m | 700 m |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unter dem Pegel | 31 | 44 | 45 | 46 | 52 | 60 |
| Trocken | 125 | 112 | 111 | 110 | 104 | 96 |

Von 300 auf 310 m wechselt eine Zelle, im [vorigen Südprofil](B233-136.md) waren es 39 von 207. Der Sprung von 0 auf 10 m erfasst hier elf Zellen. Bei null ist Wasser abgeschaltet. Alle 156 Höhen sind vorhanden. Diese Stichprobe zählt Zellmitten ohne Flächengewichtung. Die hypothetische Schicht von 310 m entspricht einem gemeinsamen Pegel von 832,34 m über der Referenzhöhe. Die Rechnung füllt auch voneinander getrennte Senken und belegt keine frühere Küste.

* **V187-302 bei 310 m.** Die 822 m hohe Zelle hat einen nassen Nachbarn auf 648 m südlich der Profilgrenze.
* **V187-301 bei 320 m.** Die neu nasse Zelle auf 842 m ist von acht trockenen Nachbarn auf 906 bis 1.756 m umgeben. Sie ist die einzige isolierte Zelle der drei mittleren Modellstufen.
* Sieben gültige Hinweise aus dem ersten Lauf verteilen sich auf sechs Höhenzellen. Nur die Marke in V187-297 rechts fällt bei 310 m unter den Pegel. Eine GTDR-Zelle ist viel größer als ein Radarpunkt.

[Höhenbild bei 310 m](../../site/media/radar/B187-296-water.svg) · [Fünf Profile und acht Nachbarn](B187-296-water.json) · [Alle 52 Spalten](B187-296-profile.json)

## Welche Form hält dem Blickwechsel stand?

Der [Suchlauf](runs/B187-296-8ebeed49bc341d49.json) und die [Nachprüfung](../review/runs/B187-296-3361b4008074b2fa.json) umfassen acht Fenster mit je zwei Ansichten. Vollständig sind alle acht Ansichten von rechts und fünf der acht Ansichten von links. Links fehlen in V187-296, 297 und 303 jeweils 2, 32.185 und 142.811 von 1.179.648 metrischen Rasterwerten. Die Fläche zählt jeden gültigen Ort einmal. 75.211 Standardschablonen, 63.423 lokale Varianten und 2.848.681 Prüfungen auf Viererreihen liefern keine bestätigte Pyramidenform, kein bestätigtes Gitter und keine bestätigte Reihe.

In [V187-302](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV187-302&view=1&layers=pyramid&pegel=310&centre=-18.279573,166.996521#radar) zeigen die hellen Rippen mehrere Ecken. Das beste Quadrat ist 3 km breit. Die [81 Varianten](B187-296-refine.json) an seinem Ausgangspunkt bleiben unter 0,65. Die stärkste erreicht rechts 0,62808 und links bei gleicher Lage, Größe und Drehung 0,01243. Die Linien setzen sich über die Ecken hinaus fort. Gebogene Bruchzüge sind eine plausible Erklärung.

Nur in [V187-297 rechts](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV187-297&view=1&layers=pyramid&pegel=310&centre=-18.217008,161.544121#radar) liegt das lokale Maximum innerhalb eines Kilometers um beide Zusatzmarken. Der erste Leser wählte eine andere Stelle, 22,18 km vom Maximum entfernt. Die Abstände sind 884 und 826 m. Der Wert fällt im Gegenblick von 0,58621 auf null. Die [Abstände](B187-296-readings.json) enthalten alle 16 Ansichten. Die Abstände zwischen den Lesungen sind reine Koordinatenvergleiche. Für ein ungültiges Zentrum entfällt der Vergleich mit einer Schablone.

## Wo das Auge zweimal hängen bleibt

[Erste Lesung](../review/runs/visual/B187-296-eb38a0bf35b6cd13.json), [zweite Lesung](B187-296-second.json) und [dritte Lesung](B187-296-third.json) stammen aus denselben Aufnahmen. Die Nummern geben die Reihenfolge im Archiv an. Die zweite Lesung war die vor dem Gegenblick fixierte Hauptsichtung des parallelen Laufs. Sie erscheint in der Bildliste als zweite Notiz. Die dritte enthält einen weiteren Satz separat fixierter Beobachtungen. Die Farbwertung der ersten Lesung bleibt unverändert. Von zehn Alarmen der zweiten Lesung sind neun am gewählten Punkt messbar.

In zwei von 16 Ansichten liegen **alle drei Marken höchstens einen Kilometer auseinander**. In V187-296 rechts treffen die ersten beiden denselben Pixel an der Doppellinie, die dritte liegt 382 m daneben. In V187-301 links liegen die drei Marken im Abstand von höchstens 754 m an einer Kreuzung. Die Übereinstimmung betrifft den Ort in einem Bild. Drei Beobachtungen ersetzen keine neue Aufnahme.

* **[V187-296 · Dunkler Keil](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Aff4d1603&view=1&layers=visual&pegel=310&centre=-18.141021,160.511671#radar).** Das lange dunkle Band bleibt im Gegenbild sichtbar. In der zweiten Lesung ist links der lokale Gleichlauf mit +0,65859 stärker als bei allen acht gleichseitigen und acht verschobenen Vergleichen. An der rechts markierten Doppellinie beträgt er +0,40759. Ein versetzter Ausschnitt ist stärker. Der breite Saum einer Geländestufe könnte das Signal tragen. Als Nächstes den Saum entfernen und die feinen Linien getrennt prüfen.
* **[V187-297 · Schwarzes Viereck](B187-296/bf952718.svg).** Die erste Lesung markiert eine [dunkle Rinne](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Abf952718&view=1&layers=visual&centre=-18.099831,161.367685#radar) weit außerhalb der Lücke. Das eingefrorene Zentrum der zweiten Lesung (117, 444) enthält im Linksblick keine Messung. In Zeile 444 des lokalen Quellrasters liefern die Spalten 123 und 124 links zweimal den Fehlwert 0, rechts 124 und 119. Die Marke bleibt unverändert mit `missing` und dem Bildpaar im Beleg. Kein Korrelationswert, keine Farbe, keine Umdeutung als Schatten.
* **[V187-297 · Punktgruppe](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV187-297&view=1&layers=pyramid&pegel=310&centre=-18.217008,161.544121#radar).** Nur 270 m trennen die beiden Zusatzmarken. Bei 600 m Kernradius liegt der Kontrast rechts in der zweiten Lesung knapp unter dem stärksten Nachbarn, in der dritten darüber. Links bleibt er schwächer. Die lokale Korrelation rechts gegen links beträgt +0,33540. Die am festen Ort geprüfte Stereokorrelation ist mit +0,03065 deutlich schwächer. Die markierte Punktgruppe bestätigt sich in dieser Aufnahme nicht eindeutig.
* **[V187-301 · Helle Spitze](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV187-301&view=1&layers=pyramid&pegel=310&centre=-18.121136,166.477605#radar).** Im Linksblick ist die Mitte heller als der umgebende Ring, rechts dunkler. Die Umkehr bleibt bei 8, 16 und 24 Pixeln Radius an beiden Zusatzmarken bestehen. An einer Kreuzung geneigter Rippen kann die helle Flanke wechseln. Im [Kontrastvergleich](B187-296-track.json) übertrifft der Mittelwert an keiner der sechs Marken bei gleichem Radius in beiden Blicken alle acht Nachbarn. Zwei ergänzende Vergleiche an einem Kreuz und einem gewöhnlichen Knoten sind separat gekennzeichnet.
* **[V187-303 · Leiter](B187-296/3c8d1350.svg).** Kurze helle Rippen biegen an einer schrägen Grenze ab. Einzelne Linien laufen über die vermutete Leiter hinaus. Die Abstände vor und nach dem Knick sind die nächste Gegenprobe.

## Richtungen und dunkle Zentren

Der [zweite Prüfplan](B187-296-relief-plan.md) übernimmt aus V233-137 ein weiteres Richtungspaar. In V187-302 A4 rechts bestehen **99° und 138° bei zweimal 5,850 km** beide Filter im Gesamtfeld. [Sieben von neun Ausschnitten](B187-296-distance.json) bestehen. Verschiebt man das mittlere Quadrat 32 Pixel nach links oder rechts, scheitert die Probe. Am selben Ort im Linksblick bleiben 0/9.

Keine der 121 vollständigen Feldansichten im Standardraster besteht die gesamte [Abstandsprüfung](B187-296-distance.py). Mit 4,350 km als erstem Abstand bleiben höchstens 4/9, mit 3,975 km als zweitem 1/9 und mit beiden zusammen 4/9. Im [künstlichen Vergleich](../../tests/test_pyramids_forecast_187.py) genügt für jede der vier Abstandskombinationen eine passend ausgerichtete Schar paralleler Streifen für 9/9.

Die beiden Auswertungen der [Detailtafeln](B187-296-focus.json) wählen dieselben 39 Quadrate. In V187-297 rechts weicht nur der Texturabstand in der letzten Dezimalstelle ab (3,70854 und 3,70855). In V187-298 rechts berühren sich zwei davon nur an einer Ecke. Beide zeigen dieselbe helle Schräge. Acht von neun Einstellungen verbinden sie durch einen gemeinsamen Saum.

Drei [dunkle Zentren](B187-296-dark.json) übertreffen im Gegenblick alle acht festen Vergleichsstellen. In V187-296 links sind es 0,021753 gegenüber höchstens 0, rechts 0,099705 gegenüber 0,017552. In V187-300 links sind es 0,025007 gegenüber 0. Die [Auswahl](B187-296-dark.py) berücksichtigt die Streuung der Bildhelligkeit im Außenrahmen. Sie misst keine Geländerauheit.

Was ändert die Suche nach dem jeweils stärksten dunklen Zentrum in den Vergleichsflächen? In V187-296 links liefern alle acht Maxima im Gegenblick 0. Sucht man dort erneut, erreicht eine andere Stelle 0,209133. Pro Fläche passen 1.172 Prüfungen in drei Größen hinein. Die kleineren Kontrollflächen erlauben jeweils nur vier Positionen. In V187-296 rechts liefert nur eine der acht Flächen ein positives Maximum, in V187-300 links keine. Hier bleibt der Vergleich offen.

## Reproduktion und offene Abweichung

Die beiden Läufe haben [dieselben Grunddaten](runs/B187-296-8ebeed49bc341d49.json), aber getrennte Sichtprotokolle. Der [Vergleich](B187-296-readings.json) verbindet sie über die Prüfsumme jeder Aufnahme. Die ersten beiden Lesungen sind in der Bildliste sichtbar. Für den zweiten Satz sind auch [alle zehn Detailbilder](B187-296/) und die [Stereo-Gegenprobe](B187-296-second-stereo.json) archiviert.

Das Verzeichnis der [Lektionen](../review/lessons/) enthält nun 076 bis 081 zu den Zusatzprüfungen. Die neun neuen Einträge in der [Fragenliste](../review/questions.jsonl) sind bereits in #61 enthalten. Bei einer erneuten Kollision zuerst die Kennung und die Prüfsummen abgleichen. Unterschiedliche Notizen bleiben erhalten. Die erste publizierte Sichtung definiert weiterhin die Atlasmarken.

Eine Abweichung ist offen. Der strenge Nachtest mit `python -m tools.second_look --id B187-296 --check --repeat --jobs 2` meldet auf dem Vergleichsrechner einen anderen Beleg. In V187-297 rechts am Ursprung (192, 0) ergibt der Abstand zum fünften Nachbarn im Texturvergleich zweimal 3,70855, archiviert ist 3,70854. Die vollständigen Datensätze unterscheiden sich ausschließlich in diesem einen Zahlenfeld und der daraus berechneten Prüfsumme. Die Ursache bleibt offen. Der Zusatztest überprüft beide konkreten Prüfsummen und meldet das Ergebnis ausdrücklich. Kein Toleranzbereich wird eingeführt. Der Originalbeleg und die strenge Prüfung bleiben unverändert.

Für die erste Sichtung weichen auf diesem Rechner mit Standardeinstellungen vier beschreibende Texturabstände um bis zu 0,00007 ab. Der folgende Aufruf reproduziert den hinterlegten ersten Sichtbeleg exakt. Die Zusatzlesungen wurden auf einem AMD EPYC 9V74 mit den Standardeinstellungen aus `requirements-scan.txt` berechnet. Bei fehlenden Rohdaten zuerst die Downloadschritte des [ersten Berichts](B187-296.md) verwenden.

```bash
export PYTHONPATH=.
NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL OPENCV_CPU_DISABLE=AVX512-SKX python -m tools.visual_review replay --id B187-296
python research/survey/B187-296-readings.py
python research/survey/B187-296-readings.py --pixels
python research/survey/B187-296-water.py
python research/survey/B187-296-profile.py
python research/survey/B187-296-distance.py
python research/survey/B187-296-track.py
python research/survey/B187-296-dark.py
python -m tools.survey check
```

Der Aufruf ohne `--pixels` prüft die gespeicherten Beobachtungen, Detailbilder und Abstände. Mit `--pixels` kommen die Wiederholung der beiden Zusatzlesungen aus den Originalrastern, Stereo und der Vergleich aller Detailfelder dazu. Die [globale Auswahl](../review/priority.md) schlägt nach diesem Paket B151-320 als zufällige Kontrollfläche vor. Der Höhenvergleich reserviert dieses Gebiet nicht.
