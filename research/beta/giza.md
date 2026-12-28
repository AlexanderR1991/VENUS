# Gizeh 04 · Die drei Nachbarfenster bei Beta Regio

[Streifen im Radarbild](README.md) · [Drei Messfenster](windows.json) · [Werte und Kartenpositionen](giza.json) · [Programm](../../tools/beta_giza.py)

**Kein Treffer in den drei weiteren Fenstern.** Die nach Norden ausgerichtete Gizeh-Vorlage erreicht beim stärksten Paar 0,331. Im selben Nordsektor schneidet die vollständig gespiegelte Vorlage in allen drei Fenstern besser ab. Auch ihr höchster Wert von 0,430 liegt klar unter der Schwelle von 0,70. Die ursprüngliche Anordnung hebt sich in dieser Stichprobe nicht von den Kontrollen ab.

## Was hier geprüft wird

Wir suchen drei vergrößerte, annähernd nach Norden ausgerichtete Quadratgrundrisse. Die relativen Größen und Abstände stammen aus der [Geometrie der drei großen Pyramiden von Gizeh](../giza.md). Das [Ausgangsfenster](../compass/) hatte im vorigen Nordvergleich mit 0,465 den höchsten Paarwert. Der Test hier verwendet ausschließlich drei benachbarte Ausschnitte desselben Radarmosaiks. Sie teilen keine Bildpunkte mit dem Ausgangsfenster und wurden wegen der hellen Linie ausgewählt. Sie sind keine unabhängigen Aufnahmen desselben Orts.

Die [bisherige Nordprobe](../compass/README.md) bleibt unverändert. A entspricht Cheops, B Chephren und C Mykerinos. Wir wählen ein Paar A und B nach dem schwächeren der beiden Kantenwerte aus. Erst danach wird der vorhergesagte Ort von C geprüft. Für ein vollständiges Muster müssen alle drei Werte mindestens 0,70 erreichen. Die Werte beschreiben die Gleichmäßigkeit des Kontrasts an den vier Seiten eines Quadrats. Einzelne lange Linien reichen dafür nicht aus.

**Neue Gegenprobe.** Was verändert sich, wenn man die ganze Anordnung an einer Nord-Süd-Achse spiegelt? Im Original liegt B südwestlich von A, im Spiegelbild südöstlich. Für beide Varianten prüfen wir den Nordsektor und die Drehungen um +30° und −30°, jeweils mit ±5° Spielraum. Jede der sechs Suchen wählt ihre eigenen Anker. Diese Spiegelung der ganzen Gruppe ist von der alten Gegenprobe zu unterscheiden, die nur C an der Geraden durch A und B spiegelt.

## Stärkstes Paar je Fenster und Suchrichtung

Die Spalten zeigen das Maximum des schwächeren Kantenwerts von A und B. Die positiven Drehwinkel laufen im Uhrzeigersinn. Norden bezeichnet 0°.

| Fenster | Nord | +30° | −30° | Spiegel Nord | Spiegel +30° | Spiegel −30° |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Nord](north.png) | 0,325 | 0,390 | 0,372 | 0,387 | 0,414 | 0,353 |
| [Ost](east.png) | 0,314 | 0,326 | 0,343 | 0,430 | 0,385 | 0,327 |
| [Weiter östlich](far.png) | 0,331 | 0,363 | 0,336 | 0,348 | 0,336 | 0,330 |

Beim besten Paar der ursprünglichen Nordvorlage liegt der Wert am vorhergesagten Ort C bei 0,199. Bei der stärksten gespiegelten Nordvorlage beträgt er 0,065. In beiden Fällen bleibt auch C unter der Schwelle.

Über alle Sektoren ergeben sich 226.632 auswertbare A/B-Varianten für das Original und 262.433 für die Spiegelung. Die 489.065 Varianten überlappen stark. Bildgrenzen und die Vorauswahl der Zentren lassen in jeder Richtung unterschiedlich viele Versuche zu. Die Spiegelung hatte im Nordsektor in allen drei Fenstern mehr Versuche. Der Vergleich der Höchstwerte ist deshalb rein beschreibend.

Alle Zahlen sind auf drei Nachkommastellen gerundet. Das Protokoll enthält für jedes ausgewählte Paar zusätzlich den separaten Kantenwert von C und denjenigen am alten Spiegelort von C. Die Überlagerung mit dem Streifen ist kein Suchkriterium. Eine schwache Übereinstimmung mit einem Grundriss gibt weder die Höhe noch den Ursprung einer Struktur an.

## Nachrechnen

Die Dateien mit je 823 × 512 Grauwerten bleiben unverändert. Für die Orientierung nutzen wir wie zuvor die lokale Breitenkorrektur jedes einzelnen Fensters. So entstehen Raster mit 766, 768 und 770 Spalten. Die getrennte [Linienprüfung](README.md) muss dagegen die Richtung über alle Bildgrenzen hinweg halten und verwendet deshalb eine gemeinsame Projektion. Die Koordinaten der gespiegelten Suche werden auf das ursprüngliche Bild zurückgerechnet.

Die Tests prüfen unter anderem eine künstliche Dreiergruppe und ihr Spiegelbild in allen drei Richtungen sowie die Behandlung fehlender Daten. Unter Python 3.12 mit NumPy 1.26.4, Pillow 11.3.0 und SciPy 1.15.3 im Hauptverzeichnis ausführen.

```sh
python -m unittest discover -s tests -p 'test_beta_giza.py' -v
OPENBLAS_NUM_THREADS=1 python -m tools.beta_giza | cmp - research/beta/giza.json
```
