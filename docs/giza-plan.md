# Gizeh im Radarbild · Prüfplan 01

**Frage.** Können zwei ungefähr quadratische Umrisse die Position und Größe eines dritten im gleichen Maßstab vorhersagen? Das Suchmuster stammt aus der Anordnung dreier Bauwerke. Die Messung betrifft ausschließlich Kontrast im Radarbild.

## Vor dem ersten Lauf festgelegt

- Grundlage ist [GIZA 07, Messbuch](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json), nach [Petrie 1883, §92](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=164). Wir rechnen mit den Achskomponenten. Die Abweichung zur gedruckten Diagonale bleibt [dokumentiert](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/massstaebe.md).
- A = Cheops, B = Chephren, C = Mykerinos. Die Seiten messen 9068,8, 8474,9 und 4153,6 Zoll. In Bildkoordinaten (rechts, unten) laufen die Schritte von A nach B um (−13165,8, 13931,6) und von B nach C um (−9450,2, 15170,4) Zoll. Wir modellieren alle drei Grundrisse als parallele Quadrate und erlauben eine gemeinsame Drehung und Skalierung.
- Sieben vollständige linke FMAP-Fenster aus dem [Atlas](../atlas/registered.json), näherungsweise quadratische Rasterzellen mit 75 m Abstand, keine Suche außerhalb. Keine Auswertung durch Lücken oder über den Bildrand. Die zwei vorhandenen Gegenblicke werden nur an den festen Positionen nachgemessen.
- Für A die Seiten 48, 64, 88, 120 und 160 Rasterzellen testen. 0 bis 80° in 10°-Schritten, pro Größe und Winkel bis zu zwölf lokale Maxima. Jede der vier Drehlagen des Quadrats liefert eine Richtung für B. B in einem 5 × 5 Gitter bis ±12 % der A-Seite pro Bildachse anpassen. Aus den zwei Mittelpunkten ergeben sich Größe, Drehung und Lage von C.
- Pro Gebiet **ein** bestes Paar anhand des schwächeren der beiden Kantenwerte festhalten. Nur Paare, bei denen C und sein Spiegelort an der Geraden AB vollständig prüfbar sind. Vor der Auswahl keine Bewertung der dritten Position. Gleiche Größe und Kantenorientierung am Spiegelort. Ohne Nachjustieren beide messen.
- Je Quadrat zählt die schwächste Seite. Für eine passende Anordnung müssen alle drei Werte mindestens 0,70 erreichen. Die Schwelle ist eine Arbeitshypothese. Spiegelergebnisse gleich behandeln und auch bei schwachen Paaren berichten. Kein p-Wert. Die sieben Orte sind ausgewählt, die Bilder schon in früheren Suchen verwendet. Ein Volltreffer müsste auf neuen Daten und gegen natürliche Erklärungen geprüft werden.
- Funktionsprobe mit hellen und dunklen künstlichen Quadraten auf den sieben Originalhintergründen, außerdem mit A und B allein. Für diese Kopien dasselbe Suchverfahren verwenden. Künstliche Kontrastflächen sind kein physikalisches Radarmodell.

Die Form in Originalgröße ist zu klein. Cheops belegt etwa drei, Mykerinos etwa 1,4 Rasterzellen. Der Test betrifft stark vergrößerte Ähnlichkeiten im Bild. Aus Radarhelligkeit folgen weder Höhe noch Alter noch Herkunft. Siehe [Grenzen der Bilddeutung](pruefung.md) und [NASA zu natürlichen rechten Winkeln in Ovda Regio](https://science.nasa.gov/photojournal/venus-ovda-regio-2/).

## Ergänzung nach dem ersten Lauf · getrennte Auswertung

[Im ersten Lauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52387630193) wurden nur drei von sieben vollständigen künstlichen Dreiergruppen wiedergefunden. Schon kleine Lagefehler bei A und B verschieben die Vorhersage für C. In einem Fall wurden A und B vertauscht. Der erste Lauf bleibt unter `result` und `coarse` reproduzierbar.

Der zusätzliche Versuch `refined` passt nur die beiden großen Mittelpunkte an. Ausgehend vom ausgewählten Paar werden beide Reihenfolgen an den Kanten von A und B geprüft. C und der Spiegelpunkt folgen weiterhin ausschließlich aus diesen Mittelpunkten. Keine Änderung der Schwelle. Wir wiederholen die ursprünglichen Kontrollen und testen sieben weitere Geometrien mit festen Zufallsfolgen 632411 bis 632417, jeweils mit 85 und 40 Graustufen Änderung sowie ohne C bei 85. Die Hintergründe bleiben gleich. Die zweite Auswertung der Venusbilder ist explorativ.

## Ergänzung nach dem zweiten Lauf · Größen zwischen den Stufen

Die [erste Verfeinerung](https://github.com/AlexanderR1991/VENUS/actions/runs/52387904865) fand 7/7 ursprüngliche und 3/7 neue Testgruppen bei 85 Graustufen wieder. Die Größenabstände der ursprünglichen Suche lassen Lücken. Wir ergänzen die Seiten 55, 75, 103 und 139. Zwei beobachtete lokale Maxima dürfen ein zusätzliches Startpaar bilden, wenn Richtung und Größe zusammenpassen. Die Präzisierung verwendet das ursprüngliche und das stärkste zusätzliche Startpaar. Die schwächere der beiden großen Konturen entscheidet, welches verfeinerte Paar als einzige weitere Vorhersage je Gebiet gemessen wird.

Dieser dritte Stand führt die ursprüngliche Suche unverändert mit. Die zusätzlichen Paarprüfungen stehen unter `extra_pairs`, die endgültige zweite Vorhersage unter `refined`. Sieben weitere Anordnungen der Zufallsfolgen 903179 bis 903185 mit und ohne C prüfen den erweiterten Suchlauf bei 85 Graustufen. Alle sieben Hintergründe waren bekannt. Die zusätzlichen Geometrien wurden erst für diesen Stand erzeugt.
