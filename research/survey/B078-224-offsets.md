# Zusatzprüfung B078-224 · Lage im Stereomosaik

Diese Frage entstand **nach** dem Öffnen der Detailbilder. In V078-228 und V078-230 liegt eine ähnliche helle Struktur im StereoLook-Mosaik anscheinend weiter links und tiefer. Die ursprüngliche Gegenprobe bleibt unverändert. Wir prüfen, wie viel davon sich durch eine gemeinsame Verschiebung der Umgebung erklären lässt. Die Auswahl der beiden Beispiele war sichtbar und ist damit explorativ.

Vor der ersten Rechnung wurden für alle fünf Sichtmarken der parallelen Lektüre dieselben Regeln festgelegt. Sie werden unverändert auch auf die vier Marken aus dem inzwischen übernommenen Beitrag #39 angewendet.

* Den gesamten 300 × 300 Pixel großen Ausschnitt aus der Schätzung ausklammern, einschließlich aller Such- und Filterränder. Kein Verschieben auf ein Maximum im Zieldetail.
* In jedem Fenster 128 × 128 Pixel große Blöcke mit Schrittweite 128 verwenden. Erster Mittelpunkt bei (160, 128). Vom Linksblick aus im Stereomosaik horizontal bis ±80 und vertikal bis ±40 Pixel suchen. Eine Differenz zweier Gauß-Glättungen mit σ 1,8 und 6 Pixeln unterdrückt kleinteilige Helligkeitsschwankungen und großflächige Trends. Nur vollständige Suchfelder berücksichtigen. Keine Auswahl nach Korrelationsstärke.
* Pro Achse den Median aller ermittelten Versätze auf ganze Pixel runden. Ab sechs Blöcken eine Vorhersage ausgeben. Als räumlich einheitlich gilt der Versatz hier, wenn mindestens zwei Drittel der Blöcke in beiden Achsen höchstens acht Pixel vom Median entfernt liegen. Das ist eine Arbeitsregel, keine kalibrierte Nachweisgrenze.
* An der ursprünglichen Markierung und an der vorhergesagten Position die lokale Korrelation mit dem gleichen 65 × 65 Pixel großen Ausschnitt des Linksbildes messen. Acht Kontrollen um die vorhergesagte Position um je 32 Pixel je verschobener Achse versetzen. Fehlende Werte bleiben offen. Nur bei vollständigem ursprünglichem und vorhergesagtem Wert einen Unterschied ausweisen.

Die Kontrollen überlappen sich. Lagefehler im Mosaik, Relief und Blickgeometrie können die Messung beeinflussen. Daraus folgen keine Höhen-, Bewegungs- oder Herkunftsaussagen. Die Messung ändert keine Farbe und ersetzt keinen Rechtsblick.


## Ergänzung nach dem Abgleich beider Lektüren

Die beiden Zentren in V078-228 liegen einen Pixel auseinander. Für beide werden die Umgebungsblöcke neu bestimmt. Der Median wird zusätzlich nach Weglassen jeweils eines Blocks berechnet. Die Markierungen sind abhängig. Für die spätere Interpretation bleibt der erste Vergleich an den fünf Marken erhalten.

Für die Frage aus [Lektion 026](../review/lessons/026-crescent-228.json) vor dieser Zusatzrechnung vier Proben festlegen. Jede misst den mittleren Radarwert auf 7 × 7 Pixeln. Relativ zum Prüfpunkt liegen die beiden Enden bei (0, −13) und (0, +13), der linke Rand bei (−8, 0) und die dunkle Kerbe bei (+4, 0). Für jedes Ende und den Rand den Mittelwert der Kerbe abziehen. Als gemeinsames Maß den kleinsten der drei Kontraste verwenden. Nur wenn alle drei positiv sind, ist die erwartete Helligkeitsfolge vollständig.

Die vier Proben im Linksblick, im Stereobild ohne Verschiebung, am vorhergesagten Ort und an allen acht Kontrollen auswerten. Kein Nachjustieren der Punkte. Der Vergleich ist explorativ, weil beide Bilder bereits sichtbar waren. Ein schwacher oder umgekehrter Kontrast begrenzt die Aussage über die Form, auch bei besserer Korrelation im größeren Feld.
