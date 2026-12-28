# Mustersuche 01 · Was ändert sich beim zweiten Blick?

**56 Suchfelder in sieben Regionen und acht neue Vergleichsfelder.** Am stabilsten gegenüber kleinen Bildverschiebungen war [Maxwell Montes A3](PIA00149-A3.jpg). [Die zwei bestplatzierten Paare](pairs.json) traten bei festgehaltenen Winkeln und Abständen in [keinem der acht neuen Felder](holdout.json) gemeinsam auf. Es gibt keinen Beleg für ein künstliches Bauwerk oder eine wissenschaftliche Erstentdeckung.

## Ein Ort aus zwei Blickrichtungen

**Maat Mons, Feld A1** · 1,03652° N, 194,09031° E. Verschiebt man das gefilterte Radarbild entlang 57° ab Nord um 5,7 km, ähneln sich die Helligkeitsverteilungen geringfügig. Beim doppelten Abstand bleibt das Vorzeichen positiv. Das gilt auch für das Bild aus der anderen Richtung. Die Ähnlichkeit ist schwach. Darin liegt noch kein Nachweis regelmäßig verteilter Geländeformen.

[![Die beiden Radarbilder und die Korrelation entlang 57 Grad](focus.jpg)](focus.jpg)

Die erste Ansicht hat einen auffälligen Helligkeitsübergang quer durch das Feld. Dieser Übergang ist eine mögliche Ursache für das Signal. Die gestrichelten Linien liegen an den geprüften Verschiebungen. Es sind keine einzeln vermessenen Abstände zwischen Bergen.

| Verschiebung | 2,85 km | 5,70 km | 8,55 km | 11,40 km |
| --- | ---: | ---: | ---: | ---: |
| Erster Blick | −0,0989 | +0,0483 | −0,0607 | +0,0532 |
| Gegenblick | −0,1214 | +0,0375 | −0,0063 | +0,0603 |

Bei eigener Optimierung des Gegenblicks liegt das beste Wertepaar bei 66° und 6 km, am Suchrand. Die genaue Wiederholung von 5,7 km ist daher ungesichert.

**Stabilitätstest.** In neun überlappenden Teilfenstern von je 24 km Kantenlänge erfüllt der erste Blick die gewählte Vorzeichenfolge 9 von 9 Mal, der Gegenblick 2 von 9 Mal. Mit verändertem Filter verfehlt auch das gesamte zweite Bild das Kriterium. Im Gegenblick wechselt vor allem der schwache Wert bei 8,55 km sein Vorzeichen. In allen neun Teilfenstern sind die Werte bei 5,7 und 11,4 km zwar positiv, doch allein daraus lässt sich keine Periodizität herleiten.

Als Gegenprobe wurden 180 ideale gerade Helligkeitskanten in unterschiedlichen Orientierungen und Lagen getestet. Keine erzeugte dieselbe Vorzeichenfolge am festgehaltenen Wertepaar. Unregelmäßige Ränder, mehrere Strukturen und Radarartefakte sind damit nicht ausgeschlossen. Die neun Ausschnitte überlappen sich und zählen nicht als neun unabhängige Messungen.

[Teilfenster und Filterwechsel](stability.json) · [Maat Mons im Atlas](../docs/maat.jpg)

## Weitere Kandidaten

- **[Maxwell Montes B4](strongest.jpg)** liefert den größten Kontrastwert (0,196) bei 120° und 6 km. Der beste Abstand sitzt an der Obergrenze des Tests. Längere Wellen bleiben möglich. In A1, rund 90 km weiter westlich, tritt ebenfalls eine bevorzugte Versatzrichtung auf (123°, 5,55 km). Für beide Fenster fehlt ein brauchbarer Gegenblick.
- **[Alpha Regio A1](alpha.jpg)** erreicht 0,1342 bei 78° und 5,175 km. Im Feld **[B3](PIA00147-B3.jpg)** liegen die zwei im Bildraum gemessenen Richtungen um 63° auseinander (51° bei 5,625 km und 114° bei 4,5 km). Zwei Richtungsfamilien in einem Fenster können auch von räumlich getrennten Strukturen stammen.

### Zwei Richtungen unter wechselndem Bildausschnitt

