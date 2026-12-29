# Sechs historische Magellan-Streifen

[PR #22](https://github.com/AlexanderR1991/VENUS/pull/22) untersuchte 96 Radarfenster mit 136 nutzbaren Ansichten. **N20-03** erreicht im Linksblick 0,68966. Nur eine von 25 Positionen überschreitet die Schwelle 0,65. Im Rechtsblick und im Stereomosaik fehlt die nötige Abdeckung. Bei keiner der 133.146 auswertbaren Paarprüfungen überschreitet dieselbe Schablone in beiden Blicken die Schwelle.

| Versuchsreihe | Fenster | Nutzbare Ansichten | Vergleiche am gleichen Ort | Gegenwert fehlt |
| --- | ---: | ---: | ---: | ---: |
| [Äquator und 10,5° Nord](two-strips/) | 32 | 62 | 102.553 | 4.393 |
| [20° N, 25° S, 50° N und 45° S](four-strips/) | 64 | 74 | 30.593 | 64.266 |
| Gesamt | 96 | 136 | 133.146 | 68.659 |

Die getrennte Auswertung enthält 107.006.807 gültige Zellen, davon 42.747.265 in beiden Blicken. Bei 75 m Rasterweite entspricht das rund 601.913 km² und 240.453 km². Diese Werte beschreiben nur die sechs Streifen. Sie erhöhen die [aktuelle Flächenbilanz](../survey/status.json) um **0 km²**. Randproben und künstlich eingesetzte Vergleichsmuster bleiben ebenfalls getrennt. Für die laufende Reihe gelten die [heutigen Anforderungen](../../AGENTS.md) einschließlich vollständiger Sichtprüfung.

Die ursprünglichen Fensterlisten, Messprotokolle, Prüfpläne und Bilder stammen aus [3739486](https://github.com/AlexanderR1991/VENUS/tree/3739486832f9919e965d04092507c665c44dde65/research/paired). Die Offline-Tests prüfen die Zuordnung der Fenster, Maxima, Masken, fehlenden Vergleiche und Kontrollen. Die beiden Berichte dokumentieren die früheren Wiederholungen und die Befehle für eine vollständige Neumessung aus den Radarwerten.

```bash
python -m unittest discover -s tests -p 'test_pyramids_transects.py'
python -m unittest discover -s tests -p 'test_pyramids_four_strips.py'
```
