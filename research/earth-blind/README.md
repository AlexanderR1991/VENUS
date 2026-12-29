# Gizeh · Findet die Suche die drei bekannten Pyramiden?

**Eine von drei Ortsmarken liegt innerhalb von 60 m um einen Treffer.** Dieser Treffer liegt bei Cheops, auf Platz 52 von 99. Die 100-m-Schablone ist viel kleiner als das rund 230 m breite Bauwerk. Eine räumliche Übereinstimmung allein reicht also nicht aus, um die richtige Form zu erkennen.

| Bekannter Mittelpunkt | Nächste Markierung | Innerhalb von 60 m |
| --- | ---: | --- |
| Cheops | 32,5 m | Ja |
| Chephren | 417,6 m | Nein |
| Mykerinos | 68,0 m | Nein |

Die 98 übrigen Markierungen sind ungeklärt. Für eine Fehlalarmrate fehlen vollständig klassifizierte Vergleichsflächen. Schon ein anderer Zuordnungsradius würde die Bilanz ändern. Beim Radius von 75 m käme Mykerinos hinzu, allerdings mit einer 250-m-Schablone für ein rund 106 m breites Bauwerk.

[Alle Fensterzahlen und 99 Markierungen](results.json) · [Rechnung](../../tools/earth_blind.py) · [Tests](../../tests/test_pyramids_earth_blind.py)

Eine [zweite Suche mit zwei Höhenringen](rings.md) prüft, wie stark das Gelände um einen Gipfel abfällt. In Sakkara liegt die stärkste Erhebung 56,1 m von der Djoser-Marke entfernt. Auch natürliche Hügel können diese Prüfung bestehen.

## Wie blind ist der Versuch?

