# Wie viel Tiefe steckt im Radarbild?

[3D-Radarlabor](https://alexanderr1991.github.io/VENUS/radar-lab.html?lang=de) · [3D radar lab](https://alexanderr1991.github.io/VENUS/radar-lab.html?lang=en) · [Messlauf mit allen 550 Ansichten](runs/echo/fields-1-B062-016.json) · [Code](../../tools/echo_fields.py) · [Gegenproben](../../tests/test_pyramids_echo_fields.py)

## Drei Versuche

1. **[Maxwell Montes](https://alexanderr1991.github.io/VENUS/radar-lab.html?image=68c56e152c6399af)**. Drehe das Modell und schalte auf 1×. Im 115,2 × 57,6 km großen Ausschnitt liegen 708 GTDR-Rasterzentren zwischen 7.540 und 10.127 m über dem Bezugsradius von 6.051 km. Verfolge das regionale Gefälle im Profil. Für die kleine dunkle Dreiecksform fehlt eine eigene Höhenmessung und ein vollständiger Gegenblick.
2. **[LADA-7](https://alexanderr1991.github.io/VENUS/radar-lab.html?image=ac59102a5c270979)**. Der helle Strom mit gewundener dunkler Innenlinie zieht sich durch beide Bilder. Im GTDR-Raster liegen nur 80 m zwischen den Extremwerten von 967 und 1.047 m. Rauheit, Material und lokale Hänge sind plausible Beiträge. Lücken und die nur lokal belegte Vergleichbarkeit begrenzen diese Lesart. Die 507 Rasterzentren können kleine Stufen nicht ausschließen.
3. **[V187-301](https://alexanderr1991.github.io/VENUS/radar-lab.html?image=9f364d0c9b27c922&mode=transfer)**. In zwei nebeneinanderliegenden Feldern nahe der Bildmitte wechselt der Kontrast, links unten bleibt er in einem Feld ähnlich. Am stärksten gegenläufigen Ort (Spalte 9, Zeile 4 ab eins) sind die beiden Korrelationen −0,751 und −0,239. Die stärksten versetzten Vergleiche erreichen im Betrag 0,353 und 0,200. Im Bild kreuzt ein steiler Streifen mehrere flachere Linien. Der Anfangsschnitt läuft 25,2 km südlich der Nordkante. Bei 61,2 km von Westen liegt die interpolierte Höhe rund 1.626 m über dem Bezugsradius. Je 10 km westlich und östlich liegen die Profilwerte bei rund 1.947 und 1.995 m. Diese Werte zeigen die breitere Senke. Ihre Messflächen überlappen sich möglicherweise. Eine geneigte Flanke könnte den Wechsel erklären. Als Nächstes dieselben Flanken in den ungestreckten Rasterdaten auf Versatz und Bildnähte prüfen. [A09](https://alexanderr1991.github.io/VENUS/radar-lab.html?image=e08c2c8e3c493c34&mode=transfer) zeigt ebenfalls beide Antworten in einem Linienfeld.

## Welche Größenordnung darf ich lesen?

Die Radarvorschau ist eine verkleinerte, kontrastgespreizte Darstellung des längenkorrigierten FMAP-Rasters mit 75 m Zellabstand. Bei 115,2 km Bildbreite entspricht ein Pixel der 608 Pixel breiten Vorschau rund 189 m. Die ursprüngliche SAR-Auflösung beträgt etwa 120 bis 300 m. Die Helligkeit enthält Informationen über Rückstreuung, zum Beispiel durch Hangorientierung, Rauheit und elektrische Eigenschaften.

Die 3D-Geometrie kommt ausschließlich aus der [Magellan-Topographie GTDR v2](../../atlas/sources.json). Die Karte ist nach Norden orientiert. Jedes Bild erhält die Grenzen aus [footprints.json](../../site/media/radar/footprints.json). Die 8.192 × 4.096 Höhenwerte liegen auf Zellzentren mit rund 4,64 km Abstand in Nord-Süd-Richtung. Der Ost-West-Abstand verkürzt sich mit dem Kosinus der Breite. Die Messfläche des Höhenradars hatte etwa **10 bis 30 km Durchmesser**. Die Kreise sind Größenbeispiele, keine Rekonstruktion einer individuellen Messung. [NASA PDS, GxDR User’s Guide, S. 2](https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_gxdr/document/gxdr_userguide.pdf) · [USGS, Geologic Mappers’ Handbook](https://pubs.usgs.gov/of/1993/0516/report.pdf)

Das Modell bildet einen lokalen Kartenausschnitt in einer Ebene ab. Es interpoliert die GTDR-Werte bilinear und projiziert ein Dreiecksnetz mit verdeckten Flächen. Das Profil nutzt denselben Interpolator. Minima und Maxima beziehen sich auf gültige Rasterzentren innerhalb des Fensters. An Rändern können interpolierte Werte zusätzlich Nachbarzellen einbeziehen. Fehlende Höhen bleiben offen. Die Schraffur betrifft Radar-Lücken. Im Modus Radar bleiben die Grauwerte unverändert, kombiniert kommt eine künstliche Schummerung hinzu. Die Höhenfarben werden pro Ausschnitt skaliert. Bei 1× entsprechen sich horizontale und vertikale Kilometer im Modell. Die Bildschirmansicht ist orthografisch, der Maßbalken gilt für Strecken parallel zur Bildebene. Für Bodenentfernungen das beschriftete West-Ost-Profil verwenden. Einzelne feine Kanten, Schatten oder die Tiefe einer Spalte lassen sich aus diesen Daten nicht eindeutig rekonstruieren.

## Was prüft der Algorithmus?

Version `venus-echo-fields-1` ergänzt die früheren Blindprotokolle. Die 550 Atlasansichten in 380 Fenstern wurden als verkleinerte Übersichten erneut betrachtet und rechnerisch ausgewertet. Das ist keine neue verblindete Erstlesung, keine vollständige Wiederverarbeitung der FMAP-Streifen und kein neuer Flächenscan. Die alte Farbpriorität bleibt unverändert. 210 Fenster haben nur eine Ansicht, zehn weitere zwei Ansichten ohne gemeinsamen Flächennachweis. Dort bleibt der flächige Kontrasttest gesperrt. Lokale 1:1-Messungen können trotzdem vorliegen.

- Die Bildgeometrie und die Quellkennung müssen stimmen. Die PNG-Lückenmaske wird unabhängig vom JPEG gelesen. Die Fläche wird gleichmäßig in Felder von ungefähr 7,2 km Kantenlänge geteilt. Pro Feld entstehen 32 × 32 Vergleichswerte. Ein Puffer von neun Vergleichspixeln schützt die Glättung vor Lücken.
- Die Einzelansichten liefern insgesamt 69.704 Feldbeschreibungen. Im Schlüssel `grid` kennzeichnen d und b relativ dunkle und helle Bereiche. Striche zeigen die bevorzugte Linienrichtung aus den Gradienten an. Der Punkt steht für übrige Felder. Ein Fragezeichen signalisiert eine Lücke oder deren Rand. Die Zahlen sind keine physikalisch kalibrierten Rückstreuwerte.
- Im Paar wird der grobe Anteil mit Gauß-σ 3, der feinere als Differenz der Glättungen mit σ 1,1 und 3 gemessen. Die Standardabweichung muss mindestens 5 bzw. 2 Graustufen betragen. Beide Blicke bleiben in Kartenlage. Es gibt keine Spiegelung, freie Drehung oder Suche nach dem besten Versatz.
- Eine Übertragung verlangt dasselbe Vorzeichen in beiden Skalen, Beträge von mindestens 0,45 und 0,18 und mehr Betrag als bei allen acht Nachbarpositionen in beiden Zuordnungen. Bei einem Vergleichspixel Versatz in jede der vier Hauptrichtungen müssen beide Vorzeichen bestehen bleiben. Diese explorativen Schwellen wurden vor der Auswertung festgelegt. Sie bestimmen weder Gesteinsart noch Entstehung. Ein breiter Rücken kann mehrere Felder belegen.
- Im Schlüssel `transfer` steht + für gleichläufigen, − für umgekehrten Kontrast, . für übrige vollständige Vergleiche, ~ für instabilen Versatz, : für zu wenig Kontrast oder Kontrollen und ? für Lücken. Die Zeilen laufen von Nord nach Süd. `examples` enthält je Vorzeichen die größte minimale Marge mit Spalte und Zeile ab null, beiden Korrelationen und beiden Kontrollmaxima. Das sind nachträglich gewählte Beispiele.
- `anchor` hält die ältere lokale [Messung](../../tools/visual_features.py) getrennt. Das 65 × 65 Zellen große 1:1-Fenster vergleicht dieselbe Stelle mit je acht versetzten Kontrollen im eigenen und anderen Blick. Von 550 Ansichten erlauben 318 einen lokalen Vergleich. 256 haben alle 16 Kontrollen. 36 positive und 7 negative übertreffen den größten Kontrollbetrag. Die Prüfstellen können in beiden Ansichten verschieden liegen oder überlappen. Das ist keine unabhängige Bestätigung der Flächenauswertung.

## Gegenprobe und Grenzen

| Vergleich | Vollständig auswertbar | Ähnlich | Umgekehrt | Anteil beider Antworten |
| --- | ---: | ---: | ---: | ---: |
| Gleiche Karte | 8.786 | 456 | 26 | 5,49 % |
| Rechtsblick drei Felder weiter östlich | 6.714 | 13 | 3 | 0,24 % |

Von 20.480 Paarfeldern entfallen 3.390 auf Lücken oder deren Puffer und 8.304 auf fehlende Kontrollen oder zu geringen Kontrast. Die 8.786 vollständigen Vergleiche enthalten 23 instabile Fälle. 57 Fenster enthalten mindestens ein gleichläufiges und 17 mindestens ein gegenläufiges Feld. In sechs Fenstern kommen beide vor. Der Versatz um rund 21,6 km verwirft Randfelder ohne Umbruch. Der Unterschied spricht für einen Ortsbezug. Die Felder sind räumlich abhängig und die Grundgesamtheiten verschieden. Der Anteil ist keine Irrtumswahrscheinlichkeit. Eine gekippte Flanke, Materialwechsel, Streifenartefakte oder Registrierungsfehler müssen weiterhin im Einzelfall verglichen werden.

## Wiederholen

Mit den Paketen aus `requirements-scan.txt` im Projektverzeichnis ausführen.

```sh
python -m tools.echo_fields --summary
python -m tools.echo_fields --window V187-301
python -m unittest discover -s tests -p 'test_pyramids_echo_fields.py'
```

`python -m tools.survey build` aktualisiert die Ebene für die Galerie nach der Sichtprüfung. `python -m tools.echo_fields --write-overlay --summary` erzeugt die Ebene separat. Der archivierte Durchlauf bleibt als Vergleich erhalten.

**English.** Drag the terrain to rotate and tilt. Click to move the section, then compare the radar look and elevation at 1×. The radar texture is much finer than the measured topography. The 10–30 km circle illustrates an altimeter footprint. Teal and orange indicate retained and reversed contrast across two scales, respectively. Neither is an identification of an object.

## Ovda · Ist das eine Canyonwand?

[Querschnitt A–B im Labor](https://alexanderr1991.github.io/VENUS/radar-lab.html?lang=de&image=483ac63a32a680c4#section) · [Gegenblick](https://alexanderr1991.github.io/VENUS/radar-lab.html?lang=de&image=0fa80c33aced35eb#section) · [Messlauf](runs/echo/sections-1-B062-016.json) · [Berechnung](../../site/terrain-section.mjs)

In V151-240 reichen kurze helle Rippen an einen langen schrägen Saum. Im Blick aus Osten tritt daneben ein dunkler Streifen hervor. Der Schnitt geht durch die Markierung im Linksblick bei etwa 1,255° N und 82,065° O. Für beide Ansichten bleibt er bei 24,9 % der Bildbreite und 71,3 % der Bildhöhe von links oben. Die unabhängige rechte Markierung liegt rund 3,56 km entfernt. Die Kartenposition ist fest, die Lage derselben Flanke kann sich im Radarbild verschieben.

Der nach Sichtung gewählte Schnitt läuft 20 km quer zum Band, von Nordwest nach Südost (150° im Uhrzeigersinn ab Nord). Die interpolierten GTDR-Höhen von A bis B in Schritten von 5 km sind 3.310, 3.326, 3.344, 3.369 und 3.401 m. Auch nach paralleler Verschiebung steigt das Gelände im Modell an.

| Versatz entlang des Bandes | B minus A |
|---|---:|
| 10 km nach Südwest | +58 m |
| 5 km nach Südwest | +80 m |
| Durch die Markierung | +91 m |
| 5 km nach Nordost | +115 m |
| 10 km nach Nordost | +126 m |

Diese Profile stützen einen **regionalen Hang**. Ein eigener Boden zwischen zwei Flanken würde die Deutung als Graben stützen. Die interpolierten Höhen lösen eine schmale Rinne hier nicht auf. Die parallelen Schnitte teilen Messflächen. Der Vergleich mit einer feineren, unabhängig bestimmten Topografie wäre die nächste Gegenprobe. [Kartierung der nördlichen Ovda Regio](https://www.lpi.usra.edu/meetings/lpsc2007/pdf/1936.pdf) · [Lavinia als Beispiel für einen Flankenwechsel](https://www.jpl.nasa.gov/images/pia00247-venus-left-and-right-looking-images-of-lavinia-region/)

### Verfahren und Grenzen

Alle 550 Ansichten in 380 Fenstern des Messlaufs verwenden die registrierten FMAP-Grenzen und die Höhen aus [GTDR v2](https://astrogeology.usgs.gov/search/map/venus_magellan_global_topography_4641m). Außerhalb von V151-240 beginnt der Querschnitt in West-Ost-Richtung durch die Bildmarke, ersatzweise die Bildmitte. Der Wechsel der Blickseite im Labor hält den gewählten Schnitt fest. Ein Klick in eine Radaransicht oder auf das Relief setzt die Mitte neu. Ein positiver Versatz führt nach links in Laufrichtung A–B. Der durchgezogene Kreis ist ein Beispiel für die Messfläche. Die Höhenachse ist überhöht, auch wenn die 3D-Ansicht im Originalmaß steht.

Die Kurven interpolieren alle 250 m bilinear zwischen GTDR-Rasterzentren. Das ist nur der Zeichenabstand. Der Vergleich prüft die auf Meter gerundete Mitte gegen beide Enden. Liegt sie über beiden oder unter beiden, wird dies separat ausgewiesen. Sonst zählt das Vorzeichen der auf Meter gerundeten Enddifferenz. Die Zuordnung beschreibt drei Stützstellen, weder durchgehende Monotonie noch eine geologische Klasse. Messlücken oder fehlende Randabschnitte sperren den Vergleich. Die versetzten Linien zählen nur bei vollständiger Abdeckung.

Im gespeicherten Stand sind 543 Hauptprofile vollständig, 7 unvollständig. Zwei Ansichten derselben Stelle können dieselben Höhen verwenden. Die 95 tiefen und 84 hohen Mitten sind keine Zählung von Schluchten oder Bergen. Die Prüfung verändert weder Farben noch Suchfläche. Die synthetischen Kontrollen prüfen Mulde, Rücken, Gefälle, Ebene, Lücke und Bildrand. Die anderen Fenster sind separate Anwendungsfälle ohne Nachjustierung der Ovda-Richtung.

`node tests/terrain-section.mjs` vergleicht die Profile mit dem gespeicherten Messlauf. `node tests/terrain-section.mjs --report` gibt den aktuellen Lauf aus. Der vollständige Test umfasst auch die beiden Blickrichtungen und die Grenzen der Verschiebung.

**English.** [Open the Ovda section](https://alexanderr1991.github.io/VENUS/radar-lab.html?lang=en&image=483ac63a32a680c4#section). The 20 km section rises about 91 m towards the southeast. The four parallel profiles also rise. These overlapping measurements indicate a regional slope. Neither the dark radar strip nor the interpolated terrain establishes a canyon floor or a wall height.
