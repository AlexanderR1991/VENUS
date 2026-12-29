# Zusatzprüfung B078-224 · Lage im Stereomosaik

Diese Frage entstand **nach** dem Öffnen der Detailbilder. In V078-228 und V078-230 liegt eine ähnliche helle Struktur im StereoLook-Mosaik anscheinend weiter links und tiefer. Die ursprüngliche Gegenprobe bleibt unverändert. Wir prüfen, wie viel davon sich durch eine gemeinsame Verschiebung der Umgebung erklären lässt. Die Auswahl der beiden Beispiele war sichtbar und ist damit explorativ.

Vor der Rechnung gelten für alle fünf Sichtmarken dieselben Regeln.

* Den gesamten 300 × 300 Pixel großen Ausschnitt aus der Schätzung ausklammern, einschließlich aller Such- und Filterränder. Kein Verschieben auf ein Maximum im Zieldetail.
* In jedem Fenster 128 × 128 Pixel große Blöcke mit Schrittweite 128 verwenden. Erster Mittelpunkt bei (160, 128). Vom Linksblick aus im Stereomosaik horizontal bis ±80 und vertikal bis ±40 Pixel suchen. Eine Differenz zweier Gauß-Glättungen mit σ 1,8 und 6 Pixeln unterdrückt kleinteilige Helligkeitsschwankungen und großflächige Trends. Nur vollständige Suchfelder berücksichtigen. Keine Auswahl nach Korrelationsstärke.
* Pro Achse den Median aller ermittelten Versätze auf ganze Pixel runden. Ab sechs Blöcken eine Vorhersage ausgeben. Als räumlich einheitlich gilt der Versatz hier, wenn mindestens zwei Drittel der Blöcke in beiden Achsen höchstens acht Pixel vom Median entfernt liegen. Das ist eine Arbeitsregel, keine kalibrierte Nachweisgrenze.
* An der ursprünglichen Markierung und an der vorhergesagten Position die lokale Korrelation mit dem gleichen 65 × 65 Pixel großen Ausschnitt des Linksbildes messen. Acht Kontrollen um die vorhergesagte Position um je 32 Pixel je verschobener Achse versetzen. Fehlende Werte bleiben offen. Nur bei vollständigem ursprünglichem und vorhergesagtem Wert einen Unterschied ausweisen.

Die Kontrollen überlappen sich. Lagefehler im Mosaik, Relief und Blickgeometrie können die Messung beeinflussen. Daraus folgen keine Höhen-, Bewegungs- oder Herkunftsaussagen. Die Messung ändert keine Farbe und ersetzt keinen Rechtsblick.
