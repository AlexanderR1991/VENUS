# Von Gizeh zur Venus

[3D-Welt öffnen](https://alexanderr1991.github.io/VENUS/) · [English](https://alexanderr1991.github.io/VENUS/en.html) · [Für Hans Jelitto](https://alexanderr1991.github.io/VENUS/jelitto.html)

**Was lässt sich aus dem Orbit erkennen, wenn von einem Bauwerk nur die Form bleibt?** Wir beginnen bei vermessenen Bauten auf der Erde. Daraus gewinnen wir Regeln, die sich auch an unbekannten Orten widerlegen lassen. Ob die Erbauer einen Bezug zur Venus beabsichtigten, ist offen. Die bislang geprüften Aufnahmen liefern keinen belastbaren Nachweis für ein entsprechendes Bauwerk auf der Venus.

| Ansicht | Was sich ausprobieren lässt | Grundlage |
| --- | --- | --- |
| [Plateau](https://alexanderr1991.github.io/VENUS/#gizeh) | Abstände, Basismaße und relative Höhen vergleichen | [GIZA 07](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/massstaebe.md) |
| [Spiegelprobe](https://alexanderr1991.github.io/VENUS/#gizeh/spiegel) | Vom zweiten Mittelpunkt aus nach links oder rechts abbiegen | [Vorhersage und Radartest](../giza.md) |
| [Nildelta](https://alexanderr1991.github.io/VENUS/#nil) | Heutige Hauptarme, Fundorte und Hinweise auf ältere Flussläufe vergleichen | [Karte und Bohrkerne](nil.md) |
| [Zawyet el-Aryan](https://alexanderr1991.github.io/VENUS/#zawyet/vessel) | Den Deckel der Granitwanne anheben | [Barsanti und Maßvergleich](wanne.md) |
| [Cheops](https://alexanderr1991.github.io/VENUS/#cheops/king) | Vom Gebäude zu fünf Räumen über der Königskammer wechseln | [Schnitt, Stationen und Lücken](cheops.md) |
| [Form](https://alexanderr1991.github.io/VENUS/#form) | Die Spitze abtragen und das Restvolumen ablesen | [Ähnlichkeit, π, φ und Fraktale](form.md) |
| [Planeten](https://alexanderr1991.github.io/VENUS/#planeten) | Eine Volumenregel auf drei Pyramiden anwenden | [Jelittos eigene Vergleiche](../jelitto/rechnung.md) |
| [Erdrelief](https://alexanderr1991.github.io/VENUS/#terra) | Im heutigen Höhenraster drei Stellen vergleichen | [TERRA 01](https://github.com/AlexanderR1991/TERRA/blob/d4664b13128ec53aa19c280144ac277a9d69dae6/research/gizeh-01.md) |
| [Venus](https://alexanderr1991.github.io/VENUS/suche.html#radar) | Die Vorhersagen mit Magellan prüfen, Wasserstand und Blickrichtung verändern | [Alle Messreihen](../README.md) |

Die Maßstäbe wechseln zwischen Region, Plateau, Innenraum und Fundstück. Die Navigationspunkte verbinden getrennte Modelle. Eine durchgängige Vermessung bis zur einzelnen Fuge liegt nicht vor. Das Menü unter dem Text erschließt auch verdeckte Punkte. Mit den Pfeiltasten dreht sich das fokussierte Modell, mit + und − ändert sich der Abstand, mit Pos1 erscheint wieder die jeweilige Gesamtansicht. Die Maßstabsleiste gilt näherungsweise in der Bildmitte auf Höhe des Kameraziels.

## Eine Regel, drei Pyramiden

Wir verwenden für alle drei Idealformen die [historischen Maße aus GIZA 07](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json). Wir ordnen Cheops der Erde, Chephren der Venus und Mykerinos dem Merkur zu. Die Kugelradien stehen untereinander im richtigen Verhältnis. Je Kilometer Planetenradius zeigt das Modell 0,0105 m. Die Kugelmittelpunkte liegen zur Anschauung 295 m über dem Cheops-Bezug. Daraus lässt sich keine Himmelsposition ableiten.

Für jedes Paar teilen wir das Bauvolumen von Cheops durch das der anderen Pyramide und das Volumen der Erde durch das des jeweiligen Planeten. Die [NASA-Radien](../jelitto/rechnung.md#b--dieselben-bauwerke-andere-astronomische-werte) betragen 6 371 km, 6 051,8 km und 2 439,7 km.

| Paar | Bauverhältnis B = a₁²h₁ / (aᵢ²hᵢ) | Planetenkugeln P = (r₁ / rᵢ)³ | 100 × (B/P − 1) |
| --- | ---: | ---: | ---: |
| Cheops / Chephren und Erde / Venus | 1,167708 | 1,166727 | +0,084 % |
| Cheops / Mykerinos und Erde / Merkur | 10,738892 | 17,807934 | −39,696 % |

**Für Merkur ist das unsere Gegenprobe.** Jelitto selbst wechselt bei Merkur zu Seitenlängen und Apheldistanzen. Die Nähe beim ersten Paar hängt von der Wahl der Maße ab. Mit Jelittos historischen Beispielwerten erhält man +0,092 %, bei einer weiteren Wahl der Bauwerksdaten +0,486 %. Die Nachkommastellen dienen der Reproduktion. Eine historische Absicht oder Trefferwahrscheinlichkeit folgt daraus nicht.

## Zwei Ebenen für Gizeh

- **Erdrelief** zeigt alle 180 × 180 Höhenwerte der [SRTM-Kachel über CNES/CARS](https://github.com/CNES/cars/blob/0bfcdf0491a6fbb286606ab21399d65c921792dd/tests/data/input/phr_gizeh/srtm_dir/N29E031_KHEOPS.tif). Die erste Pixelmitte liegt bei 31,1° O und 30° N. Spalten und Zeilen folgen nach Osten und Süden mit einer Bogensekunde Abstand. TERRA fand die markierten Rasterindizes (123,76), (101,164) und (74,29) ab null für 300 oder 360 m breite Suchmuster. Der geringste Höhenverlust im Raster beträgt dort 42, 5 und 6 m. Er beschreibt den Weg vom höchsten Wert im 110-m-Umkreis bis mindestens 300 m vom Marker entfernt. Damit sind weder Bauhöhe noch Entstehung bestimmt. [Suchverfahren](https://github.com/AlexanderR1991/TERRA/blob/d4664b13128ec53aa19c280144ac277a9d69dae6/src/relief.mjs).
- **Plateau** ergänzt drei Idealformen. Die [angenäherte Basismitte](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/globus.md) von Cheops bei 29,979180° N und 31,134204° O dient als horizontaler Anker. Je Grad rechnen wir mit 96 506,43 m nach Osten und 110 852,09 m nach Süden. Die Höhe 59 m dient als lokaler Nullpunkt für die Darstellung. Damit das Radarrelief der Pyramiden nicht doppelt auftaucht, glätten wir es im Bereich der quadratischen Grundflächen auf 38 cm unter der jeweiligen Basis. Von 23 bis 105 m außerhalb der Seiten erfolgt ein weicher Übergang. Der Anschluss ist eine grafische Näherung. Die antike Geländeoberfläche bleibt unbekannt.
- **Linien** zeigen im WebGL-Modus 100-m-Raster, 5-m-Geländestufen und 10-m-Höhenlinien auf den Pyramiden. Gold verbindet die Mittelpunkte in einer gemeinsamen Projektionsebene. Die Spiegelprobe reflektiert nur den dritten Mittelpunkt an der Geraden durch die ersten beiden. Türkis markiert das Kontrollquadrat. Steinlagen, Beleuchtung und Deckelbewegung sind keine Grabungsdaten. Bei fehlendem WebGL zeichnet eine einfachere Softwareansicht die Geometrie.

## Nachvollziehen

Aus dem Stamm von VENUS mit Python 3.11 oder neuer, dem oben verlinkten GIZA-Stand und der genannten TIFF-Datei im übergeordneten Verzeichnis ausführen.

```sh
python tools/plateau.py ../GIZA/data/scales.v1.json ../N29E031_KHEOPS.tif
git diff --exit-code site/plateau-data.js
```

Der [Konverter](../../tools/plateau.py) prüft den SHA-256-Wert der TIFF-Datei. Der gesondert gedruckte Abstand zwischen Cheops und Mykerinos weicht um 27,63 mm von der Hypotenuse ab. Wie GIZA nutzen wir die Achsmaße. Die [Szene](../../site/plateau.js) berechnet die Volumina und die Kontrollposition aus diesen Größen. Das [Prüfprogramm](../../tools/check_site.py) testet die Werte und die Bedienung beider Sprachen. Die Website lädt Geometrie, Messdaten und Three.js lokal von derselben Domain.
