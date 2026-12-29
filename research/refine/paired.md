# Überträgt sich der Gewinn auf Tellus und Artemis?

Mit der [lokalen Nachprüfung](README.md) ließen sich **30 von 56** schwachen Testmustern an identischer Lage in beiden Ansichten erkennen. Bisher waren es **28 von 56**. Auf den unveränderten Bildern stieg die Zahl einseitiger Meldungen von einer auf drei. Keine erreichte im Gegenblick die Schwelle von 0,65.

[Ergebnisse je Fenster](paired.json) · [Berechnung](../../tools/pyramid_refine_pairs.py) · [Tests](../../tests/test_pyramids_refine_pairs.py) · [Erster Paarvergleich](../paired/)

## Was auf den Originalaufnahmen auffiel

Die Suche prüfte 541.840 Ausgangslagen in 112 Ansichten. Die Verfeinerung bewertete 769.143 Varianten in 10.844 lokalen Umgebungen. Jede gemeldete Schablone wurde in beiden Bildern mit derselben gespeicherten Lage, Größe und Drehung nachgemessen.

| Fenster | Weg | Rechts | Links | Seite |
| --- | --- | ---: | ---: | ---: |
| Tellus T07 | Nachprüfung | 0,66449 | 0,00000 | 1,61 km |
| Tellus T13 | Bisherige Suche | 0,66067 | 0,05555 | 2,48 km |
| Artemis A04 | Nachprüfung | 0,68966 | 0,00000 | 2,01 km |

Bei T07 ergibt die auf drei Nachkommastellen gespeicherte Schablone rechts 0,66449. Vor der Rundung betrug der Wert 0,66448. Die Nullen sind Messwerte. Für alle drei Meldungen lagen Daten im Gegenblick vor. Ob eine natürliche Geländeform den Ausschlag gab, lässt sich aus diesen Werten allein nicht entscheiden.

## Was die Kontrolle zeigt

| Kriterium für das eingesetzte Muster | Bisher | Mit Nachprüfung |
| --- | ---: | ---: |
| Einzelne Ansichten | 73/112 | 83/112 |
| Mindestens eine Ansicht pro Fenster | 45/56 | 49/56 |
| Beide getrennten Suchen erkennen das Muster | 28/56 | 34/56 |
| Dieselbe Schablone besteht in beiden Ansichten | 28/56 | 30/56 |
| Davon Tellus | 8/24 | 9/24 |
| Davon Artemis | 20/32 | 21/32 |

Bei getrennter Suche dürfen beide Bilder leicht verschiedene Formen liefern. Für die strengere Prüfung muss mindestens eine dem Einsatz zugeordnete Schablone auf beiden Bildern bestehen. Pro Fenster zählt ein Einsatz höchstens einmal. T06 und A27 liefern die zwei zusätzlichen Wiederfunde. Alle drei Meldungen außerhalb der Zuordnung lagen exakt an den schon auf den Originalbildern gemeldeten Stellen.

Pro Fenster wurde dieselbe Form A mit 20 Graustufen Amplitude in beide Ansichten eingefügt. Die Zufallsstarts 427107 bis 427162 bestimmen jeweils bis zu 16 Vorschläge. Der erste in beiden Bildern vollständig gültige Bereich von 213 × 213 Pixeln zählt. Alle 56 Fenster waren geeignet. Die Parameter und Zuordnungstoleranzen des [Pilotversuchs](README.md) blieben fest.

Der Gewinn bei identischer Schablone ist klein. Gleiche künstliche Helligkeitsänderungen in beiden Bildern begünstigen den Vergleich. Echte Radarhelligkeit kann sich mit der Blickrichtung stark ändern. Die zwei zusammenhängenden Streifen erlauben keine globale Fehlalarmquote. Die Flächenbilanz bleibt unverändert.

## Reproduktion

Vorausgesetzt sind die [beiden geprüften FMAP-Streifen](../paired/README.md#reproduktion) in `cache/layers/`. Das Programm liest lokale Bildwerte und prüft Maße und Prüfsummen.

```bash
python -m unittest discover -s tests -p 'test_pyramids_refine*.py' -v
python -m tools.pyramid_refine_pairs --jobs 4 --check
```

Der zweite Befehl überprüft sämtliche Fenster und Zähler. Die Option `--out neuer-paarlauf.json` anstelle von `--check` erzeugt einen neuen Bericht.