Nach der ersten Suche haben wir die Kombinationen beider Richtungen verglichen. 22 Paare blieben nach Ausschluss von Achsennähe und Suchrändern und dem Test beider Richtungen mit einem zweiten Filter übrig. Gezählt wurde, in wie vielen der neun überlappenden Teilfenster beide Verschiebungen gleichzeitig die Vorzeichenfolge reproduzierten. Bei Gleichstand entschied der kleinere der beiden Kontrastwerte im Ausgangsfeld. Diese Zusatzwertung ist explorativ.

| Feld | Richtung und Prüfabstand 1 | Richtung und Prüfabstand 2 | Winkel zueinander | Gemeinsam in |
| --- | --- | --- | ---: | ---: |
| [Maxwell Montes A3](PIA00149-A3.jpg) | 81° · 4,95 km | 168° · 4,80 km | 87° | 9/9 |
| [Alpha Regio B3](PIA00147-B3.jpg) | 51° · 5,625 km | 114° · 4,50 km | 63° | 8/9 |
| Eistla Regio A4 | 63° · 4,20 km | 144° · 4,725 km | 81° | 8/9 |

[![Radarbild und die zwei untersuchten Verschiebungen bei Maxwell Montes A3](PIA00149-A3.jpg)](PIA00149-A3.jpg)

Bei Maxwell A3 sind die positiven Korrelationswerte der beiden Richtungen nur etwa 0,027 bis 0,040. Die Richtungen stammen aus einer Suche im 3°-Raster und sind empfindlich gegenüber dem Verfahren. Eine fast rechtwinklige Kombination zweier Verschiebungen ergibt keine nachgewiesene Kreuzung von Geländelinien. Für die drei führenden Paare steht an diesem Ort kein zweiter vollständiger Blick im Datensatz zur Verfügung.

[Alle 22 Paare](pairs.json) · [Prüfplan für neue Flächen](../docs/holdout.md) · [Externe Messungen](holdout.json)

### In den neuen Flächen fehlt die Kombination

Erst nach der Auswahl wurden zwei zusätzliche FMAP-Streifen geladen. Der [festgelegte Test](../docs/holdout.md) verwendet dieselben Richtungen und Abstände wie das jeweilige Ausgangsfeld. Zwischen Suchgebiet und Kontrollstreifen liegen 4,8 km. Die neuen Felder überlappen die ursprünglichen Bilder nicht. Beide Streifen stammen aus demselben Linksbildprodukt.

| Neuer Streifen | Richtung 1 erfüllt | Richtung 2 erfüllt | Beide im gleichen Feld |
| --- | ---: | ---: | ---: |
| [Nördlich von Maxwell Montes A3](PIA00149-A3-external.png) | 1/4 | 0/4 | 0/4 |
| [Südlich von Alpha Regio B3](PIA00147-B3-external.png) | 1/4 | 0/4 | 0/4 |

**Keines der acht neuen Felder reproduziert die jeweilige Kombination.** Das gilt auch beim zweiten Filter. Die erste Richtung erfüllt die Regel im dritten Feld des nördlichen Streifens und im ersten Feld des südlichen. Im Maxwell-Vergleich sind die positiven Korrelationswerte dabei nur 0,0035 und 0,0042. Für eine großräumige Fortsetzung fehlt damit die Bestätigung. Das Ergebnis gilt für diese beiden Nachbarstreifen. Die übrige Venus war nicht Gegenstand dieses Tests.

Der Vergleich trennt zwei Fragen. Ein lokales Muster kann bei einem kleinen Wechsel des Ausschnitts bestehen bleiben. Seine räumliche Fortsetzung muss sich auf anderen Flächen erst zeigen.

## Wie viele Gelegenheiten gab es für einen Zufallstreffer?

Sieben ausgewählte Orte, je acht disjunkte Felder, ergeben 56 Fenster von nominell 28,8 × 28,8 km. Je Feld wurden 60 Richtungen und 61 Abstände geprüft, also **204.960 Kombinationen** im ersten Durchlauf. Benachbarte Winkel und Abstände sind stark abhängig. Die meisten Felder erfüllen irgendwo die einfache Vorzeichenregel.

