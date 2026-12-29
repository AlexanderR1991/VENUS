# Äquator und 10,5° Nord · Was hält dem zweiten Blick stand?

[Historische Messreihe aus PR #22](../) · Die Flächenangaben gelten nur für diesen Versuch. Die aktuelle Flächenbilanz bleibt unverändert.

**Kein neues Muster erreicht in beiden Ansichten 0,65.** Die stärkste Übereinstimmung in den neuen Fenstern liegt bei 10,738026° N und 81,707628° O. Im Rechtsblick erreicht die Prüfschablone dort 0,50000 und im Linksblick 0,42983. Für den Vergleich zählt der kleinere Wert. Auch die 30 inneren Fenstergrenzen lieferten keinen Treffer.

![Die stärkste gemeinsame Prüfschablone der beiden Streifen jeweils im Links- und Rechtsblick](comparison.png)

Die orangefarbenen Ecken zeigen, wo die Schablone geprüft wurde. Die vier Bildfelder sind jeweils 6 × 6 km groß und verwenden dieselbe Grauwertskala von 0 bis 255. Die Messung erfolgt vor der Darstellung. Die Koordinaten dienen dem Wiederfinden der Schablone. Die Anzahl der Dezimalstellen ist keine Angabe zur Lagegenauigkeit. Ein Formwert ist keine Wahrscheinlichkeit und erlaubt keine Aussage über Höhe oder Ursprung.

[Vorab festgelegter Suchplan](plan.md) · [Primärlauf](../../../tools/pyramid_transects.py) · [Bildvergleich](../../../tools/pyramid_comparison.py) · [Magellan-FMAP-Quellen](../../../atlas/sources.json)

## Zwei weit getrennte Streifen

Je 16 benachbarte Fenster mit je 1.536 × 768 Rasterzellen nach Breitenkorrektur. Wir zählen jeden gültigen Bildpunkt über beide Ansichten nur einmal. Die 32 Fenster umfassen 37.748.731 gültige Zellen oder rund 212.337 km². Davon sind rund 178.177 km² in beiden Ansichten gültig. Diese Zahlen beschreiben die Eingangsfläche vor dem größenabhängigen Randabzug. [Flächengrenzen](../../atlas/)

| Streifen | Vorschläge v1 | Beidseitig prüfbar | Gegenblick fehlt | Stärkstes Paar | Beste Einzelansicht |
| --- | ---: | ---: | ---: | --- | --- |
| [10,5° Nord](../north10-run.json) | 54.349 | 51.523 | 2.826 | N10-14 · 0,42983 | N10-13 · 0,60607 |
| [Äquator](../equator-run.json) | 52.597 | 51.030 | 1.567 | EQ-11 · 0,40000 | EQ-10 · 0,58621 |
| Gesamt | 106.946 | 102.553 | 4.393 | | |

In EQ-01 und EQ-02 fehlen sämtliche Rechtsblickdaten. Für beide Fenster bleibt der Gegenwert im Messprotokoll offen. Bei den zwei stärksten Einzelansichten liegt am selben Ort jeweils ein gemessener Gegenwert von null vor. Keine der 28 Gittervorschläge erreichte die Schwelle. Wir verglichen Pyramidenvorschläge in beiden Suchrichtungen bei fester Position, Seitenlänge und Orientierung. Die Zahl der Vergleiche entspricht weder unabhängigen Versuchen noch verschiedenen Objekten.

Die [Fenstergrenzen im Nordstreifen](north10-seams.json) lieferten 2.038 auswertbare Vergleiche und 121 fehlende Gegenwerte. An den [Fenstergrenzen am Äquator](equator-seams.json) waren es 1.905 und 40. Das Maximum von 0,37931 lag an der Grenze von N10-13 und N10-14. Die überlappenden Randbilder erhöhen die Fläche um 0 km².

## Hat der Seitenlichtfilter etwas übersehen?

Von 10.421 Vorschlägen des experimentellen [Zusatzfilters](../../sidelook/) ließen sich 7.423 nach Masken- und Randprüfung messen. Drei überschritten die erste Schwelle. Für die strengere Prüfung muss auf beiden Hälften der zweiten Diagonalen der Kontrast an mindestens 9 von 12 Stellen mit einheitlichem Vorzeichen ausfallen. Alle drei scheiterten daran. Zur Diagnose wurde ihr Gegenblick zusätzlich mit derselben Diagonalen ausgewertet. Das ändert die Auswahlregel nicht.

| Fenster · Rechtsblick | Ort | Seitenlänge | Zusatzwert | Schwächere Hälfte der zweiten Diagonale | Linksblick |
| --- | --- | ---: | ---: | ---: | ---: |
| N10-02 | 10,271675° N · 68,730970° O | 2,1645 km | 0,65517 | 3 / 12 | 0 |
| N10-14 | 10,629987° N · 82,527731° O | 1,5663 km | 0,65041 | 8 / 12 | 0 |
| EQ-11 | 0,027090° N · 196,347241° O | 1,5000 km | 0,65517 | 8 / 12 | 0 |

Das sind andere Positionen als die gezeigten Paarmaxima. In den beiden oberen Bildern verlaufen helle Streifen über die Schablone hinaus. Auch im unteren Bildpaar ziehen sich schräge Bänder durch das Umfeld. Durchgehende Geländestrukturen kommen damit als einfachere Erklärung infrage. Die Bilder allein erlauben keine geologische Zuordnung.

## Wie oft finden wir absichtlich eingesetzte Muster wieder?

Wir verwendeten acht neue Linksblick-Hintergründe und je zwölf vorab bestimmte Plätze. Drei Plätze in EQ-10 fielen wegen Datenlücken aus. Für jede Zeile bleiben dieselben 93 gültigen Plätze. Form A hat gegenüberliegende helle Flächen, B hat benachbarte. Die zweifarbigen Quadrate prüfen, ob eine einfache diagonale Teilung schon als vierflächige Form durchgeht. Alle Kopien verwenden 40 DN Amplitude. Bei den kleinen Formen ist die Größe an die Spaltenfolge gebunden. Deshalb werten wir die vier Größen nur gemeinsam aus. Die [Zuordnung](../../../tools/pyramid_recovery.py) erlaubt höchstens 15 % der Seitenlänge als Ortsabweichung, 20 % Größenabweichung und 10° Drehabweichung. Sie prüft die Geometrie des Quadrats modulo 90°, die Richtung der hellen Diagonale bleibt dabei offen.

| Seitenlänge | Eingesetztes Muster | v1 | Mit Zusatzfilter | Mit strenger Zusatzprüfung |
| --- | --- | ---: | ---: | ---: |
| 32–104 px | A | 90 | 90 | 90 |
| 32–104 px | B | 4 | 89 | 64 |
| 32–104 px | Zweifarbig, Fehlalarme | 0 | 93 | 6 |
| 20–23 px | A | 86 | 86 | 86 |
| 20–23 px | B | 0 | 84 | 45 |
| 20–23 px | Zweifarbig, Fehlalarme | 0 | 91 | 7 |

**Folgerung.** Bei 1,50 bis 1,725 km Seitenlänge hilft der strenge Zusatzfilter dem Muster B, verfehlt aber 48 von 93 Beispielen. Dazu kommen sieben Verwechslungen mit der Negativkontrolle. Beim kleinen Muster A gab es in allen drei Varianten eine weitere Meldung außerhalb der Zuordnungstoleranz. Ergebnisse aus denselben Hintergründen hängen zusammen. Die Quoten beschreiben diese eingesetzten Kontraste. Sie lassen sich nicht auf beliebige Geländeformen der Venus übertragen. Der Filter bleibt experimentell. Kein Farbstatus ändert sich.

[Zusatzversuch Nord](north10-extra.json) · [Zusatzversuch Äquator](equator-extra.json) · [Rohfenster und Prüfsummen Nord](../north10.json) · [Rohfenster und Prüfsummen Äquator](../equator.json)

## Wiederholbarkeit

Die [erste Messung](https://github.com/AlexanderR1991/VENUS/actions/runs/52513830358) legt die Referenz fest. Beim [ersten Wiederholungsversuch](https://github.com/AlexanderR1991/VENUS/actions/runs/52514439374) stimmten die Rohdatenprüfsummen im Nordstreifen. Der exakte Vergleich des Nordprotokolls scheiterte und beendete den Versuch vor dem Äquator. Welche Werte abwichen, wurde dabei nicht protokolliert. Die Ursache bleibt offen.

Die [vollständige Wiederholung mit Einzelvergleich](https://github.com/AlexanderR1991/VENUS/actions/runs/52514813549) ergab keine Abweichungen der Fensterlisten, v1-Werte oder Randprotokolle (`VEN_COMPARE []`). Auch die Messzähler und Kontrollversuche stimmen überein. Die Detaildaten der drei abgelehnten Vorschläge wurden erst bei dieser Wiederholung ergänzt. Die Grafik stellt die gespeicherten v1-Maxima dar. Für weitere Wiederholungen vergleicht der folgende Befehlssatz auch die Zusatzprotokolle und bricht bei Abweichungen ab.

## Wiederholen

Mit Python 3.11 im Projektverzeichnis. Die ersten beiden Aufrufe nach der Installation laden die festgelegten Ausschnitte der USGS-Mosaike, prüfen deren Rohwerte und vergleichen sämtliche Ergebnisse mit den gespeicherten Protokollen. Mit vorhandenem Cache entfällt `--download`. Für die Vergleichsgrafik wird zusätzlich DejaVu Sans benötigt.

```bash
python -m pip install -r requirements-scan.txt
python -m tools.pyramid_transects north10 --download --jobs 3
python -m tools.pyramid_transects equator --download --jobs 3
python -m tools.pyramid_comparison --out comparison.png
python -m unittest discover -s tests -p 'test_pyramids_transects.py' -v
```

Daten und Bildnachweis · NASA/JPL, Magellan Team, USGS Astrogeology Science Center. Die Darstellung verwendet aus den Messrastern abgeleitete Grauwerte und eingezeichnete Prüfschablonen.
