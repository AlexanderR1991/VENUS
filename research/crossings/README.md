# Wo kreuzen sich die Linien?

[Auf dem Globus](https://alexanderr1991.github.io/VENUS/?kreuz=PIA00147-B3-external#kreuzungen) · [Zwei kurze Querlinien in Atla](https://alexanderr1991.github.io/VENUS/?kreuz=ATLA-2#kreuzungen) · [Messwerte](run.json) · [Kartenpunkte](../../site/media/radar/crossings.json)

**Keine der 20 geprüften Stellen erreicht auf allen vier Armen die Schwelle von 12 Graustufen.** Die Karte zeigt das jeweils stärkste Ergebnis, auch wenn es die Prüfung verfehlt. Bei geringem Kontrast übersieht der Test selbst bekannte, künstlich eingesetzte Kreuzungen.

| Prüfstelle | Ergebnis | Einordnung |
| --- | --- | --- |
| [Alpha Regio · Süd](https://alexanderr1991.github.io/VENUS/?kreuz=PIA00147-B3-external#kreuzungen) · 25,34347° S, 4,31445° O | 7,00 Graustufen bei 78°. Stärkster Versatz 6,75. | Weiß. Ein kleiner Vorsprung in einem von 20 Fenstern reicht für eine offene Frage. |
| [Alpha Regio · West](https://alexanderr1991.github.io/VENUS/?kreuz=PIA00147-B3-W#kreuzungen) · 24,88684° S, 2,82094° O | Mit 7,25 der höchste Rohwert. Fünf der 24 Versätze erreichen mindestens denselben Wert. | Grau. Der Kontrast allein wäre irreführend. |
| [Adivar](https://alexanderr1991.github.io/VENUS/?kreuz=PIA00083#kreuzungen) und [Maat Mons](https://alexanderr1991.github.io/VENUS/?kreuz=PIA00106#kreuzungen) | Im Linksblick 4,75 und 3,75. Im Gegenblick jeweils 0 für dasselbe Achsenpaar. | Grau. Keine durchgehende Unterstützung am gewählten Ort. Blickwinkel und Lageabweichungen können das Ergebnis verändern. |

## Das grüne Lernbeispiel

Bei **8,97711° S, 199,09340° O** in [Atla Regio](../../site/media/radar/PIA00201.png) sind zwei kurze, annähernd parallele Querlinien sichtbar. Blende die Markierungen aus, prüfe die hellen Streifen und schalte von der Detailansicht zum ganzen Fenster. Ein geschlossener Umriss ist nicht belegt.

| Manuell gewählte Linie | Originalpixel von links oben, ab 0 | Länge im entzerrten Raster | Richtung ab Nord | Kontrast | Zwei Pixel daneben, beide Seiten |
| --- | --- | ---: | ---: | ---: | ---: |
| Oben | (505, 216) bis (541, 211) | ca. 2,7 km | ca. 82° | 16,30 | 11,17 und −3,07 |
| Unten | (507, 234) bis (529, 231) | ca. 1,6 km | ca. 82° | 20,58 | −3,09 und 17,53 |

Die vorhandene Geradensuche beginnt bei 4,5 km. Diese beiden kürzeren Linien wurden nach Sichtung ausgesucht. Der grüne Punkt liegt zwischen ihren Mittelpunkten. Er zählt separat von den 20 automatischen Prüfstellen. Die [Profilmessung](../../tools/atla_bars.py) vergleicht 19 bilineare Abtastungen auf den mittleren 60 % jeder Strecke. Jeweils drei parallele Spuren werden mit Flanken fünf Originalpixel beiderseits verglichen. Eine seitliche Verschiebung um zwei Pixel kann das Vorzeichen umkehren.

Beim gemeinsamen Versetzen beider Linien um alle Kombinationen aus −48, −24, 0, 24 und 48 Originalpixeln außer (0, 0) erreicht der schwächere der beiden Kontraste höchstens 1,33. Das ist ein lokaler Empfindlichkeitsvergleich. Die ursprünglichen Endpunkte wurden im selben Bild ausgewählt. Die 24 verschobenen Paare wurden nicht nachoptimiert. Daraus lässt sich keine Seltenheit ableiten.

## Was die Suche verändert

Der bisherige [Liniendetektor](../../tools/radar_lines.py) unterdrückt nahe Mittelpunkte unabhängig vom Winkel und zeigt höchstens sieben Abschnitte je Fenster. Damit kann eine der beiden kreuzenden Linien schon vor der Anzeige verschwinden. Die [neue Suche](../../tools/crossings.py) prüft beide Richtungen gemeinsam direkt im Raster. Sie verwendet weder die Vorauswahl noch die Obergrenze des bisherigen Verfahrens. Die 46 bisherigen Abschnitte bleiben reproduzierbar.

Bei der alten **Wiederfundprüfung** wurde der Abstand des gefundenen Mittelpunkts zur eingesetzten Achse gemessen. Jetzt wird der eingesetzte Mittelpunkt auf die tatsächlich gefundene Strecke projiziert. Bei 3° Drehung und 60 Pixeln Längsversatz können aus scheinbar 2 Pixeln Abstand 5,14 werden. Die Toleranz beträgt 3 Pixel. Die [Regressionstests](../../tests/test_radar_lines.py) prüfen beide Fehlerrichtungen und wiederholen die acht früheren Einsätze mit Vorherkontrolle.

## Vier Arme an einem Ort

1. **Eingang.** Sieben [Atlasfenster](../../atlas/registered.json), vier [Kompassfenster](../compass/windows.json), drei [Beta-Fenster](../beta/windows.json), vier [Ost-West-Streifen](../east-west/results.json) und zwei [Nachbarstreifen](../holdout.json). Zwei zusätzliche Gegenblicke haben denselben Kartenausschnitt wie ihre Linksbilder. Alle 22 PNGs werden über die SHA-256 ihrer dekodierten Werte und die registrierten Rastergrenzen geprüft. Die Auswahl ist regional und vielfach bereits untersucht.
2. **Lage.** `metric_grid` mittelt die Spalten auf lokale Breite mit dem Kosinus der mittleren Breite. Eine fehlende Probe im 67 × 67 Pixel großen Prüfquadrat schließt das Zentrum aus. Bei Maxwell West sind größere Bereiche lückenhaft. Die Position eines Pixels folgt aus (Index + 0,5) geteilt durch Rastergröße und den Kanten des originalen Fensters. Längen beziehen sich auf das lokale 75-m-Raster. Die [räumliche Radarauflösung](https://pubs.usgs.gov/imap/2743/) ist gröber. Die angezeigten Dezimalstellen dienen zum Wiederfinden im Raster.
3. **Geometrie.** Wir verwenden eine binomiale Glättung mit den Gewichten 1, 4, 6, 4, 1 je Achse. Alle drei Pixel prüfen wir 30 Richtungen in 6°-Schritten. 75 ungeordnete Paare haben einen kleineren Schnittwinkel von 78° bis 90°. Insgesamt kommen 1.570.529 gültige Mittelpunkte infrage.
4. **Kontrast.** Jeder Arm liefert zwei Blöcke mit Abständen 8, 11, 14, 17 und 20, 23, 26, 29 Pixel vom Zentrum. Pro Block wird die mittlere Differenz zu jeder der beiden Flanken bei ±5 Pixeln ermittelt. Beide Arme derselben Achse brauchen dasselbe Vorzeichen. Jede Achse darf hell oder dunkel sein. Es zählt der schwächste der 16 Teilvergleiche. Fehlende Vorzeichenkonsistenz ergibt 0. Die Mitte bleibt offen, daher beweist auch ein hoher Wert keine Berührung. Die Schwelle 12 ist eine Arbeitsannahme für diesen Test.
5. **Gegenprobe.** Für jeden Versatz wird im ganzen Fenster erneut das beste Richtungspaar am besten Ort gewertet. Die erste Achse bleibt stehen, die Antwortkarte der zweiten verschiebt sich zyklisch um Kombinationen aus 0, ±72 und ±144 entzerrten Pixeln, ohne Nullpaar. Die 24 Werte prüfen, wie leicht starke Richtungen andernorts zusammentreffen. Bildgrenzen, unterschiedliche Abdeckung und räumliche Abhängigkeit begrenzen den Vergleich. Die Versätze sind keine unabhängigen Wiederholungen und ergeben keinen Signifikanztest. Der Gegenblick verwendet dagegen genau den vorgewählten Mittelpunkt und dieselben Richtungen.
6. **Karte.** Über der Schwelle oder genau darauf führt ein strikter Vorsprung vor allen Versätzen zu Blau, sonst zu Grün. Darunter führt derselbe Vorsprung zu Weiß, sonst zu Grau. Grün bezeichnet außerdem das eigens beschriftete Lernbeispiel. Lila und Orange werden durch diese Suche nie automatisch vergeben. Die Einschätzung der ursprünglichen Radarfenster bleibt davon getrennt.

Die Implementierung fasst pro erster Achse die besten zulässigen zweiten Achsen zusammen. Sie überspringt Positionen, deren erste Achse bereits zu schwach ist, um einen Versatzwert zu verbessern. Ein Vergleich mit vollständiger Aufzählung aller Paare prüft diese Beschleunigung.

## Empfindlichkeit und Fehlmarkierungen

Auf vier realen Hintergründen (PIA00201, PIA00205, PIA00218, PIA00242) werden jeweils acht teils überlappende Ausschnitte von 384 × 384 Pixeln geprüft. Die eingesetzten Linien sind 72 Pixel lang. Winkel, Versatz zur Suchmasche und Vorzeichen variieren. Die Suche erhält keine Zielposition. Ein Wiederfund erfordert den besten Ort im Umkreis von 3 Pixeln und beide Richtungen innerhalb von 6°. Bei Negativproben zählt jede Überschreitung im Ausschnitt.

| Kontrollaufgabe | Streng, auf der Karte | Gemittelte Variante |
| --- | ---: | ---: |
| Helle Kreuzung, +64 Graustufen | 27/32 | 31/32 |
| Dunkle Kreuzung, −64 | 25/32 | 32/32 |
| Gemischte Kreuzung, ±64 | 27/32 | 32/32 |
| Schwache Kreuzung, +22 | 0/32 | 0/32 |
| Hintergrund bzw. einzelne Linie | 0/64 | 0/64 |
| T-Form | 1/32 | 2/32 |
| Schräges Paar bei 48° | 0/32 | 2/32 |

Die zweite Variante mittelt innerhalb jeder Flanke und jedes Halbarmes vor der Mindestwertbildung. Sie wurde nach dem ersten Versuch auf denselben Aufgaben geprüft. Sie erkennt 95 statt 79 der 96 starken Muster, löst aber bei vier statt einer der 128 Negativproben aus. Für die Karte behalten wir die strengere Regel. Beide Verfahren übersehen alle 32 schwachen Kreuzungen. Die Zahlen beschreiben diese eingesetzten Muster und erlauben keine Schätzung der Trefferquote auf der Venus.

**Nächster Versuch.** Für die kurzen Querlinien aus Atla vor der Auswertung neue Fenster, Längen, Abstände und Kontrollen festlegen. Das bereits gesichtete Atla-Bild bleibt ein Lernbeispiel. Prüfen, ob ein solches Paar in ungesehenen Fenstern häufiger auftritt als bei Spiegelung und räumlichem Versatz. Bis dahin bleibt die Herkunft offen.

[Lauf 02](../atla-pairs/README.md) prüft das Paar in den 19 weiteren, bereits bekannten Fenstern. Die Schablone und ihr Spiegelbild erreichen die Schwelle in jeweils fünf Fenstern. Der Blindversuch mit neuen Bildern steht aus.

## Nachrechnen

Aus dem Projektstamm mit Python 3.11 und den Paketen der [Atlas-Prüfung](../../.github/workflows/validate.yml) ausführen.

```bash
python -m unittest discover -s tests -p 'test_crossings.py' -v
python -m unittest discover -s tests -p 'test_radar_lines.py' -v
python -m tools.crossings --check
```

`--write` erneuert Messdaten und die für GitHub Pages benötigten PNG-Kopien. `--check` arbeitet ohne Netzwerk und ohne Änderungen. Die Website liest die eigene Ebene [crossings.json](../../site/media/radar/crossings.json). Der separate Offline-Atlas bleibt bei seiner bisherigen Messreihe.

KI-gestützte, explorative Auswertung auf Grundlage von Magellan, NASA/JPL und USGS Astrogeology. Die Positionen sind Prüfvorschläge.
