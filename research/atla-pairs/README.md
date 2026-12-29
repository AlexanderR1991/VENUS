# Lauf 02 · Zwei kurze Querlinien aus Atla

**Ein blauer Prüfort bei Danu Montes.** In 5 von 19 Fenstern erreicht die Atla-Schablone die Arbeitsgrenze, ihre Spiegelung ebenfalls in 5. Die 24 Versatzschablonen erreichen sie in 1 bis 7 Fenstern, im Mittel in 4,67. Damit ist kein allgemeiner Überschuss des Atla-Musters erkennbar. An keiner der fünf ausgewählten Stellen bleibt der Wert bei Abtastung über die ganze Linienlänge über der Grenze.

## Wo nachsehen?

Im Planeten unter **Mustersuche → Querlinien** oder mit dem Zusatz `?kreuz=PAIR-PIA00249#kreuzungen` an der deutschen oder englischen Seitenadresse dieses Entwicklungsstands. Jeder Marker steht für das beste Paar eines Bildfensters. Die Linien im Bild zeigen die angelegte Schablone. Die Markierung lässt sich zum Vergleich mit dem Radarbild ausblenden.

| Ort | Farbe | Atla | Spiegel | Bester Versatz | Nachtest über volle Länge |
| --- | --- | ---: | ---: | ---: | ---: |
| Danu Montes | Blau | 12,762 | 10,027 | 11,589 | 3,977 |
| Eistla Regio | Grün | 14,860 | 16,165 | 14,712 | 7,238 |
| Alpha Regio · Ost | Grün | 14,199 | 15,234 | 17,559 | 9,529 |
| Maat Mons | Grün | 13,947 | 14,166 | 17,429 | 5,586 |
| Alpha Regio | Grün | 12,340 | 11,031 | 15,645 | 2,237 |

Alle Werte sind mittlere Kontrastdifferenzen in Graustufen. Der schwächste der vier Vergleiche zählt. Blau erfordert mindestens 12 und einen strikten Vorsprung vor allen 25 Kontrollen im selben Bild, Grün erreicht nur die Schwelle. Von den übrigen 14 Fenstern liegt keines vor allen Kontrollen. Sie sind grau. Die Regel für Weiß steht im [Prüfplan](plan.md). Für Lila oder Orange reicht dieser Test grundsätzlich nicht aus.

**Danu Montes** liegt bei etwa 59,7885° N und 325,2972° O im Raster PIA00249. Am gewählten Ort fällt der Wert bereits bei einem Pixel Verschiebung nach Norden auf 4,059, nach Osten auf 10,631, nach Süden auf 11,793 und nach Westen auf 9,348. Bei der Messung über die ganze Länge bleiben 3,977. Diese nachträglichen Prüfungen verändern weder Farbe noch Rang. Eine robuste Übereinstimmung ist hier offen. Ein zweiter Blick auf diese Stelle fehlt im Bildsatz.

**Sichtprüfung nach der Messung.** Im kontrastverstärkten Ausschnitt von 160 × 160 Pixeln ist ohne Hilfslinien oben ein Teil eines hellen Bogens zu sehen. Die untere Prüfstrecke kreuzt eine schräge helle Struktur. Zwei durchgehende, annähernd parallele Linien sind hier visuell nicht eindeutig erkennbar. Das ist eine mögliche Erklärung für den Abfall über die volle Länge.

**Gegenblick.** In Adivar und Maat Mons liegen auch Rechtsblicke vor. An der jeweils links gewählten Position ergibt das gleiche Verfahren rechts in beiden Fällen 0. Es wurde weder nachjustiert noch ein neuer Ort gesucht. Die Null bedeutet, dass mindestens ein Flankenvergleich keinen positiven Kontrast liefert.

## Was wurde geprüft?

Der [Prüfplan](plan.md) wurde vor der Auswertung separat gespeichert. Die [erste Suche](../crossings/README.md) verwendete die Bilder bereits für eine andere Frage. Dieses Ergebnis ist explorativ. Ein Blindversuch mit neuen Bildern steht aus.

1. Das manuell gewählte Paar aus PIA00201 bleibt Lernbeispiel. An seiner festgelegten Stelle beträgt der neue Wert 13,343. Atla selbst geht in keine Trefferzahl ein.
2. Auf das metrische Raster übertragen sind die Linien 2,692 und 1,644 km lang und liegen bei etwa 82° von Norden. Winkel, Abstand und Längen bleiben gleich. Nur die Position ändert sich.
3. Je Linie werden an 19 Stellen über die inneren 60 % drei Spuren quer gemittelt. Die Helligkeitsunterschiede zu den beiden Flanken im Abstand von fünf Pixeln werden separat bestimmt. Negative Ergebnisse werden auf null begrenzt. Die Arbeitsgrenze 12 ist eine Heuristik.
4. Über 19 Linksbilder stehen 11.281.119 Positionen mit lückenfreiem Umfeld von 145 × 145 Pixeln zur Verfügung. Original, Spiegel und alle 24 relativen Versätze der kurzen Linie suchen jeweils ihr eigenes Maximum über dieselben Positionen. Gleichstände zählen für die Kontrolle. Die Fenster überlappen teilweise und sind verschieden groß. Die Positionen sind keine unabhängigen Versuche.
5. Nach der Auswahl prüfen wir zusätzlich vier benachbarte Positionen und verteilen die 19 Messstellen einmal über die volle Länge. Diese Diagnosen waren kein Teil der Auswahlregel.

**Grenze des Spiegeltests.** Auf einem künstlichen Linienpaar liefert die Spiegelung am vorgegebenen Ort null. Bei freier Verschiebung kann sie dennoch die Grenze erreichen, indem lange und kurze Linie die Rollen tauschen. Der gemessene innere Abschnitt der langen Linie ist fast so lang wie die gesamte kurze Linie. Die Spiegelung ist also eine konkurrierende Schablone. Ihre Trefferzahl lässt sich nicht als Fehlalarmrate lesen. Der [Regressionstest](../../tests/test_atla_pairs.py) hält diesen Fall fest.

**Nächster Versuch.** Vor dem Öffnen weiterer Fenster eine Messung festlegen, die auch beide Linienenden prüft. Zuerst auf künstlichen Paaren zeigen, dass sie Länge und Spiegelung auseinanderhalten kann. Dann mit einem bisher ungesichteten Bildsatz testen.

## Nachrechnen

[Messwerte und Bildprüfsummen](results.json) · [Kartendaten](../../site/media/radar/atla-pairs.json) · [Auswertung](../../tools/atla_pairs.py) · [Python 3.11 und Abhängigkeiten](../../.github/workflows/validate.yml)

```sh
python -m unittest discover -s tests -p 'test_atla_pairs.py' -v
python -m tools.atla_pairs --check
```

Der Abgleich läuft offline auf den hinterlegten Bilddaten. `python -m tools.atla_pairs --write` erneuert beide JSON-Dateien. Die Kreuzungssuche und der bisherige Offline-Atlas bleiben unverändert.

KI-gestützte, explorative Auswertung von Magellan-Radardaten aus dem Projektbestand. Bildquellen und Aufbereitung siehe [erster Durchlauf](../crossings/README.md).
