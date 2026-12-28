# Gerade Linien auf der Venus

**45 markierte Abschnitte in zehn von elf Radarbildern.** Die längsten reichen über 10,8 km. Besonders gut sieht man eine helle Linie am oberen Rand des [Fensters südöstlich von Beta Regio](https://alexanderr1991.github.io/VENUS/?bild=PIA00205#radar). Die beiden Markierungen dort folgen verschiedenen Teilen desselben Streifens. Bei [Jeanne](https://alexanderr1991.github.io/VENUS/?bild=PIA00472#radar) liegen kurze Geraden am gekrümmten Kraterrand. Eine gerade Teilstrecke allein verrät wenig über die Form des Ganzen.

[Markierungen](../../site/media/radar/lines.json) · [Gewichte und Prüfprotokoll](model.json) · [Programm](../../tools/radar_lines.py) · [Tests](../../tests/test_radar_lines.py)

## Was das Modell gelernt hat

Eine logistische Regression bewertet, ob sich ein schmaler heller oder dunkler Streifen gleichmäßig über ein vorgegebenes Teilstück erstreckt. Die Eingaben stammen aus dem [FMAP-Linksblick von Magellan](https://pds.nasa.gov/ds-view/pds/viewDataset.jsp?dsid=MGN-V-RDRS-5-DIM-V1.0). Das Programm prüft zuerst die Rohwerte der PNG-Dateien und mittelt die Spalten entsprechend der mittleren geografischen Breite. Die Karte hat lokal rund 75 m Rasterweite. Die [physikalische Radarauflösung](https://ntrs.nasa.gov/citations/19910048870) ist gröber.

An 48 Positionen längs der Linie entnimmt das Programm je 13 Werte quer dazu. Die Profile werden leicht geglättet. Das Vorzeichen des mittleren Kontrasts entscheidet, ob ein heller oder dunkler Streifen geprüft wird. Sieben Merkmale beschreiben ihn.

- Mittlerer Kontrast der Mitte gegen beide äußeren Flanken.
- Gleichmäßigkeit des Kontrasts, gemessen am Verhältnis des Mittelwerts zum stabilisierten quadratischen Mittel.
- Anteil der Positionen mit mehr als acht Graustufen Kontrast.
- Schwächster Mittelwert von acht aufeinanderfolgenden Blöcken.
- Mittlerer Kontrast gegen die schwächere der beiden Flanken.
- Anteil der Positionen, an denen die Mitte bis auf zwei Graustufen mindestens so deutlich wie die beiden Nachbarwerte in zwei Pixeln Abstand ist.
- Mittlerer Kontrast zwischen Mitte und diesen beiden Nachbarwerten.

Für das Training wurden diese Merkmale ausschließlich anhand der sieben [Atlasgebiete](../../atlas/registered.json) standardisiert. Auf 2.688 Beispielen wurden die Gewichte mit L2-Regularisierung von 0,02 und BFGS bestimmt. Beide Ovda-Fenster, das Gebiet südöstlich von Beta Regio und Atla blieben beim Anpassen der Gewichte ausgeschlossen. Die [vier Prüffenster](../compass/windows.json) lagen in derselben Gruppe, damit die beiden nahen Ovda-Gebiete zusammenbleiben.

## Zwei verschiedene Prüfungen

**1. Das Modell kennt die zu prüfende Position.** In jedem Fenster wurden an 384 zufälligen Positionen echte Radarprofile entnommen. In die Hälfte kamen gerade Streifen mit einem Spitzenkontrast von 22 bis 78 Graustufen vor örtlicher Schwankung und Begrenzung auf den Wertebereich. Breite, Neigung, Vorzeichen und Hintergrund wechseln. Die übrigen Beispiele enthalten unveränderten Hintergrund, unterbrochene, seitlich versetzte oder gebogene Linien, einzelne Flecken oder einseitige Helligkeitssprünge.

| Prüfgebiet | Gerade erkannt von 192 | Verwechslungen von 192 |
| --- | ---: | ---: |
| Ovda · Nordrand | 186 | 4 |
| Ovda · Inneres | 159 | 3 |
| Südöstlich von Beta Regio | 187 | 1 |
| Atla Regio | 178 | 2 |
| **Gesamt** | **710 von 768** | **10 von 768** |

Bei der Schwelle 0,70 wurden 92,4 % der eingesetzten Geraden wiedererkannt. Von 720 positiven Bewertungen waren 710 richtig (98,6 %). Alle zehn Verwechslungen betrafen unterbrochene Linien. Erkannt wurden 391 von 423 hellen und 319 von 345 dunklen Streifen. Bei der Entwicklung wurden erste Bildausgaben gesichtet und Kontrastbereich und Schwelle angepasst. Die Tabelle verwendet daraufhin neu gezogene Prüfbeispiele. Eine unabhängige Blindstudie mit unbekannten Szenen steht noch aus.

**2. Die Suche muss den Ort selbst finden.** In Kopien der vier vollständigen Prüfbilder wurden jeweils eine helle und eine dunkle 10,8-km-Linie mit 85 Graustufen Spitzenkontrast eingesetzt. Beide Orte und Richtungen waren in allen vier Kopien gleich. Der Suchlauf erhielt keine Ortsangabe. Für einen Wiederfund musste ein markiertes Stück mindestens 72 Pixel lang sein, den eingesetzten Mittelpunkt in Längsrichtung einschließen und höchstens drei Pixel seitlich und drei Grad in der Richtung abweichen. Die Suche fand alle acht Einsätze. An denselben Stellen erfüllte zuvor keine Markierung die Kriterien.

Beide Versuche nutzen idealisierte Signale. Sie bilden die Radarstreuung eines wirklichen Geländerückens nur unzureichend ab. Es fehlen unabhängig kartierte Referenzlinien für die Venus. Die Trefferquote für echte Geländeformen und die Fehlerrate der angezeigten Markierungen bleiben unbekannt.

## Wie die Markierungen entstehen

Die Suche prüft Richtungen in 3°-Schritten und feste Längen von 4,5, 7,2, 10,8 und 14,4 km. Ein geglättetes Differenzbild liefert je Richtung und Länge bis zu sechs Vorschläge. Der zweite Durchgang prüft zusätzlich jeweils einen Grad nach beiden Seiten und seitliche Verschiebungen von ±1,5 Pixeln. Für eine Markierung braucht es mindestens 0,70 Modellwert, 22 Graustufen mittleren Kontrast, 80 % unterstützende Positionen und vier Graustufen Kontrast im schwächsten Block.

Bei der Auswahl erhalten längere Stücke Vorrang über den Faktor 1 + Länge in Pixeln / 320. Nahe Duplikate werden entfernt, höchstens sieben Abschnitte je Fenster bleiben. Die Ausgabe ist nach dem unveränderten Modellwert sortiert. Dieser Wert dient dem Vergleich. Er beziffert weder die Wahrscheinlichkeit eines Fundes noch dessen Ursprung.

| Gebiet | Abschnitte | Gebiet | Abschnitte |
| --- | ---: | --- | ---: |
| Maxwell Montes | 7 | Danu Montes | 7 |
| Eistla Regio | 2 | Jeanne | 3 |
| Adivar | 0 | Maat Mons | 1 |
| Alpha Regio | 7 | Ovda · Nordrand | 2 |
| Ovda · Inneres | 7 | Südöstlich von Beta Regio | 2 |
| Atla Regio | 7 | | |

41 der 45 Abschnitte haben die kürzeste geprüfte Länge. Grenzen des Bildes, Radarverzerrungen, Mosaiknähte und die Vorauswahl beeinflussen das Ergebnis. Mehrere Abschnitte können zur selben geologischen Struktur gehören. Eine fehlende Markierung wie bei Adivar lässt offen, welche schwächeren oder kürzeren Linien dort vorkommen.

Die Koordinaten `x1`, `y1`, `x2` und `y2` sind Anteile der Breite und Höhe des zugehörigen **Original-PNGs** ab der linken oberen Bildkante. Die Spaltenmittelung erhält diese relativen Grenzen. `km` und `deg` beziehen sich auf das lokal entzerrte Raster. Der Winkel zählt von Norden im Uhrzeigersinn modulo 180°. Die Endpunkte begrenzen den geprüften Abschnitt. Das Gelände kann beidseits weiterlaufen.

## Nachrechnen

Im Stammverzeichnis des Repositorys mit Python 3.12 ausführen. Die Daten sind lokal enthalten. Der erste Befehl installiert die Pakete. Die Prüfung trainiert das Modell neu und vergleicht Gewichte, Auswertungen und alle Markierungen.

```bash
python -m pip install numpy==1.26.4 scipy==1.15.3 Pillow==11.3.0
python -m unittest discover -s tests -p 'test_radar_lines.py' -v
OPENBLAS_NUM_THREADS=1 python -m tools.radar_lines --check
```

Zum bewussten Neuschreiben der beiden JSON-Dateien dient `python -m tools.radar_lines --write`. Die Zufallsstarts ergeben sich aus 260129 für das Training und 260130 für die Prüfbeispiele, jeweils plus Zahl der PIA-Kennung. Originalbilder bleiben unverändert.
