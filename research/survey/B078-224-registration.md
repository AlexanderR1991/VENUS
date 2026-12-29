# V078-228 · Sagt die Umgebung die Lage der Sichel voraus?

**Die Umgebung sagt einen Versatz von 42 Pixeln nach links und 14 Pixeln nach unten voraus.** An diesem Ort sind im Stereomosaik beide Enden des hellen Bogens und sein linker Rand heller als die Kerbe. Der schwächste dieser drei Kontraste übertrifft alle acht Kontrollwerte. Damit lässt sich die Ähnlichkeit der beiden Bilder besser beschreiben. Die Herkunft der Sichel bleibt offen.

![V078-228 im Linksblick und im Stereomosaik ohne Verschiebung der Ausschnitte](../../site/media/radar/B078-224-228.svg)

[Im Atlas ansehen](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A1af7378d&view=1&layers=visual&centre=41.407389,151.673687#radar) · [Erste Auswertung](B078-224.md) · [Frage aus Lektion 026](../review/lessons/026-crescent-228.json) · [Messplan](B078-224-offsets.md) · [Alle Messwerte](B078-224-offsets.json)

**So liest man das Bild.** Links liegt die Sichel oberhalb eines breiten Saums. Rechts zeigt StereoLook dieselbe Kartenfläche. Beide Hälften sind 22,5 km breit. Die Prüfposition liegt links bei (150, 71). Im rechten Teilbild liegt der vorhergesagte Ort bei (108, 85), jeweils ab null von links oben gezählt. Im Atlas blendet **Versatz anzeigen** die Kreise ein. Die Bildgrenzen bleiben fest. Der reguläre Rechtsblick fehlt.

## Erst die Umgebung, dann das Detail

Für den Vergleich bleiben die gesamten 300 × 300 Pixel des Zielausschnitts einschließlich Such- und Filterrand von der Schätzung ausgeschlossen. Im übrigen Fenster liefern 26 Blöcke einen brauchbaren Vergleich. Bei 25 davon weicht der Versatz um höchstens acht Pixel je Achse vom Median ab. Auch nach Weglassen jedes einzelnen Blocks bleibt der Median in allen 26 Wiederholungen gleich.

Zwei getrennte Bildlektüren wählten die Sichel auf einen Pixel genau. Wir prüfen beide Markierungen mit denselben Regeln. Die Lektüren greifen auf dieselben Radardaten zu. Die zweite Markierung prüft die Empfindlichkeit gegenüber der Wahl des Mittelpunkts.

| Lektüre | Mittelpunkt im Fenster | Korrelation am festen Ort | An der Vorhersage | Größter Betrag der acht Kontrollen |
| --- | --- | ---: | ---: | ---: |
| [Im Atlas registriert](../review/runs/visual/B078-224-eb38a0bf35b6cd13.json) | (1273, 71) | −0,10534 | **+0,24827** | 0,15957 |
| [Parallel festgehalten](B078-224-second.json) | (1274, 71) | −0,09393 | **+0,26365** | 0,17344 |

Die Korrelation vergleicht ein Feld von 65 × 65 Pixeln. Die acht Kontrollen verschieben das vorhergesagte Zentrum um 32 Pixel je veränderter Achse. Mehrere Ausschnitte überlappen sich. Dieser Versuch erlaubt keine Aussage zur statistischen Seltenheit der Form.

## Was bleibt von den beiden Enden und der Kerbe?

Vier kleine Felder zu je 7 × 7 Pixeln prüfen eine konkrete Eigenschaft des Bogens. In jeder Spalte steht die mittlere Radarhelligkeit der genannten Stelle abzüglich der Helligkeit in der Kerbe. Positive Werte bedeuten heller. Die schwächste der drei Differenzen entscheidet, ob alle drei Merkmale zusammenpassen.

| Registrierter Punkt | Oberes Ende | Unteres Ende | Linker Rand | Kleinste Differenz |
| --- | ---: | ---: | ---: | ---: |
| Linksblick | 20,0475 | 21,8034 | 41,9982 | 20,0475 |
| Stereo am festen Ort | 0,3594 | 1,3980 | 3,6735 | 0,3594 |
| Stereo an der Vorhersage | 12,4142 | 24,5266 | 18,8943 | **12,4142** |

Alle Werte in digitalen Grauwertstufen (DN) vor der Kontrastanpassung der Bildtafel. Der höchste Mindestkontrast der acht Kontrollen beträgt **0,0541 DN**. Für die parallele Markierung ergibt sich ein Mindestkontrast von **9,8473 DN** bei höchstens **−0,1231 DN** in den Kontrollen. Die Idee für den Test entstand erst beim Betrachten der Bilder. Radarhelligkeit hängt auch von Hangneigung, Blickgeometrie und Rauheit ab. Die Rechnung ist keine Höhen- oder Bewegungsmessung. Die Prüfpriorität der Sichel bleibt **weiß**.

## Wo scheitert der Vergleich?

| Fenster | Vollständige Umgebungsblöcke | Ergebnis |
| --- | ---: | --- |
| V078-224 | 7 | Die Umgebung liefert (−42, +5). Die Stereo-Lücke umfasst beide Prüfpositionen. |
| V078-225 | 4 | Nur in der parallelen Lektüre markiert. Zu wenige Blöcke und keine Daten am Prüfpunkt. |
| V078-228 | 26 | Einziger vollständiger Vergleich. |
| V078-230 | 4 | Zwei unterschiedliche Stellen im hellen Bündel. Für beide fehlen zwei Blöcke bis zur Mindestzahl sechs. |
| V078-231 | 0 | Kein auswertbarer Ausschnitt im Stereomosaik. |

In [V078-230](../../site/media/radar/B078-224-230.svg) liegt die registrierte Markierung bei (1329, 94), die parallele bei (1249, 177). Die festen Korrelationen von +0,13503 und −0,15746 beziehen sich auf unterschiedliche Stellen. Der Versatz aus V078-228 wurde hier nicht übernommen.

![V078-225, kurzer heller Strich und fehlender regulärer Rechtsblick](B078-224-second-225.svg)

**V078-225 · 41,203573° N, 146,922435° O.** Beide Lektüren nennen den kurzen Strich im hellen Querzug. Die registrierte Lektüre beschreibt ihn als Teil des Bandes. Die parallele markiert eine mögliche Stufe. Die schwarze Hälfte zeigt die Datenlücke im Rechtsblick. Zwei überlagerte Rücken könnten den Eindruck erklären. Für eine weitere Prüfung den Versatz am hellen Saum messen und mit der schwächeren Linie darunter vergleichen. Der Unterschied der Lektüren ist hier dokumentiert. Die versiegelte Erstbewertung im Atlas bleibt erhalten.

## Daten und Wiederholung

[Magellan FMAP Left und StereoLook](../../atlas/sources.json) · [Stereostreifen und Prüfsumme](B078-224-stereo.json) · [Berechnung](B078-224-offsets.py) · [Lektion 027](../review/lessons/027-stereo-228.json)

Die Grundmessung, der numerische Nachtest, die Naht- und Referenzprüfungen sowie die festen Stereoproben beider Durchläufe stimmen dateigenau überein. Das Paket zählt einmal. Die Zusatzprüfung ergänzt **0 km²**, keine zweite Serie von Atlaspunkten und keine neue Schwelle. Alle vier registrierten und fünf parallelen Markierungen bleiben im [Messbeleg](B078-224-offsets.json) getrennt.

Im Projektstamm mit Python 3.11 oder 3.12 und `requirements-scan.txt` ausführen. Die ersten Befehle stellen die Quelldaten wieder her. Die Zusatzprüfung vergleicht die Prüfsummen aller neun Detailpaare und wiederholt die Messung.

```bash
python -m tools.visual_review replay --id B078-224 --download
python -m tools.survey_stereo B078-224 --download
PYTHONPATH=. python research/survey/B078-224-offsets.py
python -m unittest discover -s tests -p 'test_pyramids_stereo_offsets.py'
python -m tools.survey check
```