| Prüfung | Felder |
| --- | ---: |
| Erstes Radarbild auswertbar | 56 |
| Mindestens ein Treffer nach der Vorzeichenregel | 52 |
| Treffer außerhalb der Achsen- und Randwarnung, der mit zweitem Filter Bestand hat | 35 |
| Auswertbarer Gegenblick insgesamt | 12 |
| Davon mit brauchbarem Ersttreffer nach den Filtern | 7 |
| Davon mit gleicher Vorzeichenfolge bei festgehaltenem Abstand und Winkel | 1 |

Adivar B3 erfüllt ebenfalls die einfache Vorzeichenfolge im Gegenblick. Der erste Wert liegt jedoch bei 6 km, also am Rand, und der zweite Blick zeigt kaum Kontrast. Das gezielte Aussuchen des besten Ergebnisses erhöht die Zufallschance. Es gibt keinen korrigierten Signifikanznachweis. Die zwei Blicke stammen von derselben Mission.

## Rechenweg

1. Original-FMAP-Fenster aus dem USGS-GeoTIFF prüfen. Im Vergleichsbild nur vollständige Felder nach der Rasterung verwenden. Auf 1.536 × 768 pro Ort flächenmitteln. Das gleicht die Längenverkürzung am mittleren Breitengrad näherungsweise aus. Der Rasterabstand ist keine Ortsgenauigkeit.
2. In jedem 384 × 384 Pixel großen Fenster zwei Gauß-Glättungen voneinander abziehen (σ 2 und 24 Pixel, Vergleich 3 und 18). Mittelwert abziehen. Autokorrelation mit Nullauffüllung über FFT, normiert mit den Energien im jeweiligen Überlappungsbereich. Keine zyklische Verbindung der Bildränder.
3. Verschiebungsrichtungen 0° bis 177° in Schritten von 3° im Uhrzeigersinn ab Nord. Prüfabstände 1,5 bis 6 km in Schritten von 75 m. Für Abstand d müssen R(d) und R(2d) positiv und R(0,5d) und R(1,5d) negativ sein. Der Wert S ist das kleinere der beiden positiven R minus dem größeren der beiden negativen R. S ist kein Wahrscheinlichkeitsmaß.
4. Eine zweite Richtung muss mindestens 35° entfernt sein. Abstand am Suchrand und Winkel bis 6° von den Bildachsen gesondert markieren. Der Filtervergleich am ausgewählten Wertepaar prüft die Vorzeichenfolge. Für Gegenblicke bleibt die Geometrie ebenfalls fest. Der Vergleich mit den anderen 55 Feldern verwendet dasselbe Wertepaar ohne Neuoptimierung. Sie sind keine unabhängige Zufallsstichprobe.
5. [Suchplan](../docs/search-plan.md) vor der Messung festgehalten. Die exakten Schwellen sind im [Auswerteskript](../tools/patterns.py) ersichtlich. Die [nachträglichen Stabilitätsprüfungen](../tools/stability.py) sind explorativ. Ein künstliches Kosinusgitter mit bekannter Richtung, Nullversatz und eine Datenlücke dienen als Funktionstests.

## Vergleich mit früheren Arbeiten

Die Kartierung von Mustern und Abständen auf der Venus hat eine lange Geschichte. [Keep & Hansen 1994](https://doi.org/10.1029/94JE02636) untersuchten Rücken in Maxwell Montes. [Danu Montes und Vesta Rupes](https://www.lpi.usra.edu/meetings/lpsc1994/pdf/1341.pdf) weisen ebenfalls wiederkehrende Abstände auf. [Ghent & Tibuleac 2002](https://doi.org/10.1029/2002GL015994) beschrieben Wellenlängen von 2 bis 6 km bei Bändern in anderen Tessera-Gebieten. Die hier gemessenen Radarverschiebungen sind mit diesen Größen nur eingeschränkt vergleichbar.

Für [Alpha Regio](https://doi.org/10.1080/17445647.2019.1614489) und [Maat Mons](https://doi.org/10.1016/j.icarus.2016.05.022) liegen geologische Kartierungen vor. Eine gezielte Suche nach den Ortsnamen, Koordinaten und Abständen ergab keinen gesicherten Prioritätsnachweis für diese lokalen Messwerte. Datierung und Ursprung lassen sich aus ihnen nicht bestimmen.

[Messwerte](results.csv) · [Alle Korrelationen und Vergleichswerte](results.json) · [Fenstertest](stability.json) · [Kantenkontrolle](edge-control.json) · [Zurück zum Globus](../README.md)
