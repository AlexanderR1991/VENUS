# Zwei Stellen in den Magellan-Radardaten

Beide Tafeln zeigen links **22,5 × 22,5 km**, rechts die markierten **9 × 9 km**. Norden ist oben. Jede Ansicht hat ihre eigene Kontrastspreizung vom 1. bis zum 99. Perzentil. Die Balken geben den Maßstab an. Diese Auswahl erfolgte getrennt von der [Suche mit den drei Vorlagen](README.md).

## Alpha Regio · 25,02283° S, 3,99281° O

![Alpha Regio mit einer hellen Querlinie und zwei Messpunkten](alpha-scale.png)

Die Position bezeichnet die Mitte der Liniensuche. Die beiden markierten Punkte liegen etwas weiter östlich, bei 25,02426° S und 3,99437° O sowie 25,03349° S und 4,03588° O. Ihr Abstand auf einer Referenzkugel mit 6.051 km Radius ergibt rund **4,1 km**. Die Lage der Übergänge ist visuell geschätzt. Bereits einige Rasterzellen Unterschied zwischen den gewählten Endpunkten verändern die Länge um mehrere hundert Meter. Die Linie setzt sich seitlich fort.

[Originalstreifen Alpha](../../atlas/tiles/PIA00147-Left.png) · [Geologischer Kontext bei JPL](https://www.jpl.nasa.gov/images/pia00147-venus-false-color-image-of-alpha-regio/)

## Westlich von Maxwell Montes · 64,77417° N, 3,18757° O

![Längliche helle und dunkle Bänder westlich von Maxwell Montes](west-pair.png)

Unten in der Übersicht verlaufen zwei kurze dunkle Streifen in ähnlicher Richtung. Im breiteren Umfeld sind weitere solche Bänder zu sehen. Für diese beiden Beispiele liegt im Suchlauf keine zweite Blickrichtung vor.

[Originalstreifen Maxwell West](../east-west/PIA00149-A3-W.png)

## Wie die Stellen ausgewählt wurden

Der Folgetest durchsucht die zehn lokal verfügbaren Vergleichsstreifen des Linksbildes, ohne den Ursprungsstreifen. Zwei Schablonen prüfen, wo der dunkle Mittelbereich einer Linie gegenüber beiden Flanken am deutlichsten hervortritt. Das Paar hat 1,8 km Suchabstand und 2,4 km Prüflänge. Das Kreuz besteht aus vier Armen rechtwinklig zueinander, mit unbewerteter Mitte. Diese Maße und der rechte Winkel sind Vorgaben der Suche und keine aus dem Gelände bestimmten Maße.

Auf dem 150-m-Raster nach Gaußglättung mit σ = 150 m werden kurze Abschnitte mit beidseitigen Parallelen in 600 m Abstand verglichen. Die kleinste der acht Helligkeitsdifferenzen zählt. Die Drehung variiert in 15°-Schritten. Der 30-Zellen-Rand und Nachbarschaften fehlender oder gesättigter Werte bleiben ausgeschlossen. Pro Schablone wird nur der stärkste Kontrast über alle Streifen gezeigt. Die Auswahl sagt nichts über Seltenheit oder Entstehung aus.

Rasterkoordinaten ab der oberen linken Ecke im breitenkorrigierten 1536 × 768-Raster, auf 75 m je Punkt gerundet. Für Alpha beginnt die Übersicht bei (609, 267), das Detail bei (726, 379). Gemessen wurde von (761, 419) nach (814, 432). Für Maxwell West liegen die Bildanfänge bei (545, 468) und (635, 643). Die Abschnitte wurden aus den archivierten FMAP-Werten übernommen. [Alle Positions- und Kontrastwerte](checks.json) · [Rechenweg](../../tools/motif_check.py) · [Prüflauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52401068636)
