# Was könnte den Hinweis noch erklären?

[Zur Sichtprüfung](visual.md) · [Prüfprotokoll](protocol.md) · [Lektionen](lessons/) · [Messwerte der Ringprobe](ring-peaks-148.csv)

**Erst die unmarkierten Aufnahmen beschreiben und mit `focus` festhalten.** Im Detailpaar die Stelle unverändert lassen. Dann die passende Gegenprobe wählen. In der Beurteilung die einfachste Erklärung und eine Beobachtung nennen, an der sie scheitern könnte. Fehlende Daten bleiben offen.

| Beobachtung | Prüffrage | Beispiel |
| --- | --- | --- |
| Bogen, Oval oder Doppelrand | Folgen die Kanten der Rundung auch auf der schwachen Seite? Wo laufen sie weiter? | [LADA-6 und V078-171](#bogen) |
| Verzweigungen und benachbarte geschlossene Flächen | Wie viele Knoten bleiben im Gegenblick an derselben Stelle und wie viele bei Versatz? | [Liniennetze in Adivar und Maat Mons](networks.md) |
| Zwei stabile Verschiebungsrichtungen | Erzeugt ein Bild ohne Kreuzung dieselben Wiederholungen? | [Artemis A27](#streifen) |
| Heller Saum oder zentraler Fleck | Ist die Lage mit einem bekannten Einschlagkrater vereinbar? | [Mu Guiying](#krater) |
| Viele Hinweise auf Modellland | Wie viel Land war im jeweiligen Fenster überhaupt sichtbar? | [Fenstervergleich](#wasser) |

Die drei folgenden Werkzeuge lesen lokale Dateien und geben JSON aus. Sie laden nichts herunter, ändern keine Schwellen oder Farben und fügen der vermessenen Fläche nichts hinzu. Sie ersetzen keinen Teil der Sichtprüfung. Die Zahlen unten beziehen sich auf den [Stand bis B078-216](https://github.com/AlexanderR1991/VENUS/tree/d78b4530741507e3b3661df99ef882e335d34cd2) mit 148 Fenstern. Die Befehle lesen den zuletzt gebauten Prüfstand. Bei neueren Messungen können sich die Summen ändern.

## Bogen

```bash
python -m tools.ring_control --id V078-171 --point 721 332
python -m tools.ring_control --id LADA-6 --point 184 582
python -m tools.ring_control --id V078-190 --point 205 520
```

Der [Ringvergleich](../../tools/ring_control.py) prüft in beiden Ansichten dasselbe Pixelzentrum. In der metrischen Ansicht beginnt die Zählung bei (0, 0) links oben. Die Pixelkoordinaten der gespeicherten Markierung stehen in [visual.json](visual.json). Die normierten Werte aus der ersten Notiz müssen vorher umgerechnet werden. Bei einem neuen Hinweis zuerst dessen festgehaltenen Punkt verwenden.

Für die folgenden **nachträglich ausgewählten** Punkte wurde pro Fenster das Maximum des schwächeren Gesamtwerts beider Blicke gesucht. Die Punkte sind keine unabhängige Bestätigung der ursprünglichen Markierungen.

| Fenster | Pixel x, y | Gesamtwert | Mittel über 12 Sektoren¹ | In beiden positiv | Lesart |
| --- | --- | ---: | ---: | ---: | --- |
| LADA-6 | 184, 582 | 0,385 | 0,331 | 11/12 | Oval rund 22,2 km von der früheren Markierung 60b8db05 entfernt. Enden über die Rundung hinaus verfolgen. |
| V078-171 | 721, 332 | 0,437 | 0,326 | 11/12 | [Zwei Säume und ein kleines Oval](../../site/media/radar/visual/c87d2061-eb38a0bf35b6cd13.svg). Die zwei Meldungen c87d2061 und e983a93a betreffen denselben Doppelrand. |
| V078-190 | 205, 520 | 0,439 | 0,150 | 4/12 | Einseitige Bögen erreichen den höchsten Gesamtwert. Bei gleich gewichteten Sektoren fällt die Stelle auf Rang 58. Sie liegt 28,3 km von 7a504ecf entfernt. |

¹ Jeder Blick wird für sich gemittelt. Die Tabelle nennt jeweils den kleineren Wert. Auch ein knapp positiver Sektor zählt. Ein gleichmäßig nach außen ansteigender Grauwert ohne Ringkante erreicht im [synthetischen Test](../../tests/test_pyramids_ring_control.py) sogar 12/12. **Der Wert misst die Ausrichtung der Helligkeitsänderungen.** Für eine Aussage über einen geschlossenen Rand müssen sichtbare Kanten, Unterbrechungen und Fortsetzungen getrennt belegt werden.

<details>
<summary>Messweg, Bildlücken und Wiederholung</summary>

Die Messung verwendet die geprüften FMAP-Grauwerte mit rund 75 m Rasterweite. Nach Gauß-Glättung mit σ = 2 Pixeln messen wir im Abstand von 20 bis unter 80 Pixeln vom Mittelpunkt die radiale Ausrichtung des Helligkeitsgradienten. Der Bereich von 1,5 bis 6 km ist die Schablone. Er bestimmt keinen Objektdurchmesser. Für den Winkel θ des Radius zum Pixel gilt

```text
S = Re[Σ (gx + i·gy)² exp(−2iθ)] / Σ (gx² + gy²)
```

Der Wert liegt zwischen −1 und +1. Ein Wechsel der hellen Flanke lässt die Orientierung unberührt. Für die Winkelprobe bekommt jeder Sektor gleiches Gewicht. Fehlt in einem Sektor die für eine Richtung nötige Variation, bleibt das betreffende Mittel leer. Für die gesamte Stützfläche von 161 × 161 Pixeln müssen in beiden Ansichten gültige Gradienten vorliegen.

```bash
# Ohne zusätzlichen Cache am mitgelieferten Bildpaar testen
python -m tools.ring_control --id PIA00106 --point 988 482
# Getrennte, explorative Suche nach je einer gemeinsamen Lage
python -m tools.ring_control --id LADA-6 --explore
python -m tools.ring_control --all --explore
```

`missing_look` meldet einen fehlenden Blick im Beleg, `missing_cache` eine nicht lokal verfügbare Bilddatei. `no_support` steht für eine nicht messbare Position oder ein Fenster ohne brauchbare Stützfläche. Eine falsche Prüfsumme bricht die Messung ab. Der volle Vergleich braucht die ursprünglichen Raster. Ohne Cache lassen sich die [eingefrorenen Werte](ring-peaks-148.csv) prüfen.

Der Vergleich umfasst 75.866.331 stark überlappende Mittelpunkte in 110 Fenstern. Bei 38 Fenstern fehlt ein auswertbarer Blick. Die Tabelle enthält eine Zeile je gemessenem Fenster, sortiert nach n12. Bei 8, 12, 16 und 24 Sektoren mit und ohne eine halbe Sektorbreite Drehung bleiben LADA-6 und V078-171 auf den Plätzen eins und zwei in wechselnder Reihenfolge. Alle Varianten verwenden dieselben 110 Mittelpunkte. Die Methode entstand nach Sichtung dieser Fälle. Neue Gebiete getrennt und mit vorher festgelegten Vergleichsformen prüfen.

</details>

## Streifen

```bash
python -m tools.stripe_control --id A27
python -m tools.stripe_control
```

Der [Streifentest](../../tools/stripe_control.py) nimmt die gespeicherten Verschiebungen u und v. Bei stumpfem Winkel kehrt er v um. Aus q·u = q·v = 1 folgt eine einzige Sinuswelle, die entlang beider Verschiebungen genau eine Periode weiterläuft. Der bisherige feste Richtungstest misst diese Welle mit unveränderten Parametern.

Von 108 vorgewählten Paaren fehlen 26 Gegenwerte. Sechs Paare in fünf Feldern von A25 bis A27 bestehen auch im Gegenblick alle neun Ausschnitte und beide Ganzfeldfilter. **Alle sechs bestehen ebenso auf ihren jeweiligen parallelen Streifen ohne Kreuzung.** Ein positives `passed` bedeutet hier, dass die Gegenprobe das Muster nachbildet. Der Test bestimmt keine Fehlalarmrate und erklärt die Ursache der Streifen nicht. Für ein Gitter müssten zwei unabhängige Linienfamilien und ihre tatsächlichen Schnittpunkte im Bild erkennbar sein. Bei [A19](visual.md) außerdem die Lage der gefächerten Züge von der älteren Viererreihe trennen.

## Krater

```bash
python -m tools.visual_context --id V078-180
python -m tools.visual_context --id V078-171
```

Der [Kontextvergleich](../../tools/visual_context.py) verwendet fünf ausgewählte Beispiele aus [Schaber, Kirk und Strom, USGS 98-104, Tabelle 1](https://pubs.usgs.gov/of/1998/0104/report.pdf#page=17). Sechs Markierungen liegen im jeweiligen Nennradius. Adivar ist zweimal vertreten, Jeanne, Khatun, Kylli und Mu Guiying jeweils einmal. Das ist eine nachträgliche Lageprüfung. Die bekannten Beispiele sind keine Blindstichprobe.

Bei [Mu Guiying](../../site/media/radar/visual/579384f1-eb38a0bf35b6cd13.svg) liegt die Markierung 7,39 km vom USGS-Zentrum entfernt, bei 16,15 km Nennradius. Mit den gerundeten Koordinaten der [LPI-Liste](https://www.lpi.usra.edu/resources/vc/vclat/) beträgt der Abstand 1,94 km. Beide Zuordnungen beruhen auf Magellan. Der Punkt kann im Krater liegen, ohne dass jede Linie dort der Rand ist. Verfolge die Linie über den Rand hinaus und vergleiche Flanken und Nachbarbrüche.

`nearestOfFive` ist **keine vollständige Katalogsuche**. Ohne Treffer den vollständigen Kraterkatalog, [Vulkanformen](https://repository.library.washu.edu/data/106/) und die passende geologische Karte wie [Lada Terra V-56](https://pubs.usgs.gov/sim/3249/) prüfen. Eine Kataloglücke belegt keine künstliche Herkunft.

## Wasser

```bash
python -m tools.visual_context
```

Beim [310-m-Szenario](../water/scenarios.json) liegen 17 von 32 Markierungen auf oder über dem Modellpegel von rund 832 m. Unter gleichmäßiger Auswahl pro markiertem Fenster sind 17,317 zu erwarten. Dazu pro Markierung den trockenen Anteil der gültigen Fensterfläche mit bekannter Höhe addieren. Die Masken vereinigen die berücksichtigten Blicke. Mehrere Meldungen im selben Fenster zählen mehrfach. Fehlende Höhen oder Masken reduzieren `waterEligible`, lassen den Kratervergleich aber zu.

Das heutige Relief und die hypothetische Wassermenge ergeben keine historische Küste. Die bisherige Stichprobe begründet keinen Ausschluss von Modellwasser. Bei der [Gebietswahl](priority.md) gemischte Fenster und vorab bestimmte Kontrollen erhalten.

## Kontrollort für eine spätere Suche

[Herrick und Hensley](https://www.hou.usra.edu/meetings/lpsc2023/pdf/1061.pdf) beschreiben bei Maat Mons einen veränderten Vulkanschlot bei 1,363° N und 194,641° O. Er liegt rund 20,1 km nördlich des [Fensters PIA00106](../survey/windows.jsonl) und außerhalb dieses 148-Fenster-Bestands. Die Markierung 21cb28d1 ist rund 56,6 km entfernt. Für eine künftige Zeitprobe die Aufnahmedaten, Blickgeometrie und benachbarte unveränderte Formen vorab festlegen. Der Schlot ist hier kein neuer Messpunkt.
