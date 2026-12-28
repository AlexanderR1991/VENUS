# Wie oft übersieht das Modell eine Lücke?

Vor der Auswertung der drei neuen Fenster wurde lokal festgelegt, dass die sieben ursprünglichen Trainingsgebiete unverändert bleiben. Die Versuchsvariante gewichtet unterbrochene Streifen vierfach. Bei beiden Modellen gilt dieselbe Schwelle von 0,70. Die veröffentlichten Markierungen stammen unabhängig vom Vergleich aus dem bisherigen Modell. Die drei Nachbarbilder gehen in kein Training ein.

## Der freie Suchlauf

[Im Nordfenster](https://alexanderr1991.github.io/VENUS/?bild=BETA-N#radar) folgt eine **14,4 km lange Markierung mit 120°** dem hellen Streifen unten links. Sie beginnt bei 15,5 % der Bildbreite und 70,2 % der Bildhöhe, gemessen von links oben. Die Markierung endet bei 37,2 % und 88,9 %. Der Modellwert beträgt 0,899. Er beschreibt die Ähnlichkeit zum erlernten Kontrastprofil. Die Messung erreicht die größte der vier angebotenen Längen. Wie weit der Streifen insgesamt reicht, bleibt offen.

Die Suche bekam für die drei vollständigen FMAP-Fenster keine Lage und keine Richtung vorgegeben. Im Osten und Südosten erreichte kein Abschnitt alle Kriterien. Auch dort können schwache, unregelmäßige oder gekrümmte Strukturen liegen. Im [Ausgangsbild](https://alexanderr1991.github.io/VENUS/?bild=PIA00205#radar) maß die längere Markierung 113°. Ob eine Verlängerung durch die Nachbarfenster läuft, untersucht die [gesonderte Richtungsprobe](README.md).

[Neue Markierungen](../../site/media/radar/beta-lines.json) · [Unverändertes Ausgangsmodell](../lines/model.json) · [Kontrollmessungen und neue Gewichte](validation.json) · [Programm](../../tools/beta_lines.py) · [Tests](../../tests/test_beta_lines.py)

## Vier Verwechslungen weniger, 18 zusätzliche Geraden übersehen

Bei der [ersten Prüfung](../lines/) verwechselte das Modell ausschließlich unterbrochene Streifen mit durchgehenden Linien. Wir haben dieselben 2.688 Trainingsprofile aus sieben Regionen erneut verwendet und die 224 unterbrochenen Streifen jeweils viermal einbezogen. Damit ändern sich die Normierung und die Gewichte der logistischen Regression. Die Variante hat insgesamt 3.360 gewichtete Beispiele. Die vier alten Prüfbilder bleiben ebenso wie die drei neuen Fenster aus der Anpassung ausgeschlossen.

Bei der folgenden Prüfung ist die Position der künstlichen Signale vorgegeben. Für beide Modelle sind Hintergrund, Zusatzsignal und Prüfort jeweils identisch. Pro Fenster gibt es 192 künstliche Geraden und 192 Gegenbeispiele. Letztere sind gleichmäßig auf sechs Arten verteilt, darunter 32 unterbrochene Streifen.

| Hintergrund | Geraden erkannt · bisher | Geraden erkannt · Variante | Fehlmeldungen · bisher | Fehlmeldungen · Variante |
| --- | ---: | ---: | ---: | ---: |
| Nord | 187 | 180 | 1 | 0 |
| Ost | 189 | 183 | 2 | 0 |
| Südost | 192 | 187 | 1 | 0 |
| **Gesamt** | **568 / 576** | **550 / 576** | **4 / 576** | **0 / 576** |

Das bisherige Modell nahm vier von 96 unterbrochenen Linien an. Die Variante lehnte alle 96 ab. Bei durchgehenden Geraden sank die Zahl der Treffer um fünf helle und 13 dunkle Streifen. Bei gleicher Gewichtung beider Fehlerarten fällt die Bilanz der Variante schlechter aus.

Die Prüffenster liegen nahe beieinander und wurden gezielt neben einem bekannten Streifen gewählt. Die künstlichen Profile können sich überschneiden. Weder die Zahl der Fehlmeldungen beim Durchsuchen der gesamten Bildfläche noch die Trefferquote für echte Geländeformen lassen sich daraus schätzen.

## Nachrechnen

Im Hauptverzeichnis mit Python 3.12, NumPy 1.26.4, SciPy 1.15.3 und Pillow 11.3.0 ausführen.

```sh
OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p 'test_beta_lines.py' -v
OPENBLAS_NUM_THREADS=1 python -m tools.beta_lines --check
```

Der zweite Befehl vergleicht Gewichte, Auswertungen und Markierungen mit den gespeicherten Werten. Die Zufallsstarts für Nord, Ost und Südost sind 350131, 350132 und 350133. Die Signale erzeugt dieselbe Funktion wie beim ersten Versuch. Die Kennungen BETA-N, BETA-E und BETA-SE bezeichnen lokale Ausschnitte des Magellan-Mosaiks. Mit `--write` werden ausschließlich die beiden neuen Ergebnisdateien geschrieben.
