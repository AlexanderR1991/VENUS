# Was bringt eine feinere Platzierung der Schablone?

Auf sieben bekannten Magellan-Hintergründen fand die [bisherige Pyramidensuche](../layers/) 52 von 84 schwach eingezeichneten Testmustern. Mit einer [lokalen Nachprüfung](../../tools/pyramid_refine.py) stieg die Zahl auf **68 von 84**. In den sieben unveränderten Aufnahmen blieb jede geprüfte Variante unter der Schwelle. Diese Nachprüfung ändert weder die [Flächenbilanz](../scan-progress.md) noch die Bewertungen im Atlas.

[Messwerte je Aufnahme](results.json) · [Tests](../../tests/test_pyramids_refine.py) · [Quellfenster](../../atlas/registered.json)

## Originalaufnahmen

Aus 20.954 geprüften Ausgangslagen lagen 476 im Bereich von 0,40 bis unter 0,65. Nach dem Zusammenfassen räumlich naher Vorschläge blieben 367 Stellen. Für diese Stellen wurden einschließlich der Ausgangslagen 26.064 Varianten geprüft. Sie sind stark voneinander abhängig.

Bei Maat Mons (PIA00106) stieg der beste Formwert von 0,60000 auf 0,62740. Die Schablone drehte sich um vier Grad. Sie blieb 1,50 km breit und lag bei 0,919° N und 194,287° O. Die vier Flächen erklärten weiterhin zu wenig der Helligkeitsunterschiede. Der Wert misst die Übereinstimmung mit einem Bildmuster. Eine Wahrscheinlichkeit für ein Bauwerk lässt sich daraus nicht ableiten.

## Kontrollversuch

Je Fenster werden zwölf gedrehte Quadrate mit 32 bis 104 Pixeln Seitenlänge an neuen Positionen eingesetzt. Die Zufallsstarts reichen von 927331 bis 927337. Beide Varianten durchsuchen jeweils das gesamte Bild ohne Kenntnis der Positionen. Erst danach wird mit dem [bestehenden Zuordnungsverfahren](../../tools/pyramid_recovery.py) geprüft, ob Mittelpunkt, Seitenlänge und Winkel innerhalb von 15 % der Sollseite, 20 % und 10° modulo 90° liegen. Jede eingesetzte Form darf einmal zählen.

| Muster | Amplitude in Graustufen | Bisher | Mit Nachprüfung |
| --- | ---: | ---: | ---: |
| A · gegenüberliegende Seiten hell | 20 | 52/84 | 68/84 |
| A · gegenüberliegende Seiten hell | 40 | 82/84 | 84/84 |
| B · benachbarte Seiten hell | 40 | 0/84 | 3/84 |
| Zweifarbiges Quadrat · Verwechslungen | 40 | 0/84 | 0/84 |
| Gleichmäßig helles Quadrat · Verwechslungen | 40 | 0/84 | 0/84 |
| Zweigeteilte Kreisscheibe · Verwechslungen | 40 | 0/84 | 0/84 |

In keiner Reihe gab es weitere Meldungen außerhalb der Zuordnungstoleranz. Die 84 Positionen werden für jede Zeile wiederverwendet. Die [künstlichen Helligkeitsmuster](../sidelook/) vereinfachen Radareffekte. Für Fall B bleibt die Schwäche deutlich. Der getrennte [Zusatzfilter für benachbarte helle Seiten](../../tools/pyramid_sidelook.py) war in beiden Vergleichsarmen ausgeschaltet.

## Ablauf

1. Die ursprüngliche Suche läuft unverändert. Schon gemeldete Stellen behalten Vorrang. Bei abgelehnten Vorschlägen ab 0,40 bleibt pro räumlicher Gruppe der stärkste erhalten.
2. Pro Stelle prüfen wir bis zu 81 Varianten. Jede Achse des Mittelpunkts variiert um 0 oder ±4 % der Ausgangsseite, die Seitenlänge um 0 oder ±7,5 % und die Drehung um 0 oder ±4°. Rasterlücken, unvollständige Ränder und Seiten außerhalb von 20 bis 160 Pixeln schließen die jeweilige Variante aus.
3. Der [ursprüngliche Formtest](../../tools/pyramid_layers.py) muss bei mindestens drei Varianten mit mindestens zwei verschiedenen Mittelpunkten jeweils 0,65 erreichen. Nahe Doppelmeldungen werden unterdrückt. Die Varianten beziehen sich auf dieselbe Aufnahme. Zur Bestätigung wäre eine zweite Blickrichtung nötig.

Der zusätzliche Aufwand und die größere Zahl möglicher Zufallstreffer müssen auf räumlich getrennten Gebieten mit anderen Geländeformen geprüft werden. Der nächste Versuch sollte vorab feste Suchregeln und einen Vergleich beider Blickrichtungen vorsehen. Aus diesen sieben Fenstern lässt sich keine globale Fehlalarmquote bestimmen.

## Reproduktion

Im Projektstamm mit den Paketen aus `requirements-scan.txt` ausführen. Die verwendeten Bibliotheksversionen stehen im Messprotokoll. Die Bildwerte werden vor der Auswertung gegen die gespeicherten Prüfsummen geprüft.

```bash
python -m unittest discover -s tests -p 'test_pyramids_refine.py' -v
python -m tools.pyramid_refine --jobs 4 --check
```

Der zweite Befehl vergleicht alle Zähler je Aufnahme und die Summen. Mit `--out neuer-lauf.json` anstelle von `--check` lässt sich ein eigener Bericht anlegen. Ein lokales, metrisch entzerrtes Grauwertbild kann mit `python -m tools.pyramid_refine --input bild.npy` analysiert werden. Erwartet wird ein zweidimensionales Raster mit Werten von 0 bis 255 und NaN für Lücken.

## English summary

Local refinement recovered 68 of 84 weak synthetic patterns, up from 52 on the same seven backgrounds. Only 3 of 84 patterns with adjacent bright faces were recovered. There were no detections on the original images or three sets of 84 decoys. The largest original-image score after refinement was 0.62740 at Maat Mons, below 0.65. This pilot adds no coverage. Its many correlated trials need validation on new terrain.