Die Suche erhält nur Höhen, Rasterabstände und zehn allgemeine Seitenlängen von 100 bis 900 m. Erst nach der Rangfolge lesen wir die drei Mittelpunkte aus dem [Plateau-Modell](../../site/plateau-data.js). Die echten Seitenlängen und Lagen gehen nicht in die Suche ein. Gizeh selbst ist als Gebiet aus [TERRA](https://github.com/AlexanderR1991/TERRA/blob/d4664b13128ec53aa19c280144ac277a9d69dae6/research/gizeh-01.md) bekannt. Das ist ein ortsblinder Probelauf in einem bekannten Gebiet. [Zusätzliche Orte](SITES.md) testen die Übertragbarkeit. Eine sensorunabhängige Prüfung steht aus.

Wir verwenden alle 180 × 180 heutigen [SRTM-Höhen über CNES/CARS](https://github.com/CNES/cars/blob/0bfcdf0491a6fbb286606ab21399d65c921792dd/tests/data/input/phr_gizeh/srtm_dir/N29E031_KHEOPS.tif). Die [Umrechnung](../earth/) zieht 2 m Speicheraufschlag ab und übernimmt die lokalen Meterabstände. Die erste Pixelmitte liegt bei 30° N, 31,1° O. Die Höhen enthalten keine zusätzlich gezeichneten Pyramiden. Die Rasterfläche beträgt rund 26,74 km², davon haben 25,57 km² mindestens ein vollständiges Suchfenster. Große Fenster lassen am Rand mehr Fläche aus.

## Welche Formen überleben die Gegenprobe?

1. Pro Rasterpunkt und Suchbreite passen wir eine lokale Ebene im Kreis mit Radius 0,8 × Breite an und ziehen sie ab. FFT-Korrelationen beschleunigen den Vergleich. Wir nutzen nur vollständige Fenster.
2. Je sechs Drehungen von 0 bis 75° kombinieren wir mit drei Profilen. Sie enden in einer Spitze oder einer ebenen Fläche mit 25 bzw. 50 % der Seitenlänge. 20 runde Profile treten dagegen an, darunter Kegel, Stümpfe und Glockenkurven.
3. Der beste eckige Treffer braucht mindestens 0,75 Korrelation und 5 m angepasste Höhe. Sein quadrierter Korrelationswert muss den der besten positiv korrelierten Rundform um mindestens 0,02 übertreffen. Die Schwellen stammen aus TERRA. Für die sechs dort geprüften Breiten von 300 bis 900 m stimmen die Zellzahlen nach der Gegenprobe mit den [Referenzen](https://github.com/AlexanderR1991/TERRA/blob/d4664b13128ec53aa19c280144ac277a9d69dae6/results/gizeh-01.json) überein.
4. Über 253.532 Fenster bleiben 1.148 vor dem Rundvergleich und 130 danach. Wir sortieren nach Korrelation und unterdrücken schwächere Nachbarn unterhalb der halben größeren Suchbreite, auch zwischen verschiedenen Maßstäben. Von 99 übrigen Markierungen stammen 67 aus der 100-m-Suche. Bei nur drei bis vier Messabständen pro Seite können kleine Muster größere verdrängen. Die Rangfolge beschreibt Formähnlichkeit. Sie misst weder die wahre Breite noch die Wahrscheinlichkeit eines Bauwerks.

In der JSON-Datei zählen Zeilen und Spalten ab 0. Winkel laufen von Osten nach Süden, Höhen und Längen in Metern. Die Ortsprüfung ordnet jede Markierung höchstens einem Mittelpunkt zu, kleinster Abstand zuerst.

## Eingesetzte Formen

An denselben 25 Positionen setzen wir in zwei Kopien der Kachel jeweils 20 m hohe Stümpfe ein. Die eckigen Modelle haben 190–280 m Seitenlänge, zufällige Drehung und eine halb so breite Deckfläche. Die runden Kontrollen haben die gleiche Grundfläche und relative Abflachung. Alle Läufe suchen erneut auf der ganzen Kachel.

| Kachel | Positionen mit Markierung im 60-m-Radius | Davon gegenüber dem unveränderten Raster neu |
| --- | ---: | ---: |
| Unverändert | 1/25 | – |
| Quadratische Stümpfe | 18/25 | 17/25 |
| Runde Stümpfe | 6/25 | 6/25 |

Die sechs neuen Markierungen bei runden Formen zeigen, wie leicht das Gelände die Suche täuscht. Die künstlichen Formen ähneln den Schablonen. Die Fenster überlappen sich. Wir simulieren weder Erosion noch die Helligkeit eines Magellan-Radarbilds. Eine Übertragung der Quoten auf die Venus wäre unbegründet.

## Reproduzieren und ein zweites Gebiet prüfen

Im Projektverzeichnis mit Python ab 3.10 und NumPy aus den Projektabhängigkeiten ausführen.

```sh
python tools/earth_blind.py
python -m unittest discover -s tests -p 'test_pyramids_earth_blind.py'
```

Für ein unabhängiges, metrisch projiziertes Höhenraster in Metern muss Norden oben liegen. Die Spalten laufen nach Osten. Die CSV-Datei verwendet Kommas und enthält weder Kopfzeile noch Lücken oder NoData-Ersatzwerte. Die beiden Befehle zeigen Beispiele für 10 m Rasterabstand. Die Dateien sind nicht enthalten.

```sh
python tools/earth_blind.py --csv quadrate.csv --dx 10 --dy 10 > quadrate.json
python tools/earth_blind.py --csv plattform.csv --dx 10 --dy 10 --lengths 400 800 1200 1400 --aspect 3 > plattform.json
```

Der zweite Lauf vergleicht Rechtecke mit Ellipsen im Verhältnis 3 zu 1. Die kurze Seite muss mindestens drei Rasterabstände umfassen. Diese Variante ist an synthetischen Formen geprüft. Vor der Auswertung Gebiet, Suchgrößen, Trefferabstand und Kontrollflächen festlegen. Erst nach dem Speichern der Rangliste bekannte Orte einblenden. Neben der Wiedererkennung die Zahl der Fehlalarme pro abgesuchtem Quadratkilometer auf unabhängig geprüften Kontrollflächen berichten.

## English summary

The location-blind scan of a familiar SRTM tile places only one of 99 marks within 60 m of a known pyramid centre. Its template is too small for Khufu. Of 25 added flat-topped squares, 17 produce new nearby marks. Round controls produce six. The other 98 marks on the original tile remain unclassified. [Dahshur and Aguada Fénix](SITES.md) test transfer to two more places.
