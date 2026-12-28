# Zwei Radarfelder unter der Lupe

Im [Vergleich von 389 Feldern](README.md) erreichten **zwei Felder** die Schwellen für zwei Vorlagen. In beiden Fällen waren es die dunklen Streifen und die unterbrochenen Bögen aus [Maxwell Montes](../maxwell-scale/). Kein Feld erreichte alle drei Schwellen. Die folgende Gegenprobe haben wir nachträglich gewählt. Sie umfasst beide Fälle.

![Oben das nördliche und unten das südliche Feld, jeweils links ohne und rechts mit Suchfenstern.](double.png)

Jedes Bild zeigt 19,2 × 19,2 km mit Norden oben und einem 2-km-Maßstab. Rechts sind die verglichenen Bildausschnitte eingerahmt. Orange steht für Vorlage 1, Türkis für Vorlage 2. Die Rahmen geben die Filtergröße an. Sie sind keine vermessenen Umrisse. Kontrast je Feld zwischen dem 1. und 99. Perzentil gestreckt.

| Bild | Mitte des Feldes | Klasse bei 310 m | Abstand der beiden Fenstermitten | Überdeckter Teil des kleineren Fensters |
| --- | --- | --- | ---: | ---: |
| 1 · 1-6 | 52,477° N · 355,216° O | überflutet | 2,85 km | 77 % |
| 2 · 3-3 | 55,289° S · 13,751° O | Zwischenzone | 2,34 km | 88 % |

Die Fenster greifen größtenteils auf dieselben Bildwerte zu. Die beiden Vorlagen durften unabhängig voneinander gedreht, skaliert und platziert werden. Daraus folgt keine Wiederholung der ursprünglichen geometrischen Anordnung.

## Hält die Ähnlichkeit aus der anderen Richtung?

![Feld 2 in beiden Radaransichten von Magellan. Links FMAP Left Look, rechts FMAP Right Look.](opposite.png)

Dasselbe südliche Gebiet im linken und rechten Radarbild. Das längliche Band ist auf beiden Bildern zu sehen. Bei den feineren Vorlagen ändert sich die Ähnlichkeit deutlich. Wir haben die Ausschnitte am selben Kartenort mit unveränderter Drehung und Größe geprüft. Es wurde in der Gegenansicht kein neuer Bestwert gesucht.

| Bild | FMAP | Gültige Rasterwerte im Quadrat | Vorlage 1 | Vorlage 2 |
| --- | --- | ---: | ---: | ---: |
| 1 | Left | 65.536 | 0,550 | 0,297 |
| 1 | Right | 0 | fehlt | fehlt |
| 2 | Left | 65.536 | 0,528 | 0,285 |
| 2 | Right | 65.536 | 0,096 | −0,086 |

Die Schwellen des ersten Suchlaufs liegen bei 0,503 und 0,245. In Bild 2 erreicht die Gegenansicht keine davon. Für Bild 1 fehlt die Gegenansicht in diesem Produkt. Das ist eine Datenlücke. Radarhelligkeit, Schatten und die Lage geneigter Flächen im Bild können sich mit der Blickrichtung ändern. Der Vergleich testet nur die Wiederholbarkeit der Bildähnlichkeit. Er belegt weder eine bestimmte Geländeform noch eine künstliche Struktur.

## Nachvollziehen

- [Alle Felder](survey.json) · [Prüfsummen und Einzelwerte](recheck.json) · [Auswertung](../../tools/coast_recheck.py) · [Prüflauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52403390104)
- NASA/JPL Magellan · USGS [FMAP Left Look](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) und [Right Look](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_right_look_global_mosaic_75m)
- Die Bildfenster in `score` verwenden Mittelpunkte in 75-m-Schritten und Abmessungen in 300-m-Schritten. Der Abstand ergibt sich aus der euklidischen Distanz im lokalen Bild. Für die Überdeckung teilen wir die Schnittfläche der beiden achsenparallelen Fenster durch die kleinere Fensterfläche. Die Datenlücke wird als `null` erfasst.

```sh
python -m pip install -r requirements-scan.txt
python -m tools.coast_recheck --output /tmp/venus-coast-pair-new
```

Der Lauf liest beide Blickrichtungen, kontrolliert die Fensterprüfsummen des ersten Suchlaufs und reproduziert alle sechs Ausgangswerte mit einer Toleranz von 0,0001. Das Ausgabeverzeichnis muss neu sein.
