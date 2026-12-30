# Virtuelle Magellan · Was bleibt von Gizeh im Radarbild?

**Im Modell sieht die teilweise verschüttete Einzelpyramide aus beiden Blickwinkeln einem Kegel ähnlicher als der unversehrten Pyramide.** Auch die Übereinstimmung zweier Blicke kann täuschen.

[Programm](../../tools/virtual_magellan.py) · [Tests](../../tests/test_pyramids_virtual_magellan.py) · [Pyramiden im Radarbild](../layers/README.md)

## Wiederholen

Mit den Paketen aus `requirements-scan.txt` im Hauptverzeichnis ausführen. Die Ausgabe enthält alle 21 Bildpaare als Messwerte in JSON. Das Experiment liest keine Venusaufnahmen und vergibt weder Fläche noch Farbe.

```bash
python -m tools.virtual_magellan --left-angle 35 --right-angle 25 --seed 42
python -m unittest discover -s tests -p 'test_pyramids_virtual_magellan.py' -v
```

## Ein Experiment mit bekannter Lage

Wir berechnen sieben unversehrte Höhenmodelle aus beiden Blickrichtungen ohne Rauschen. Dann verschieben wir die Testformen 25 m nach Osten und Süden und erzeugen je drei Varianten mit Radarkörnung. Alle Vergleiche verwenden das ganze Feld, bei fester Orientierung und Größe. Im Linksblick wählen wir die beiden Vorlagen mit der höchsten normierten Korrelation. Im Rechtsblick wiederholen wir genau diesen Vergleich. Ein negatives `rightMargin` bedeutet, dass die zweite Vorlage jetzt besser passt. Auch bei fast signalarmen Bildern gibt es eine erste Wahl.

| Testform | Erste Wahl links | Zweite Wahl links | Korrelation links | Vorsprung rechts |
| --- | --- | --- | ---: | ---: |
| Gizeh in Originalgröße | Gizeh | Kegel | 0,041 | +0,041 |
| Gizeh achtfach vergrößert | Gizeh ×8 | Kegel | 0,729 | +0,382 |
| Gizeh ×8 mit abgerundeten Kanten | Gizeh ×8 | Kegel | 0,628 | +0,321 |
| Einzelpyramide ×8 | Einzelpyramide ×8 | Kegel | 0,597 | +0,035 |
| Einzelpyramide ×8, teilweise verschüttet | Kegel | Einzelpyramide ×8 | 0,256 | +0,018 |

Im Standardlauf entspricht die erste Wahl in 18 von 21 Fällen dem eingesetzten Modell. In 19 Fällen behält sie im zweiten Blick die Führung. Die [bestehende Pyramidensuche](../../tools/pyramid_layers.py) sucht frei im Bild und meldet in den 42 Ansichten keine Form über ihrer Schwelle. Ihre Zahl geprüfter Lagen kann auch null sein. Dieser Suchauftrag ist deutlich schwieriger als die Wahl zwischen sieben vorgegebenen Modellen an bekannter Stelle.

Die Vorlagen und Testbilder stammen aus demselben Projektionsmodell. Die 18 Wiedererkennungen messen ausschließlich die Unterscheidbarkeit dieser sieben Vorgaben im Versuch. Erst getrennte, bislang ungenutzte Geländeformen, tatsächliche Aufnahmegeometrien und unabhängige Radaraufnahmen könnten zeigen, ob das Verfahren auf die Venus übertragbar ist.

## Gizeh und Gegenformen

Die [GIZA-Maßtabelle](https://github.com/AlexanderR1991/GIZA/blob/5f30efae640fb34a670b20fbfd4f223ab02a91a8/data/scales.v1.json) liefert die drei Seiten, Höhen und Abstände. [VENUS](../../tools/giza_geometry.py) übernimmt die Mittelpunkte aus Petries Messachsen mit x nach Osten und y nach Süden. Die drei idealen Grundflächen liegen hier parallel auf einer Ebene. Unterschiede der Basishöhen, Verkleidung und Topografie bleiben außen vor. Die Cheops-Seite umfasst 3,07 Rasterabstände, bei achtfacher Vergrößerung 24,57. Erst ab 20 Rasterabständen beginnt die Standardsuche.

Hinzu kommen eine einzelne achtfach vergrößerte Cheops-Form, eine frei entworfene Hofanlage mit Tor und Zentralbau sowie Kegel, Krater und Bergrücken. Die abgerundete Variante glättet das Höhenfeld mit einer Gaußfunktion von 125 m Standardabweichung und reduziert die Höhen um ein Viertel. Die verschüttete Variante deckt 40 % des Höhenmaximums zu und füllt die tiefsten 40 % der Senke. Beide sind Formversuche ohne zeitliche Datierung.

## Was die Projektion vereinfacht

- Höhenzellen von 25 m werden zeilenweise in Flugbahnquerrichtung betrachtet. Die Sendeseite liegt beim Linksblick im Westen, beim Rechtsblick im Osten. Der Einfallswinkel θ zählt ab der Senkrechten. Die gewählten Winkel liegen im [Bereich der Magellan-Mission](https://nssdc.gsfc.nasa.gov/planetary/mgncycles.html). Sie beschreiben keine bestimmte Aufnahme.
- Für die vom Sensor weg wachsende Bodenkoordinate x und Höhe z wird das Echo nach x − z / tan(θ) verschoben. Bei umgekehrter Reihenfolge steigt `reversedSteps`. Liegt z + x / tan(θ) unter dem bisherigen Maximum der Zeile, zählen wir die Zelle als verdeckt. Das [USGS-Handbuch, S. 12–13](https://pubs.usgs.gov/of/1994/0438/report.pdf#page=13) erklärt die geometrischen Effekte. Eine dunkle Flanke allein belegt keinen Schatten.
- Ein vereinfachter Rückstreuwert hängt quadratisch vom positiven, auf ebenen Boden normierten Einfallskosinus ab. Sichtbare Beiträge werden in Entfernungszellen addiert. Die angenommene Gaußantwort hat Halbwertsbreiten von 120 m längs und 180 m quer zur Bahn. Danach mitteln wir auf 75 m, multiplizieren mit Gammarauschen (Formparameter 8, Mittelwert 1) und skalieren logarithmisch. Für die Zustände derselben Form bleibt das Rauschfeld pro Blick gleich.
- Dieses Modell lässt unter anderem Materialkontraste, kohärente Interferenz, Mehrfachreflexion und die genaue Instrumentkalibrierung offen. Aus den synthetischen Helligkeiten lässt sich keine reale Bauhöhe bestimmen.
