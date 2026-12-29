# Lada Nord · Prüfplan vor dem Bildabruf

Grundlage ist [die zweistufige Suche](../layers/README.md) in `325bab7` und das [Kandidatenprotokoll](../../docs/pruefung.md). Fragestellung für diesen Lauf ist, ob eine Form auf neuen FMAP-Flächen in der zweiten Blickrichtung am selben Ort alle Bedingungen erneut erfüllt.

## Auswahl ohne Bildsichtung

- Ein Streifen nördlich der Lada-Serie aus Lauf #15. Im globalen 75-m-Raster beginnt er bei Spalte 263658 und Zeile 188689, nullbasiert. 16 unmittelbar anschließende Fenster von West nach Ost, je 2403 × 768 Rohzellen. Zum alten Streifen bleiben 256 Zeilen frei. Kein Ersatz bei Datenlücken.
- Je zwei benachbarte Fenster bilden ein Paar. Die ungeraden Nummern LN01 bis LN15 sind Suchflächen, die geraden LN02 bis LN16 gleich große räumliche Kontrollen. Beide werden vollständig identisch ausgewertet. Das ist ein räumlicher Vergleich, keine Zufallsstichprobe.
- Die Quellrechtecke überschneiden sich mit keinem der 28 FMAP-Fenster aus dem bisherigen [Lauf](../layers/run.json). Zusätzlich wurden die verzeichneten Rechtecke aus Wasser-, Motiv- und Ost-West-Suche abgeglichen. Nicht georeferenzierte Bildprodukte können dasselbe Gelände enthalten.
- Zwei bereits vorhandene Rechtsbilder von Adivar und Maat Mons werden als getrennte Vergleichsserie über das gesamte Feld durchsucht, jeweils mit Linksblick zur Nachprüfung. Diese bekannten Orte zählen in keine der 16 Flächen. Bei fehlendem Netzwerk bleiben alle nicht geprüften Flächen ausdrücklich offen.

## Auswertung

1. [USGS-FMAP-Quellen](../../atlas/sources.json) mit festem ETag, Dateikopf und vollständigen Zeilenabschnitten prüfen. SHA-256 der ursprünglichen Zellwerte je Blick und Fenster dokumentieren. Geografische Breite wie in #15 korrigieren. Keine ergänzten Messwerte. Fehlstellen und Ränder gemäß den jeweiligen Prüfradien sperren. Zusätzlich in jeder Ansicht mögliche gerade Mosaiknähte ausschließen. Bei einem Sprung von mindestens 12 Graustufen in den Medianen unmittelbar benachbarter 8 Pixel breiter Bänder in mindestens zwei Dritteln der gültigen 64er-Abschnitte einer Zeile oder Spalte und gleichbleibendem Vorzeichen beidseits vier Zellen sperren. Mindestens sechs gültige Abschnitte mit je 90 % gültigen Wertepaaren. Diese Heuristik erfasst nicht alle Artefakte.
2. Auf der neuen Serie im Linksblick zuerst Pyramiden mit 20–160 Pixeln Seitenlänge prüfen. Kontur und gerichtete Innenflächen liefern Vorschläge. Vier Flächen, schwächste Außenkante, schwächste Diagonale und kleinster benachbarter Flächenkontrast geteilt durch 20 müssen jeweils mindestens 0,65 erreichen.
3. Danach rechtwinklige Gitter mit je drei gleichmäßig verteilten Linien und 32–160 Pixeln Ausdehnung pro Achse. Alle zwölf Halbsegmente benötigen je mindestens 9 von 13 Stützpunkten mit fünf Graustufen Kontrast zu beiden Seiten und mindestens 11,7 Graustufen im schwächsten Mittel. Schwelle und Rangfolge bleiben unverändert.
4. Alle Treffer und den stärksten verworfenen Vorschlag jeder Stufe pro Fenster an derselben Stelle, Größe und Orientierung im anderen Blick prüfen. Fehlender Wert bleibt offen. Verworfene Maxima sind ausschließlich Diagnosen. Getrennt nach Gruppe alle Versuche, Masken, Treffer und Wiederholungen zählen. Keine Farbauwertung für verworfene Formen. Keine Ableitung von Höhe, Alter oder Ursprung aus der Helligkeit.
5. Als Empfindlichkeitskontrolle auf Kopien der 16 neuen primären Hintergründe je zwölf künstliche Pyramiden mit 20 und 40 Graustufen einsetzen. Die Zufallsfolge ist 30261200 plus Fensternummer und für beide Kontraste gleich. Nur vollständig prüfbare Stellen in die Wiederfindungsquote aufnehmen, Ausfälle angeben. Toleranzen und eindeutige Zuordnung aus [pyramid_recovery.py](../../tools/pyramid_recovery.py) übernehmen.

Die beiden neuesten [Atla-Prüflinien](https://github.com/AlexanderR1991/VENUS/pull/14) gehören zu einer anderen Hypothese. Dieser Lauf ändert weder deren Bewertung noch die Regeln von #15.

## Ergänzung nach dem ersten Lauf

Während der Auswertung wurde [#16](https://github.com/AlexanderR1991/VENUS/pull/16) in `main` übernommen. Der erste Lauf und die oben genannten Auswahlregeln bleiben in [run.json](run.json) erhalten. Für die zusätzliche Prüfung nach #16 stehen die Ergebnisse des ersten Laufs bereits fest. LN04 wurde im Linksblick ausgewählt.

1. Alle 16 neuen Quellenpaare erneut mit identischer Nahtmaske verwenden. Im Linksblick alle auswertbaren Vorschläge vor der Schwelle im Rechtsblick prüfen. Zusätzlich im Rechtsblick neu suchen und alle seine prüfbaren Vorschläge im Linksblick messen. Bei fehlenden Werten in einer Ansicht ist kein gemeinsamer Wert möglich. Die ersten 16 Linksbilder hierbei nicht zweimal zur Gesamtzahl addieren.
2. Für beide Richtungen wird der jeweils kleinere Formwert verwendet. Schwelle 0,65. Die Gitterprüfung bleibt nachgeordnet. Nicht erfasste Flächen zählen nicht als Negativbefund.
3. Diagnose für LN04 mit 25 Ortsvarianten bei unveränderter Größe und Richtung entsprechend T13. Dazu getrennt die bereits nachgerechneten Einzeländerungen um einen Grad oder eine Rasterzelle Seitenlänge. Keine nachträgliche Optimierung des Hauptwerts.
4. Eine dritte Prüfung ist nur möglich, falls die Originalzellen im Stereomosaik liegen. Der Versatz zum Ursprung dieses Mosaiks ist wie in [T13](../../tools/pyramid_t13.py) zu berücksichtigen.
