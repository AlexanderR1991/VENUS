# Kann ein offener Bogen die Ringprobe bestehen?

[Lektion 044](../review/lessons/044-scale-010.json) · [Versuchsaufbau](B079-016-calibration.py) · [Einzelentscheidungen](B079-016-calibration.json)

## Vor der Rechnung festgelegt

Wir erwarten, dass ein geschlossener Kreis bei passender Größe besteht. Ein 60° breiter Ausfall könnte unentdeckt bleiben. Ein Halbkreis und eine gerade Helligkeitsstufe sollten scheitern.

Die künstlichen Bilder sind 161 × 161 Pixel groß. Auf einem Hintergrund mit Grauwert 100 liegen helle Bänder mit Grauwert 140. Ihre Radien betragen 7–12 oder 3,5–6 Pixel. Beim Oval ist die senkrechte Achse um ein Viertel kürzer. Wir lassen jeweils 0°, 60°, 90°, 120° oder 180° ab 17° im Uhrzeigersinn von Bildrechts frei. Hinzu kommen eine helle rechte Bildhälfte und ein leeres Feld.

Für jedes dieser 22 Bilder prüfen wir die Mitte sowie jeweils einen Pixel rechts, unten, links und oben. Zu jedem Bild kommen vier gleichverteilte ganzzahlige Rauschfelder von −8 bis +8 sowie dieselben Felder mit vierfacher Amplitude. Die fünf Zeilen im Beleg folgen der Reihenfolge der Mitten. Die neun Zeichen je Zeile stehen für das unveränderte Bild, vier schwächer und vier stärker verrauschte Varianten. Eine 1 bedeutet bestanden.

Für jede Kombination gelten [dieselben Regeln](B079-008-rims.py). Mindestens neun von zwölf Randsektoren müssen heller als Kern und Außenband sein, sowohl bei 0° als auch bei 15°. Der kleinere Zählwert muss alle acht um 48 Pixel je veränderter Achse versetzten Kontrollwerte übertreffen. Beide Schablonengrößen und beide Statistiken bleiben getrennt.

## Ein Halbkreis besteht durch Rauschen

Der große Halbkreis erreicht an seiner tatsächlichen Mitte mit dem Mittelwert **7 von 12** bei beiden Drehungen. Mit dem ersten schwachen Rauschfeld `8a` steigt er auf **9 von 12** bei beiden Drehungen. Die stärkste Kontrolle erreicht 8. Im leeren Teil des Bogens genügen bei 0° zwei kleine Helligkeitsunterschiede. Zwischen 90° und 120° liegt der Rand um 0,74 Grauwerte über dem Außenband, zwischen 120° und 150° um 0,17. Beide Mittelwerte übertreffen auch den Kern. Die Regel verlangt keinen Mindestkontrast.

**Ein positives Ergebnis lässt die Frage offen, ob sich der Saum schließt.** Schon bei einer 60° breiten Lücke besteht der Kreis genauso oft wie der vollständige Kreis.

| Form und Lücke | 7–12 Pixel, Mittelwert | 7–12 Pixel, Median | 3,5–6 Pixel, Mittelwert | 3,5–6 Pixel, Median |
| --- | ---: | ---: | ---: | ---: |
| Kreis 0° | 45 | 45 | 45 | 45 |
| Kreis 60° | 45 | 45 | 45 | 45 |
| Kreis 90° | 44 | 44 | 43 | 40 |
| Kreis 120° | 43 | 32 | 28 | 19 |
| Kreis 180° | 14 | 6 | 8 | 6 |
| Oval 0° | 45 | 40 | 43 | 31 |
| Oval 60° | 45 | 40 | 33 | 16 |
| Oval 90° | 44 | 37 | 32 | 12 |
| Oval 120° | 43 | 28 | 19 | 2 |
| Oval 180° | 13 | 4 | 5 | 2 |

Die Tabelle zählt je Zelle die bestandenen Varianten von 45 bei passender Größe. Die jeweils andere Schablone bestand bei keinem der 1.800 Vergleiche. Auch die gerade Stufe und das leere Feld bestanden keinen ihrer insgesamt 360 Vergleiche. Zusammen mit den 1.800 Prüfungen in der Tabelle sind das 3.960 Entscheidungen.

Die Varianten teilen Bilder und Rauschfelder. Die Zahlen erlauben keine Schätzung einer Fehlerrate für echte Radarbilder. Nur eine Orientierung der Lücke wurde geprüft. Als Nächstes an vorab festgelegten realen Stellen beide Größen getrennt ausweisen und die schwächsten Sektoren im Originalbild prüfen. Die Suchschwellen bleiben unverändert. Der Versuch verwendet keine Venusaufnahme und fügt 0 km² hinzu.

## Wiederholen

Im Projektstamm mit den Paketen aus `requirements-scan.txt` ausführen. Der Befehl vergleicht alle Entscheidungen mit dem gespeicherten Beleg.

```bash
PYTHONPATH=. python research/survey/B079-016-calibration.py
```
