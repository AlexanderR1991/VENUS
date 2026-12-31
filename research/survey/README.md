# VENUS · Was wurde wo untersucht?

Mit dem [Kontrollgebiet bei 50° Nord](B062-016.md) umfasst die Suche **2.460.586 km² gültige Eingangsfläche**. Das entspricht **0,53478 % der Venusoberfläche**. Auf 959.858 km² lassen sich zwei Blickrichtungen grundsätzlich vergleichen. Die bisherige Suche bestätigt keine künstliche Struktur.

[Arbeitsauftrag für KI-Systeme](../../AGENTS.md) · [Aktueller Stand](status.json) · [Fensterregister](windows.jsonl) · [42 frühere Auswertungen](history.json) · [36 Messpakete](runs/)

| Stand der Suche | Fenster mit Daten | Gültige Fläche | Vergleiche an gleicher Stelle |
| --- | ---: | ---: | ---: |
| [Früherer Hauptzweig](https://github.com/AlexanderR1991/VENUS/blob/0e91e7273095e8015ab075347a0c15ce44486125/site/media/radar/scan-progress.json) | 84 | 517.842 km² | 522.573 |
| [Mit Tellus Nord](../structure/) | 92 | 570.833 km² | 622.065 |
| [Mit dem ersten Rasterstreifen](../paired/grid-v1-run.json) | 116 | 729.502 km² | 839.914 |
| [Mit B078-192](B078-192.md) | 124 | 782.499 km² | 872.760 |
| [Mit B078-200](B078-200.md) | 132 | 835.061 km² | 884.723 |
| [Mit B078-208](B078-208.md) | 140 | 888.145 km² | 884.723 |
| [Mit B078-216](B078-216.md) | 148 | 941.230 km² | 884.723 |
| [Mit B078-224](B078-224.md) | 156 | 993.918 km² | 884.723 |
| [Mit B078-232](B078-232.md) | 164 | 1.047.002 km² | 884.723 |
| [Mit B078-240](B078-240.md) | 172 | 1.102.553 km² | 884.723 |
| [Mit B079-000](B079-000.md) | 180 | 1.155.637 km² | 884.723 |
| [Mit B079-008](B079-008.md) | 188 | 1.208.721 km² | 884.723 |
| [Mit B079-016](B079-016.md) | 196 | 1.261.805 km² | 884.723 |
| [Mit B219-160](B219-160.md) | 204 | 1.314.889 km² | 884.723 |
| [Mit B079-024](B079-024.md) | 212 | 1.365.563 km² | 884.723 |
| [Mit B233-136](B233-136.md) | 220 | 1.418.647 km² | 886.739 |
| [Mit B187-296](B187-296.md) | 228 | 1.471.732 km² | 960.272 |
| [Mit B151-320](B151-320.md) | 236 | 1.523.674 km² | 960.272 |
| [Mit B205-232](B205-232.md) | 244 | 1.576.758 km² | 989.987 |
| [Mit B209-104](B209-104.md) | 252 | 1.625.189 km² | 989.987 |
| [Mit B194-104](B194-104.md) | 260 | 1.676.602 km² | 989.987 |
| [Mit B161-232](B161-232.md) | 268 | 1.729.686 km² | 1.079.198 |
| [Mit B180-048](B180-048.md) | 276 | 1.779.401 km² | 1.079.198 |
| [Mit B195-104](B195-104.md) | 284 | 1.832.485 km² | 1.079.198 |
| [Mit B137-040](B137-040.md) | 292 | 1.884.439 km² | 1.079.198 |
| [Mit B166-280](B166-280.md) | 300 | 1.937.523 km² | 1.079.198 |
| [Mit B052-016](B052-016.md) | 308 | 1.987.999 km² | 1.079.198 |
| [Mit B153-016](B153-016.md) | 316 | 2.041.083 km² | 1.109.730 |
| [Mit B298-016](B298-016.md) | 324 | 2.093.802 km² | 1.109.730 |
| [Mit B199-128](B199-128.md) | 332 | 2.145.208 km² | 1.109.730 |
| [Mit B193-104](B193-104.md) | 340 | 2.195.308 km² | 1.109.730 |
| [Mit B186-024](B186-024.md) | 348 | 2.248.393 km² | 1.175.902 |
| [Mit B260-160](B260-160.md) | 356 | 2.301.477 km² | 1.204.902 |
| [Mit B151-240](B151-240.md) | 364 | 2.354.417 km² | 1.241.682 |
| [Mit B192-104](B192-104.md) | 372 | 2.407.501 km² | 1.241.682 |
| [Mit B062-016](B062-016.md) | 380 | 2.460.586 km² | 1.241.682 |

Die Zeilen sind aufeinanderfolgende Gesamtstände. Die Fläche wird erst nach dem Addieren der gültigen Zellen gerundet. Eine Stelle kann viele Schablonen, Drehungen und Größen erzeugen. Das stärkste Paar der Standardsuche liegt in [V161-232](B161-232.md) mit 0,49124. Zuvor lagen [V078-199](B078-192.md) bei 0,47785 und [Artemis A10](../atlas/) bei 0,44828. Die Schwelle beträgt 0,65. Die Formwerte sind keine Wahrscheinlichkeiten.

## Was die neuen Werkzeuge verändert haben

* **[B062-016 · V062-016 bis V062-023](B062-016.md).** 53.084 km² im Linksblick. Beide Lesungen treffen eine fast senkrechte [Punktspur in V062-021](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A79cb8111&view=1&layers=visual#radar). Im [Streifenvergleich](B062-016-stripe.json) hebt sie sich in acht Höhenabschnitten von allen vier Kontrollen ab. Die Prüfung auf verschachtelte Kanten findet keine geeignete Kombination. Rechtsblick und Stereo fehlen.
* **[B192-104 · V192-104 bis V192-111](B192-104.md).** 53.084 km² im Linksblick. In der [vierten Reihe](B192-104-four.svg) der drei ausgewählten Seiten sind zwei von zwölf Plätzen besetzt. Die Kontrollen erreichen sechs und drei. In den früheren Vergleichsbildern aus B186-024 lässt sich auch [nach Lagekorrektur](B192-104-alignment.json) keine der 57 vergleichbaren Viererreihen vollständig wiederfinden.
* **[B151-240 · V151-240 bis V151-247](B151-240.md).** 52.941 km² Hochland, davon 46.474 km² mit beiden Blicken. An der [Gabel in V151-245](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2f8894e9&view=1&layers=visual#radar) ist die Helligkeitskorrelation in drei von vier [Querprofilen](B151-240-fork.json) negativ. Alle 150 Zellmitten bleiben bei allen 71 [Wasserständen](B151-240-water.json) trocken. Die 72 Stichproben treffen die tiefste Stelle und unterschätzen das Maximum um 188 m.
* **[B260-160 · V260-160 bis V260-167](B260-160.md).** Auf der Ebene bei 58° S stimmen nach einer Lagekorrektur zwei von 14 Knoten überein. Beide gehören zum selben Querzug.
* **[B186-024 · V186-024 bis V186-031](B186-024.md).** Im Rechtsblick übertrifft die vierte Reihe die versetzten Kontrollen. Im Gegenbild verschwindet dieser Vorsprung.
* **[B193-104 · V193-104 bis V193-111](B193-104.md).** 50.100 km² nördlich der Punktmatrix, nur im Linksblick. In einer diagonalen Folge liegen im geglätteten Bild helle Spitzen nahe elf von zwölf Sollplätzen. In der vierten Reihe ist es nur noch eine von vier.
* **[B199-128 · V199-128 bis V199-135](B199-128.md).** 51.406 km² bei Menat Undae, nur im Linksblick. Das einzige Paar geschlossener Flächen in V199-130 verschwindet, sobald der Netzfilter Lücken von einem Pixel offen lässt.
* **[B298-016 · V298-016 bis V298-023](B298-016.md).** 52.719 km² neu im Linksblick bei 78,8° Süd. Vier Bilder haben Lücken, für alle acht fehlen Rechtsblick und Stereo. Im [Höhenmodell](B298-016-water.json) fallen die 72 Stichproben ab 340 m globaler Wasserschicht vollständig unter den Pegel, alle 768 Zellmitten erst ab 380 m. Am Südrand bleiben sechs von zehn zusätzlich geprüften Nachbarn darüber.
* **[B153-016 · V153-016 bis V153-023](B153-016.md).** 53.084 km² Hochland am Äquator, davon 52.133 km² mit beiden Blicken. In [V153-022](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A56ebe929&view=1&layers=visual&pegel=700&centre=0.247885,-155.329355#radar) kreuzt eine schräge Kette in beiden Bildern feine Linien. Die einzelnen Glieder lassen sich nicht sicher zuordnen. Alle 150 Zellmitten bleiben selbst beim höchsten [Modellpegel](B153-016-water.json) trocken.
* **[B052-016 · V052-016 bis V052-023](B052-016.md).** 50.476 km² im Norden. In V052-020 gewinnt die Ellipse alle neun Formvergleiche. Zwei vollständige Neunerraster stehen je zwei in den verschobenen Kontrollen gegenüber. Vier scheinbar einzelne Wasserzellen haben Nachbarn außerhalb des Profils.
* **[B166-280 · V166-280 bis V166-287](B166-280.md).** 53.084 km² Hochland im Linksblick. In V166-287 passt ein Quadrat an einem einzigen Mittelpunkt. Das Stereomosaik bestätigt es nicht. Fünf dunkle Gitter erreichen acht von neun Punkten. Bei verschobener letzter Reihe sind es je elf Gitter.

* **[B137-040 · V137-040 bis V137-047](B137-040.md).** 51.953 km² neue Fläche, nur Linksblick. In V137-041 erreicht eine von 81 lokalen Varianten 0,65. Drei Punktreihen zeigen Teile eines Musters auf Nachbarlinien, kein vollständiges 3 × 3. Das Paket fügt vier gültige Sichtmarken hinzu. Eine fünfte Marke liegt in einer Datenlücke.
* **[B195-104 · V195-104 bis V195-111](B195-104.md).** 53.084 km² neu im südlichen Anschluss. Linksblick ohne Gegenblick oder Stereo. Zwei Sichtmarken nahe der Fenstergrenze passen zu einem Krater. Im [Vergleich der Punktmuster](../review/matrix.md) erscheint kein vollständiges quadratisches Gitter mit den geprüften Abständen.
* **[B180-048 · V180-048 bis V180-055](B180-048.md).** 49.715 km² neu im 13. begonnenen Sektor. Acht Linksbilder, kein Gegenblick und keine Stereowerte. Zwei gleich hohe Zellen liegen bei 100 m globaler Wasserschicht knapp unter dem Pegel. Nur die östliche hat bereits nasse Nachbarn. Keine der 40 vollständigen Übertragungen von Winkeln und Abständen besteht die Prüfung.
* **[B161-232 · V161-232 bis V161-239](B161-232.md).** 53.084 km² neu, davon 48.428 km² beidseitig. Drei Formmeldungen in zwei Fenstern scheitern am Gegenblick. In B1 halten zwei Richtungen nur bei einer von 81 überlappenden Feldlagen allen Prüfungen beider Ansichten stand.
* **[B194-104 · V194-104 bis V194-111](B194-104.md).** 51.413 km² neue Fläche im Linksblick. Beide Lesungen treffen das T in V194-110 bis auf 75 m. Am identischen Punkt in V194-109 gehen die Urteile auseinander. Kein Rechtsblick, kein Stereo. Das [Modellprofil](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A27d6549e&view=1&layers=visual&pegel=310&centre=-22.171184,-54.779372#radar) vergleicht zwei gleich hohe Zellen mit unterschiedlichen Nachbarn.
* **[B209-104 · V209-104 bis V209-111](B209-104.md).** 48.431 km² neue Fläche, nur im Linksblick. In V209-111 teilen zwei Suchfelder die Hälfte ihrer Pixel. Beim Tausch der beiden Richtungspaare bestehen vier von neun Teilprüfungen in der einen und keine in der anderen Richtung.
* **[B205-232 · V205-232 bis V205-239](B205-232.md).** 53.084 km² neu im Kontrollgebiet, davon 32.544 km² mit beiden Blicken. In [V205-238](../../site/media/radar/B205-232-fields.svg) wählen zwei Felder dieselbe Rippe. Keines der beiden Richtungspaare besteht auch im Nachbarfeld. Beim [Liniennetz in V205-233](../../site/media/radar/B205-232-grid.svg) erreicht das Stereobild die Kreuzung nicht.
* **[B151-320 · V151-320 bis V151-327](B151-320.md).** 51.943 km² im Linksblick. Im [Oval](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A40036c4a&view=1&layers=visual&pegel=320&centre=1.425332,170.756635#radar) liegen zwei Sichtmarken 237 m auseinander. Die Feinschablone sitzt rund 10 km westlich. Beim Modellwasser verliert eine von elf neu überfluteten Zellen am Südrand ihre scheinbare Isolation.
* **[B187-296 · V187-296 bis V187-303](B187-296.md).** [Drei Lesungen und Höhenvergleich](B187-296-relief.md). 53.084 km² neu im Relief, davon 52.100 km² mit beiden Blicken. Der erste Formtest des Zusatzverfahrens liegt in V187-303 knapp über der Schwelle, die zweite Diagonale bleibt zu schwach. Am [schwarzen Viereck](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Abf952718&view=1&layers=visual&centre=-18.099831,161.367685#radar) klärt die Vergleichsaufnahme eine Datenlücke. Der [helle Kern aus V233-138](B233-136-third.md) wiederholt sich in keinem der 1.957 vollständigen Rasterpaare nach der vorab festgelegten Regel.
* **[B233-136 · V233-136 bis V233-143](B233-136.md).** 53.084 km² im Süden. Vier der acht Fenster erlauben stellenweise beide Blickrichtungen. Die beste Feinschablone an den [Rippenenden](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV233-136&view=1&layers=pyramid&pegel=310&centre=-43.49767,24.354929#radar) fällt von 0,60 auf 0,069 im Gegenblick. Das [Modell](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A0ac11bdb&view=1&layers=visual&pegel=310&centre=-43.52217,29.301244#radar) stellt dem Südprofil drei Vergleichsgebiete bei gleicher globaler Wassermenge gegenüber.
* **[B079-024 · V079-024 bis V079-031](B079-024.md).** 50.674 km² im Linksblick. Die [Spur in V079-025](B079-024-track.json) besteht den Vergleich mit acht Parallelen nur im ersten Ostabschnitt. Das vorab festgelegte Paar aus V079-021 erreicht höchstens 4/9. In V079-029 liegt die beste Schablone 14,35 km vom nächsten fehlenden Pixel entfernt und bleibt mit 0,58621 unter der Schwelle.
* **[B219-160 · V219-160 bis V219-167](B219-160.md).** 53.084 km² im Linksblick. Bei 310 m globaler Wasserschicht liegen 27 von 183 Zellmitten unter dem Modellpegel. Die drei hellen Bögen liegen darüber. Zwei Abstände können bei kleinen Verschiebungen gleich werden, der seitliche Versatz bleibt. [Höhenprofil](../../site/media/radar/B219-160-water.svg) · [Kantenpunkte](B219-160-arcs.json)
* **[B079-016 · V079-016 bis V079-023](B079-016.md).** 53.084 km² im Linksblick. Die zwei Marken am hellen Haken liegen 300 m auseinander. Im [erweiterten Ausschnitt](B079-016-context.json) passt die Lage zu einer beschriebenen Corona. Keines der vier vorher festgelegten Abstandspaare erreicht mehr als 1/9. Dem lokalen Paar in V079-021 fehlen Rechtsblick und Stereo.
* **[B079-008 · V079-008 bis V079-015](B079-008.md).** 53.084 km² im Linksblick. Zwei [Prüflinien bei Unitkak](B079-008-context.json) ergeben fünf von 18 und drei von zwölf dunklen Abschnitten. Das kleine Oval in V079-010 verfehlt die [feste Randprobe](B079-008-rims.json). Beide vorab festgelegten Richtungspaare scheitern in allen 64 Feldern, auch mit getauschtem Abstand. Rechtsblick und Stereo fehlen.
* **[B079-000 · V079-000 bis V079-007](B079-000.md).** 53.084 km² im Linksblick. Beide kleinen Säume bestehen den [Sektorvergleich](B079-000-offsets.json). Verschiebt man die Mitte um drei Pixel je veränderter Achse, bestehen nur noch vier und drei von acht Positionen. Die festen Richtungspaare aus V078-240 bestehen in keinem der 64 Felder. Rechtsblick und Stereo fehlen.
* **[B078-240 · V078-240 bis V078-247](B078-240.md).** 55.551 km² im Linksblick bis zum Mosaikrand. Ein [Maximum der Feinsuche](B078-240-refine.json) überschreitet die Schwelle nur in einer von 81 Varianten. Die zwei festen Richtungspaare aus V078-237 scheitern in allen 66 vollständigen Feldern. In V078-241 fehlt der [Stereoprobe](B078-240-offsets.json) genau ein Pixel.
* **[B078-232 · V078-232 bis V078-239](B078-232.md).** 53.084 km² im Linksblick. Das feste Richtungspaar aus V078-227 erreicht höchstens 2/9 in 64 Feldern. In V078-234 bestehen drei vorab festgelegte helle Punkte den Vergleich mit acht versetzten Kontrollen im Stereomosaik. Die [Zweitsicht](B078-232-comparison.md) zeigt den Einfluss der Prüfmitte und prüft das Richtungspaar beider Nachbarfelder in V078-237.
* **[B078-224 · V078-224 bis V078-231](B078-224.md).** 52.688 km² kommen im Linksblick hinzu. Von vier Richtungspaaren hält eines einer Änderung um ±3° stand. Auch sieben von acht konstruierten Bildern mit parallelen Streifen bestehen diese Probe. Zwei der vier Sichtmarken lassen sich an der markierten Stelle mit Stereo vergleichen. [Grundmessung](runs/B078-224-8ebeed49bc341d49.json) · [Gegenproben](B078-224-context.json)
* **[B078-216 · V078-216 bis V078-223](B078-216.md).** 53.084 km² kommen im Linksblick hinzu. Rechts fehlen für alle acht Fenster die Daten. Sieben Richtungspaare erreichen lokal 9/9. In [V078-222](../review/lessons/010-lags-222.json) wirkt sich die Änderung des zweiten Winkels um 3° je nach Feld unterschiedlich aus. Die [Stereo-Prüfung](B078-216-stereo.json) ergibt 125 auswertbare Lagen unterhalb der Schwelle. [Grundmessung](runs/B078-216-8ebeed49bc341d49.json) · [Nachtest](../review/runs/B078-216-3361b4008074b2fa.json)
* **[B078-208 · V078-208 bis V078-215](B078-208.md).** 53.084 km² neue Eingangsfläche. Ohne Rechtsblick bleibt die Zahl der Standardvergleiche gleich. Für fünf der acht Maxima gibt es Stereodaten. Drei lokale Richtungspaare bleiben offen. [Messbeleg](runs/B078-208-8ebeed49bc341d49.json)
* **[B078-200 · V078-200 bis V078-207](B078-200.md).** 52.562 km² neue Eingangsfläche, 11.963 Paarvergleiche und keine neue Meldung. Bei den letzten beiden Fenstern fehlt der Rechtsblick. [Messbeleg](runs/B078-200-8ebeed49bc341d49.json)
* **[B078-192 · V078-192 bis V078-199](B078-192.md).** Das vierte Paket umfasst acht Fenster mit beidseitigen Daten. Bei 32.846 Paarvergleichen, 61.890 Varianten der Feinsuche und 1.930.842 Paarprüfungen der Modulsuche gab es keine neue Meldung. Die gültige Eingangsfläche wächst um rund 52.997 km². [Messbeleg](runs/B078-192-8ebeed49bc341d49.json)
* **Die ersten 24 Rasterfenster.** Die drei Pakete B078-168, B078-176 und B078-184 erstrecken sich nördlich des bisherigen Tellus-Streifens. Von 48 Ansichten sind 34 vollständig und zwölf teilweise belegt. Bei V078-168 und V078-169 fehlt der Rechtsblick vollständig. Die gültige Eingangsfläche nimmt um 158.669 km² zu. 217.849 beidseitige Schablonenprüfungen, die Feinsuche und die Modulprüfung liefern hier keine Meldung. Die [23 inneren Nähte](band-seams.json) ergeben weitere 9.109 Paarprüfungen und 1.184 fehlende Vergleiche. Diese Zusatzprobe erhöht weder die Fläche noch den Standardzähler.
* **[Alpha Regio](alpha.json).** Auf 28 früheren Einzelbildern brachte die [Feinsuche](single-replay.json) eine weitere Stelle über die Schwelle. Bei 25,3978° S und 3,9623° O stieg der Wert von 0,64432 auf 0,69870. Die 1,50 km breite Schablone liegt an der unteren Suchgrenze. Bei festem Winkel und fester Größe besteht nur eine von 25 Positionen. Im Rechtsblick und im Stereomosaik liegen jeweils 81.600 ungültige Rohpixel im nachgeladenen Streifen. Diese Stelle bleibt offen. Eine neue Datenquelle oder ein unabhängiger Blick mit ausreichender Auflösung wäre hier nützlicher als weitere Anpassungen derselben Schablone.
* **[Artemis A19](A19.md).** Die [erneute Modulsuche in 128 Ansichten](module-replay.json) meldete eine Reihe. Links halten 21 von 25 leicht verschobenen Lagen, rechts keine. Drei der vier Stellen haben rechts zu wenig Kontrast. Die Abstände sind durch die Suchregel vorgegeben.

![Vergleich der sechs Korrelationen und der 25 Nachbarlagen](A19.svg)

In allen 380 Fenstern meldet die Standardsuche fünf einseitige Pyramidenformen. Zusammen mit den sechs zusätzlichen Meldungen der Feinsuche sind es elf. Die Modulsuche meldet eine Reihe. Keine dieser Formen oder Reihen ist in einer zweiten Ansicht bestätigt.

## Erweiterte Nachprüfung

Die [neue Suchanleitung](../../AGENTS.md) verbindet den Flächennachweis mit einem [zweiten Register](../review/status.json). Das erste Register bewahrt die damaligen Messbedingungen. Das zweite prüft auch die zehn früher nur zur Kontrolle verwendeten Ansichten als eigene Suchbilder. Darum können die Vergleichszahlen voneinander abweichen. Wiederholungen erhöhen die Fläche um 0 km². [Bildbeispiele](../review/README.md) und [Messprotokoll](../review/protocol.md) erklären die Unterschiede.

## Wichtige Befunde im Atlas

`python -m tools.survey build` liest die im Register verknüpften Messbelege und erzeugt die Liste `finding` in [context.json](../../site/media/radar/context.json). Der [Export](../../tools/atlas_findings.py) nutzt die angerechneten Fenster aus dem historischen Bestand und der aktuellen Version. `python -m tools.survey check` prüft auch diese Liste. Die Website zeigt den Stand nach der Veröffentlichung des geprüften Verzeichnisses `site/`.

* Die Pyramidenmeldungen der Feinsuche enthalten die Standardmeldungen. Auch ein beidseitig bestandenes Paar, eine akzeptierte Gitterform oder eine vollständige Viererreihe kann auf die Karte kommen. Ein abgelehnter Höchstwert, eine eingesetzte Testform oder eine Nahtprobe genügt dafür nicht.
* Pro Fenster und Musterart bleibt eine Markierung. Zuerst kommen beidseitig bestandene Tests, dann offene Gegenblicke, dann gescheiterte Gegenproben. Innerhalb jeder Gruppe folgen Pyramidenformen, Gitter und Reihen. Nur innerhalb derselben Gruppe und Art entscheidet der Messwert, bei bestandenen Paaren der kleinere Wert. Die Karte zeigt aus dieser Gruppe höchstens zwölf. Dazu kommen bis zu sieben [Referenzfelder, weitere Meldungen und explorative Vergleiche](../review/protocol.md). Das Register enthält weiterhin alle Meldungen.
* Ein gestrichelter Ring kennzeichnet auch eine Gruppe mit Befund. In **Befunde** führen die Pfeile von Ort zu Ort. Die Markierung einer Reihe liegt am ersten Prüfpunkt. Die beiden Werte zeigen dort die kleinste Korrelation unter den sechs Paaren je Ansicht. Der vollständige Test berücksichtigt auch die Kontrollstellen. Eine zusätzliche Stereomessung ist als Nachprüfung verlinkt.
* Die Farben von Vera bleiben redaktionelle Einschätzungen. Ein bestandener Bildtest erlaubt keine Aussage über den Ursprung der Struktur.

## Welches Register beantwortet welche Frage?

| Datei | Inhalt |
| --- | --- |
| [status.json](status.json) | Messstand, aktueller Software- und Quellenfingerabdruck, Vollständigkeit des Rasters und nächster Auftrag |
| [windows.jsonl](windows.jsonl) | Eine Zeile pro Fenster mit Quelle, Rastergrenzen, Blickrichtung, Bildprüfsumme, Qualitätsstatus, Zählern und Verweisen auf die Messung |
| [history.json](history.json) | Historische Verfahren und Versuche mit Einheit, ursprünglicher Version soweit dokumentiert, Beleg und SHA-256 |
| [runs/](runs/) | Unveränderliche Einzelbelege des neuen Rasters mit exakten Messwerten, Quellen- und Methodenkennung |
| [scan-progress.json](../../site/media/radar/scan-progress.json) | Für den Atlas angerechnete Fläche. Ein physischer Bereich wird nur einmal gewertet. |

In der Fensterliste bezeichnet `window` das halboffene Rechteck aus Spalte, Zeile, Breite und Höhe im [ursprünglichen Raster](../../atlas/sources.json). `shape` beschreibt das lokal breitenkorrigierte Bild als Höhe und Breite. Die Längenangaben laufen nach Osten und können über den Nullmeridian hinweg 360° überschreiten. `complete` und `partial` bezeichnen die Verfügbarkeit gültiger Eingangszellen. `no_data` steht für ein leeres Raster, `fixed_only` für gezieltes Nachmessen, `not_scanned` für keine flächige Prüfung dieser Richtung. `shared` zählt gemeinsame Zellen bei zwei systematisch angeforderten Blicken. Null bedeutet keine gemeinsamen Zellen. Ein fehlender Wert bezeichnet eine Einzelbildsuche. [Randverluste](../atlas/) und Datenlücken begrenzen die tatsächlich prüfbaren Mittelpunkte.

### Alter oder neuer Algorithmus?

Die [Standardsuche](../layers/) prüft Pyramiden und Gitter. Die [Feinsuche](../refine/) vergleicht Varianten von Schablonen nahe der Schwelle. Die [Modulsuche](../structure/modules.md) prüft Wiederholungen und die Zwischenräume. In den 92 bisherigen Fenstern wurden die neuen Verfahren nachgetragen. Die Bilanz trennt 28 Hauptansichten und 64 Paare. Die älteren Berichte erhalten keinen nachträglich erfundenen Versionsfingerabdruck. Wenn die ursprüngliche Version unbekannt ist, steht dort `null`. Die Prüfsumme hält den ausgewerteten Bericht fest.

Bei den neuen Paketen gehören Rasterkennung, Prüfsummen der beiden Mosaikbeschreibungen, Softwaremodule und Anforderungsversionen zur Kennung `epoch`. Eine Änderung dieser Kennung öffnet die systematischen Pakete für eine erneute Messung. Die früheren Belege bleiben unter `previousEpochs` erhalten. Derzeit wird das komplette Paket erneut eingeplant, auch wenn nur ein Teilverfahren geändert wurde. Ein Wechsel der Rastergeometrie erfordert eine neue Rasterkennung. Referenzdaten, Testbilder und die grobe globale Höhenanalyse werden nicht zur Radarfläche addiert.

## Wie die Arbeit verteilt wird

Nach Abschluss aller offenen Schritte kann `python -m tools.visual_priority --predict --count 1` die Arbeit über [48 Regionen verteilen](../review/priority.md). Nach 36 Paketen sind 21 Regionen begonnen. 8.677 Pakete sind verfügbar, davon 54 mit möglicher historischer Überschneidung. Die Planung zählt keine zusätzliche Fläche.

Der [Plan](../../tools/survey_grid.py) zerlegt die 506.928 × 230.948 Originalpixel in 301 Breitenstreifen und **68.627 Fenster**. Die Fensterbreite wächst zu den Polen. Bis zu acht benachbarte Fenster bilden ein Arbeitspaket. Alle 8.713 Pakete werden durch die Rasterregel bestimmt. Die 92 historischen Fenster liegen außerhalb dieser Zählung. Der [aktuelle Plan](status.json) zählt offene Rasterpakete unter `canonicalPlan.pendingJobs`. Die lokale Warteschlange berücksichtigt zusätzlich ausstehende Prüfungen und Exporte.

```bash
python -m pip install -r requirements-scan.txt
python -m tools.survey status
python -m tools.survey show --id A19
python -m tools.survey next
```

Drei getrennte KI-Systeme können mit derselben Aufteilung und unterschiedlichen Nummern arbeiten. Die Zuteilung bleibt bei Fortschritt stabil. `next` plant lokal und reserviert keinen Auftrag.

```bash
python -m tools.survey next --workers 3 --slot 0
python -m tools.survey next --workers 3 --slot 1
python -m tools.survey next --workers 3 --slot 2
```

Erledige zuerst die gemeldete [Aktion](../../AGENTS.md#einstieg-und-wiederanlauf), auch bei leerer Paketkennung. Nur bei einem freien Paket startet der erste Teilnehmer den ausgegebenen `run` mit der gemeldeten Kennung für `JOB`. Die Autorisierung zur Publikation ist davon getrennt.

```bash
python -m tools.survey work --id JOB --download --jobs 2 --slot 0 --workers 3
```

Nach den Berechnungen folgt für jedes Paket die [Sichtprüfung aller verfügbaren Bilder](../review/visual.md). Danach folgen `stage`, die [geologische Einordnung](../review/protocol.md#prüfprioritäten-vor-dem-export) und der Atlasexport mit `build`.

Im selben Arbeitsverzeichnis verhindert eine SQLite-Reservierung konkurrierende Arbeit für zwei Stunden. Bei Beendigung wird sie freigegeben. Getrennte Kopien sehen diese Reservierung nicht. Dafür sind feste Teilnehmernummern und der Abgleich mit offenen Beiträgen vorgesehen. Ein Beleg entsteht erst nach vollständiger Messung und Prüfung. Der Schreibvorgang ersetzt keine vorhandenen Ergebnisse. Das Repository stellt keinen ständig laufenden Rechner bereit.

Ein bereits gemessenes Paket lässt sich anhand seiner Kennung kontrollieren. Ohne `--download` liest die Kontrolle den lokalen Cache. `check` prüft das Register, die Ergebnisstruktur und die Atlasdateien. Es führt keinen erneuten Satellitenabruf durch.

```bash
python -m tools.survey_worker B078-168 --check --download --jobs 2
python -m tools.survey review --id B078-168 --check --jobs 2
python -m tools.second_look --id B078-168 --check --jobs 2
python -m tools.visual_review replay --id B078-168
python -m tools.survey build
python -m tools.survey check
python -m unittest discover -s tests -p 'test_pyramids*.py'
```

Die Auswertung von Alpha ist mit `python -m tools.survey_alpha --download --check` reproduzierbar. Die 64 früheren Paare lassen sich mit `python -m tools.replay_modules --jobs 2 --check` und die 28 Einzelbilder mit `python -m tools.replay_single --check` nachprüfen. Dafür werden die archivierten Eingabefenster aus dem [Paarlauf](../paired/) und aus [Lada](../layers/) benötigt.

## Wann ist die Venus vollständig untersucht?

Für die beiden gewählten Mosaike wäre ein erster Durchgang abgeschlossen, wenn alle Pakete der aktuellen Version einen gültigen Beleg haben. Das sagt noch nichts über die Güte der Abdeckung an jedem Ort aus.

* Das Raster reicht ungefähr von 84° N bis 80° S. Für Polgebiete und innere Lücken braucht es andere geeignete Messungen.
* Neue Fenster, die frühere Ausschnitte schneiden, bleiben im Raster verzeichnet. Der Flächenexport hält sie bis zur gemeinsamen Maskenauswertung vollständig zurück. Das ergibt bei Überschneidungen eine konservative Untergrenze.
* Die Schablonen haben Größen- und Randeffekte. Nähte zwischen Paketen, horizontale Grenzen und kleinere Strukturen brauchen eigene Prüfungen. Die bisherigen Nahtberichte gelten nur für die genannten Ausschnitte.
* Die Rohbelege sind nach Paket getrennt. Bei stark wachsendem Bestand sollten auch die abgeleiteten Atlasdateien und das Fensterregister nach Breitenstreifen aufgeteilt werden.
