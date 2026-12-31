# Warum diese Farbe?

Die Farbe entscheidet, was wir zuerst nachprüfen. Ein Treffer ist eine Frage an das Bild. Eine hohe Priorität sagt nichts über die Wahrscheinlichkeit eines Bauwerks aus.

[Atlas](https://alexanderr1991.github.io/VENUS/#radar) · [Prüfprotokoll](protocol.md) · [Bildbeispiele](visual.md) · [Gegenproben](counterchecks.md) · [Aktuelle Bewertungen](../../site/media/radar/priorities.json)

## Vom Bild zur Entscheidung

Jede Markierung hat einen eigenen Schlüssel aus Ebene und Kennung. Jeder Eintrag führt fünf Urteile. Die Werte `support`, `mixed`, `against` und `missing` bedeuten Unterstützung, uneindeutige Hinweise, Gegenargument oder fehlende Prüfung. Die fünf Felder sind abhängig. Es gibt keine Addition von Stimmen.

| Prüfung | Frage vor dem Einstufen |
| --- | --- |
| KI-Sichtprüfung | Welche Kontur fiel im unmarkierten Bild auf? Für einen Messbefund zusätzlich genau die Messstelle öffnen. Erster Eindruck und gezielte Nachschau getrennt halten. |
| Mathematik | Ist die Lage vorgegeben? Hält das Signal bei festen Versätzen, anderer Filterung und an benachbarten Stellen? |
| Räumliche Passung | Gehören Konturen zu derselben Struktur? Ort, Blick, Ausrichtung, Größenordnung, Abstände und räumliche Auflösung vergleichen. Ein Feldmittelpunkt lokalisiert keine Kreuzung. |
| Geologie | Welche Form wäre hier durch Kraterrand, Auswurf, Brüche, Falten, Fließfronten, Rauheit, Hanglage oder Radarartefakte zu erwarten? Was müsste über die Markierung hinaus sichtbar sein? |
| Gegenblick | Bleibt die Form an derselben Stelle bei anderer Blickrichtung erkennbar? Bildlücken offenlassen. Ein gescheiterter Test ist ein Gegenargument. |

### Reihenfolge der Farben

| Farbe | Entscheidung |
| --- | --- |
| Orange | Alle fünf Prüfungen stützen das Muster und ein unabhängiges Verfahren bestätigt es. Der aktuelle Export kann diese unabhängige Bestätigung nicht erteilen. |
| Lila | Alle fünf Prüfungen stützen das Muster. Die unten beschriebene Maxwell-Gesamtaufnahme ist die einzige redaktionelle Referenz mit eigener Regel. |
| Blau | Mathematik, passende Lage und eine bestandene Kontrolle sind erforderlich. Zusätzlich stützt die Sichtprüfung oder der Gegenblick das Muster. Die Geologie ist geprüft und liefert bislang kein überzeugendes Gegenargument. |
| Grün | Ein zunächst auffälliger Treffer wird durch Gelände, Lage, Gegenbild oder eine Kontrolle relativiert. Auch das Trainingsbeispiel Atla gehört hierher. |
| Weiß | Eine Frage bleibt offen. Vergleichsmöglichkeiten fehlen oder die Aussagen passen noch nicht hinreichend zusammen. |
| Grau | Die Eingangsschwelle des jeweiligen Verfahrens wurde verfehlt. Der Messwert bleibt als Vergleich sichtbar. |

Im [Code](../../tools/atlas_priority.py) stehen das Trainingsbeispiel und die Eingangsschwelle vor den Gegenargumenten. Ein Gegenargument sperrt jeden Aufstieg. Fehlende Geologie oder fehlende Ortsprüfung begrenzt die Priorität auf Weiß. Bewertungen zu einem anderen Blick oder zu einer anderen Schablonengröße werden nicht übernommen. Modellküsten und der Küstenvergleich tragen eigene Symbole und bleiben unbewertet.

### Manuelle Nachprüfung einer Aufnahme

[Ausdrücklich vorgemerkte Aufnahmen](targeted.json) können für ein **gezielt ausgewähltes Detail** eine blaue Prüfpriorität erhalten. Der Atlas nennt die manuelle Wahl und zeigt die automatische Bewertung der ersten Stelle getrennt. Die mathematischen Schwellen und die fünf Einzelurteile bleiben unverändert. Die Zuordnung prüft Bildkennung, vollständige Prüfsumme, Blickrichtung, Erstbefund und bisherige Farbe bei jedem Export. Eine Änderung braucht eine neue Prüfung.

In [V194-106](matrix.md) betrifft Blau die mögliche Punktmatrix rechts unten. Das automatische Grün gehört zur Doppellinie rund 10,5 km nordwestlich davon. Die Aufnahme und ihre Fläche zählen je einmal.

Im [Linksblick von V192-110](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=7c262083c1af71c7) gilt Blau dem dunklen Feld zwischen den beiden hellen Stegen oben links. Der helle Knoten am rechten Ende bleibt automatisch Grün. Der Gegenblick fehlt.

Die Ansicht **Maße** zeigt vier von Hand gewählte Punkte in der [Übersicht](../../site/media/radar/views/7c262083c1af71c7.svg). Von links oben im Uhrzeigersinn liegen sie bei (63, 79), (125, 69), (132, 89) und (73, 102). Die Pixelzentren zählen ab null. Die Vorschau mit 608 × 304 Pixeln entspricht 1536 × 768 Rasterzellen mit rund 75 m Abstand. Der Abstand zweier Punkte in der Vorschau mal 1536/608 mal 0,075 km ergibt die Strecke in der Kartenebene. Die gestrichelten Linien verbinden die Messpunkte. Sie setzen keine durchgehenden Kanten voraus.

Oben sind es rund **11,9 km**, rechts **4,0 km**, unten **11,4 km** und links **4,8 km**. Besonders unsicher ist die Ecke links unten. Setzt man sie am oberen Rand des hellen Bandes bei (73, 98) an, ergeben sich unten **11,3 km** und links **4,1 km**. Die Nachkommastelle dient dem Vergleich dieser Lesarten.

Im [Linksblick von V151-244](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=bd9a5b1896ae34ff) gilt Blau dem markierten Knick rechts oben bei 1,41113° N und 87,04926° O. Zwei dunkle Rinnen treffen dort auf eine helle Querkante. Im [Detailpaar](../../site/media/radar/visual/bd9a5b18-eb38a0bf35b6cd13.svg) setzen sich die Kanten über die Ecken hinaus fort. Eine Geländestufe ist plausibel. Für die Nachprüfung verfolgen wir beide Wände über den Knick hinaus und vergleichen ihre Abstände. Die automatische Bewertung bleibt Grün. Der [Rechtsblick](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=ddbc435d508ba249) behält seine eigene Priorität.

Im [Linksblick von V260-161](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=bcbb4743750d10fc) gilt Blau dem hellen Winkel und der Gruppe kurzer Striche darüber. Die gestrichelte Diagonale rechts davon verbindet die gewählten Pixelzentren (302, 116) und (368, 195) in der [Vorschau](../../site/media/radar/views/bcbb4743750d10fc.svg) mit 608 × 304 Pixeln, gezählt ab null. Im entzerrten Raster mit 1536 × 768 Zellen ergibt sich aus √(66² + 79²) × 1536/608 × 0,075 km ein Abstand von rund **19,5 km** in der Kartenebene. Wo genau die Endpunkte liegen, hängt von der Wahl der Markierungen ab. Eine zusammenhängende Baukante ist nicht belegt.

Im [Rechtsblick](https://alexanderr1991.github.io/VENUS/aufnahmen.html?image=43f57eaa51edac5c) tritt die untere Flanke zurück. Ein Geländerand mit wechselndem Radarkontrast könnte den Winkel erklären. Für die nächste Prüfung die gestörte Spalte ausblenden und den unteren Schenkel gesondert vergleichen. Das [Detailpaar](../../site/media/radar/visual/bcbb4743-eb38a0bf35b6cd13.svg) ist auf die Erstmarke zentriert und umfasst die Messstrecke nur teilweise. Die automatische Bewertung links bleibt Weiß, die Priorität rechts Grün.

Im [Linksblick von LADA-7](https://alexanderr1991.github.io/VENUS/aufnahmen.html?q=LADA-7&image=ac59102a5c270979) sind die [dunkle Gabel](../../site/media/radar/visual/ac59102a-eb38a0bf35b6cd13.svg) und die [dunkle Messfläche](../../site/media/radar/field-comparison.svg) manuell als grüne Vergleiche markiert. Die beiden Stellen liegen 23,2 km auseinander. Die Kontrastmessung an der Fläche kann die Gabel daher nicht bestätigen. Beide automatischen Bewertungen bleiben als Blau im Prüfprotokoll erhalten. Der Rechtsblick bleibt grau.

## Drei Gegenproben zum Nachmachen

### [Jeanne](https://alexanderr1991.github.io/VENUS/?punkt=radar%3APIA00472#radar) · Grün

Drei 4,5 km lange Geraden liegen an einem gebogenen hellen Saum. Eine kleine Strecke auf einem großen Bogen kann gerade aussehen. Prüfe deshalb, ob sich die Richtung der Abschnitte so ändert, wie der Verlauf eines Kraterrands vorhersagt.

Der [Kratervergleich](../../tools/crater_context.py) rechnet die Mittelpunkte der 46 eingezeichneten Strecken in Kartenkoordinaten um. Er vergleicht die Linie mit der Tangente senkrecht zur Richtung vom Katalogzentrum zum Mittelpunkt in der lokalen Kartenebene. Wir nehmen den kleineren Winkel modulo 180°. Kein Zentrum wurde an die Striche angepasst.

| Linie im Atlas | Richtung ab Nord | Abweichung vom LPI-Kreis | Abweichung mit dem USGS-Zentrum |
| --- | ---: | ---: | ---: |
| 1 | 2° | 6,4° | 3,3° |
| 2 | 20° | 6,7° | 2,3° |
| 3 | 152° | 11,7° | 4,8° |

Beide Vergleiche passen zu einem Rand. Die drei Strecken sind abhängig. Jeanne war Teil der Trainingsgebiete des Liniendetektors. Als Nächstes den Rand ohne Linienmarkierungen nachzeichnen und das Verfahren an zurückgehaltenen Kratern prüfen.

### [Maxwell Montes](https://alexanderr1991.github.io/VENUS/?punkt=radar%3APIA00149#radar) · Lila

Die ganze Szene bleibt eine gesetzte Referenz für die Suche. Dafür müssen die Sichtprüfung und die Mathematik tragen. Die Verschiebungen 81° bei 4,95 km und 168° bei 4,80 km müssen in A3 gemeinsam in neun von neun überlappenden Ausschnitten bestehen und in allen sieben Nachbarfeldern jeweils in null von neun. Ein negatives Gegenargument hebt die Ausnahme auf.

Der Abstand der Richtungen beträgt 87°. Es handelt sich um Bildverschiebungen. Der Keil liegt östlich von A3, die an R/X erinnernden Striche südlich davon. Die Lage einer Kreuzung, ein lesbares Zeichen und ein Radarschatten sind unbestätigt. Der vollständige Gegenblick fehlt. Das [einzelne Feld A3](https://alexanderr1991.github.io/VENUS/?punkt=direction%3APIA00149-A3#radar) bleibt Weiß. Die Schablone für eine Pyramide am Ort ihres eigenen Maximums bleibt unter der Schwelle.

### [A27, Feld B3](https://alexanderr1991.github.io/VENUS/?punkt=finding%3AA27-direction-B3#radar) · Grün

Die beiden festen Verschiebungen bestehen in beiden Blicken jeweils neunmal. Die [Streifenprobe](counterchecks.md#streifen) zeigt, wie das schon einer einzigen Schar paralleler Linien gelingt. Wir haben für A27 und Maxwell beide Vorzeichen der zweiten Periode ausprobiert und anschließend die wirkliche Kantenrichtung in den Radardaten gemessen.

| Feld | Zwei einfache Streifenmodelle | Vorzugsrichtung der realen Kanten | Richtungsstärke |
| --- | --- | --- | --- |
| A27 B3 | 108° oder 14° | 113–118° in beiden Blicken | 0,25–0,78 |
| Maxwell A3 | 124° oder 35° | 152–168° im Linksblick | 0,08–0,24 |

In A27 passen die sichtbaren gestaffelten Rücken zur ersten Lösung. Bei Maxwell ist die Vorzugsrichtung schwach und weicht von beiden Lösungen ab. Komplexeres Relief oder mehrere natürliche Scharen bleiben möglich. Der Unterschied liefert eine Frage für den nächsten Test. Dazu vor dem Gegenblick die Rücken markieren, ausblenden und mit gleich großen Kontrollmasken vergleichen.

<details>
<summary>Messweg und Grenzen</summary>

[Code](../../tools/ridge_bearing.py) · [Messwerte](ridge-bearing.json). Wiederholung mit lokalem FMAP-Cache für A27 und den mitgelieferten Maxwell-Daten über `python -m tools.ridge_bearing`. Für zwei Verschiebungsvektoren d₁, d₂ lösen wir q·d₁ = 1 und q·d₂ = ±1. Die synthetischen Sinusstreifen senkrecht zu q bestehen die fest vorgegebenen Tests. Für das echte 384 × 384-Feld bestimmen wir nach Gauß-Glättung mit σ = 1, 2, 4 und 8 Pixeln das komplexe Mittel der quadrierten Gradienten, normiert mit ihrer Energie. Der halbe Winkel gibt die Linienrichtung ab Norden modulo 180° an. Der Betrag reicht von null bei fehlender Vorzugsrichtung bis eins bei parallelen Kanten. Die Skalen und Blicke sind abhängig. Zwei nachträglich untersuchte Felder bestimmen keine allgemeine Schwelle. Wir haben keine freie Suche auf den Sinusbildern ausgewertet.

</details>

## Katalog, Ortsgrenzen und nächste Läufe

- Der [LPI-Auszug](craters.json) enthält 942 Nummern, Koordinaten, Nennradien und Vertrauensklassen. Import über `python -m tools.crater_context rel3main.txt` mit geprüfter Dateisumme. Die Kugeldistanz nutzt 6.051 km Radius und berücksichtigt den Längensprung. Für auf Zehntelgrad gerundete Zentren ist ein zusätzlicher Spielraum von rund 7,47 km angesetzt. Das ist keine statistische Fehlergrenze.
- Sechs der ersten 32 Sichtmarken fallen in fünf nominelle Kraterkreise. Eine Markierung im Rundungsbereich eines sicheren Katalogkraters löst eine Gegenprüfung aus und begrenzt die Priorität eines Einzelhinweises auf Grün. Ein bloßer Kontakt des weiteren Prüffelds genügt dafür nicht. Fehlende Katalogtreffer schließen andere geologische Formen nicht aus. Der Katalog deckt keine vollständige Vulkan- oder Bruchkartierung ab.
- Die [Erstnotizen](visual.json) bleiben versiegelt. Die Sichtprüfung vergleicht das feste markierte Detail mit acht versetzten Kontrollen. Nur eine positive Korrelation, die im Betrag alle acht übertrifft, stützt diese mathematische Prüfung. Gegenläufige Helligkeiten können durch die Blickrichtung entstehen. Kontrollen untereinander sind abhängig.
- [Geologische Einordnungen](geology.json) enthalten für jeden Sichtalarm und jeden ausgewählten Befund eine Ortsprüfung, geologische Alternative und einen prüfbaren nächsten Schritt auf Deutsch und Englisch. Für die Befunde kommt die gezielte Sichtprüfung hinzu. [Gesamtszenen](scenes.json) werden separat gelesen. Für übrige Einzelmessungen ohne eigene geologische Einordnung bleibt diese Dimension ausdrücklich offen. Ein Hinweis in der Nähe ist höchstens Kontext.
- Nach dem [Arbeitsablauf](../../AGENTS.md) `python -m tools.survey stage` ausführen, dann `python -m tools.atlas_priority --pending`. Jede neue oder geänderte Markierung einzeln mit dem angezeigten `input`-Hash prüfen und eintragen. Danach `python -m tools.survey build` und `python -m tools.survey check`. Der Export blockiert bei fehlenden Beurteilungen. `python -m tools.survey show --id A27` zeigt auch die zuletzt gebauten Prioritäten.
- Die [Protokolle](runs/priorities/) bewahren die Eingabeversionen, das Ergebnis und null zusätzliche Fläche. Maßgeblich für die Karte ist `priorities.json`. Alte Farbfelder in den Messdateien bleiben als Historie und zur Auflösung früherer Links erhalten. Die Zählung bezieht sich auf Einträge. Mehrere Einträge können dasselbe Gelände beschreiben.

## Quellen

- [Herrick et al., Venus Crater Database](https://www.lpi.usra.edu/resources/vc/) · [Felder und Unsicherheit](https://www.lpi.usra.edu/resources/vc/README.html) · [Release 3, Haupttabelle](https://www.lpi.usra.edu/venus/craters/rel3main.txt). Herrick, R. R., V. L. Sharpton, M. C. Malin, S. N. Lyons & K. Feely (1997), *Morphology and Morphometry of Impact Craters*, Venus II, University of Arizona Press, S. 1015–1046.
- [Schaber, Kirk & Strom, USGS OFR 98-104, Tabelle 1](https://pubs.usgs.gov/of/1998/0104/report.pdf#page=14) · [Fünf im Repo erfasste Referenzzentren](../../tools/visual_context.py).
- [USGS, Venus Geologic Mappers' Handbook](https://pubs.usgs.gov/of/1994/0438/report.pdf) · [NASA/JPL, Jeanne](https://www.jpl.nasa.gov/images/pia00472-venus-impact-crater-jeanne/) · [NASA, Maxwell Montes](https://science.nasa.gov/photojournal/venus-maxwell-montes-and-cleopatra-crater/).
