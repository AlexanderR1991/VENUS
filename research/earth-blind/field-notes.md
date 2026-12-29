# Drei Gegenproben auf der Erde

Stand 29. Dezember 2026. Die folgenden Orte und Maße sind bekannt. Sie eignen sich zum Prüfen einer Methode. Für einen späteren Blindtest müssen neue Orte und Auswertungsregeln vorab getrennt festgelegt werden.

| Ort | Was sich bereits prüfen lässt | Was noch fehlt |
| --- | --- | --- |
| Cheops, absteigender Gang | Zwei historische Messreihen am Westrand | Eine weitere maßstäbliche Aufnahme beider Ränder |
| Dahschur | Zwei kartierte Grundrisse und eine dokumentierte Bohrung | Unabhängige Höhenprofile der beiden Pyramiden |
| Aguada Fénix, Mexiko | Lage im veröffentlichten LiDAR-Messgebiet | Auswertung der Bodenpunkte und Vergleich mit Nachbarflächen |

## Gizeh · Bleibt der Unterschied von rund 26,4 cm bestehen?

Die Fugen F20 und F21 begrenzen ein Bodenfeld. Gesucht ist seine Länge entlang der geneigten Gangachse an jeder Seite. Die Differenz der Längen ist unabhängig vom jeweiligen Längennullpunkt.

| Messreihe | F20 → F21 in englischen Zoll | Abstand entlang des Gangs |
| --- | --- | ---: |
| Smyth, West | 1002,7 → 1049,3 | 1.183,64 mm |
| Smyth, Ost | 997,4 → 1033,6 | 919,48 mm |
| Petrie, West | 1127,71 → 1174,22 | 1.181,354 mm |

Die Stellen nach dem Komma ergeben sich aus der Umrechnung mit 25,4 mm/Zoll. Smyths Westmaß übertrifft sein Ostmaß rechnerisch um 264,16 mm. Am Westrand unterscheiden sich die beiden Kampagnen um nur 2,286 mm. [Petries Originaldruck, § 35, S. 56](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=95) führt in dieser Tabelle nur die Westseite des Bodens. Die Ostangaben betreffen Wand und Decke. Smyths Angaben stammen aus der [Übertragung in GIZA, Band II, S. 13](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/gang.md). Eine unabhängige Bestätigung des Ostmaßes steht aus.

### Aufnahme und Auswertung

1. Eine rechtmäßig nutzbare, datierte Aufnahme mit sichtbaren Rändern und separat vermessenen Marken suchen. Objektivverzeichnung vorher korrigieren. Ist die Bodenfläche beschädigt oder deutlich uneben, die betroffenen Stellen in 3D vermessen. Eine einzige Ebenenabbildung reicht dort nicht.
2. Mindestens vier über die Ebene verteilte Passpunkte und mindestens einen weiteren, vorab zurückgehaltenen Prüfpunkt festlegen. Mehrere Prüfpunkte in der Nähe beider Ränder sind besser. Die historischen Werte und die Fugen selbst bleiben aus der Anpassung heraus. Messunsicherheit und Abbruchgrenze vor der Auswertung protokollieren.
3. Zwei Personen markieren unabhängig und ohne Kenntnis der Sollwerte die Schnittpunkte beider Fugen mit zwei festen, achsparallelen Messlinien am West- und Ostrand. Parallele Risse und verdeckte Stellen kennzeichnen. Bei unklarer Zuordnung die Messung offenlassen.
4. Die Bildpunkte mit dem [Werkzeug](../../tools/giza_joint.py) auf den schrägen Boden übertragen. Der Algorithmus bestimmt eine projektive Abbildung mit normalisierter direkter linearer Transformation. Er verwirft doppelte Marken, instabile Geometrie, Extrapolation, vertauschte Reihenfolgen und zu große Abweichungen. Die Prüfpunkte gehen nie in die Anpassung ein.
5. Die Ergebnisse pro Person und Aufnahme getrennt dokumentieren. Zusätzlich die Marken innerhalb der vorher geschätzten Ablesefehler versetzen und die Längen erneut berechnen. Erst dann West minus Ost mit Smyths Wert vergleichen. Ein kleiner Fehler am Prüfpunkt allein genügt weder zur Identifikation der Fugen noch zur Bestimmung der Messunsicherheit.

### Lokal nachrechnen

Aus dem Repo mit Python und NumPy starten. Das frei erfundene Beispiel ergibt West 1.400 mm, Ost 1.200 mm und eine Differenz von 200 mm. Es enthält keine Aufnahme von Cheops.

```sh
python -m tools.giza_joint --demo
python -m tools.giza_joint --example > beispiel.json
python -m tools.giza_joint < beispiel.json
python -m unittest discover -s tests -p 'test_pyramids_joint.py'
```

Für eigene, lokal aufbewahrte Daten alle Marken ersetzen und `origin` von `synthetic` auf `unverified` setzen. Jede Zeile in `fit` oder `holdout` enthält `[u_px, v_px, x_m, y_m]`. Bildkoordinaten und Bodenkoordinaten müssen jeweils denselben Bezug haben. Auf der geneigten Ebene wächst x nach Osten und y den Gang hinab. In `F20` und `F21` stehen je `W` und `E` als Bildpunkte `[u_px, v_px]`. Alle Prüf- und Fugenmarken müssen innerhalb der von den Passpunkten aufgespannten Fläche liegen.

`limit_mm` begrenzt sowohl den größten Punktfehler auf dem Boden als auch die seitliche Abweichung zwischen F20 und F21 je Messlinie. Die 5 mm im Beispiel gelten nur für diesen Rechentest. Die Ausgabe enthält Einzelabweichungen, seitliche Abweichungen in der Reihenfolge West, Ost sowie beide Längen und ihre Differenz. Die Unabhängigkeit der Marken und den Zustand des Bodens müssen die Untersuchenden prüfen.

## Dahschur · Was verrät ein fast quadratischer Umriss?

Die GeoJSON-Dateien von Pleiades nach OpenStreetMap liefern geschlossene Linienzüge mit je vier Ecken. Die Seiten wurden näherungsweise in der lokalen Tangentialebene des WGS84-Ellipsoids am jeweiligen Referenzpunkt berechnet. Dazu Längendifferenzen im Bogenmaß mit dem Querkrümmungsradius und dem Kosinus der Breite multiplizieren, Breitendifferenzen mit dem Meridianradius. Die Länge ergibt sich aus dem Satz des Pythagoras.

| Kartierter Ort | Referenzpunkt in Grad Nord, Ost | Kurze und lange Seite | Verhältnis lang / kurz |
| --- | --- | ---: | ---: |
| [Knickpyramide](https://github.com/ryanfb/pleiades-geojson/blob/f01e0bde22b7aa3e2f04215d0fcc24c0d5fc1ffe/geojson/412852518.geojson) | 29,7902357 · 31,20946815 | 178,2 und 179,5 m | 1,007 |
| [Rote Pyramide](https://github.com/ryanfb/pleiades-geojson/blob/f01e0bde22b7aa3e2f04215d0fcc24c0d5fc1ffe/geojson/412852520.geojson) | 29,8085513 · 31,20624445 | 206,3 und 213,5 m | 1,035 |

Beide Kartenskizzen liegen nahe am Quadrat. Die Genauigkeit der zugrunde liegenden Zeichnung ist unbekannt. Um den Knick zu erkennen, brauchen wir unabhängig vermessene Höhenprofile. Auf allen vier Seiten je ein Modell mit einheitlicher Neigung und eines mit Neigungswechsel vergleichen. Prüfen, ob der Unterschied bei gröberem Raster bestehen bleibt und an der Roten Pyramide ausbleibt.

Ein anderer Maßstab ist die **Bohrung B34** im Umland. [Bebermeier et al. 2011, Tabellen 2 und 12](https://www.researchgate.net/publication/288102190_Analysis_of_Past_and_Present_Landscapes_Surrounding_the_Necropolis_of_Dahshur) nennen WGS84 / UTM 36N, Ost 328.437 m, Nord 3.296.226 m, acht Schichten bis 7,05 m Tiefe und grauen Ton ab 5,96 m. Die Tiefen gelten nur am Bohrpunkt. Sie beschreiben weder die absolute Geländehöhe noch das Fundament einer Pyramide.

## Aguada Fénix · Erkennt die Suche auch ein flaches Bauwerk?

[Inomata et al. 2020, S. 531](https://doi.org/10.1038/s41586-020-2343-4) beschreiben ein etwa 1.413 × 399 m großes Plateau, das 10 bis 15 m über seine Umgebung ragt. Für die Suche nach Pyramiden ist es ein Gegenbeispiel. Für die Suche nach großen Plattformen ist es ein bekannter Positivfall.

- [LiDAR des mittleren Usumacinta](https://portal.opentopography.org/datasetMetadata?otCollectionID=OT.042022.32615.1), T. Inomata, NCALM, OpenTopography, [DOI 10.5069/G95B00NF](https://doi.org/10.5069/G95B00NF), CC BY 4.0. Aufnahme im Juni 2019, veröffentlicht 2022. Das Raster hat 0,5 m Zellweite, die Punktwolke führt Bodenpunkte als Klasse 2. Die Koordinaten beziehen sich auf WGS84 / UTM 15N (EPSG 32615), die Höhen auf das Ellipsoid IGS-08, Epoche 2019,4458.
- Die [Ortsmarke](https://mapcarta.com/N7539076674) bei 17,80532° N und 91,14111° W dient zur Orientierung. Für ein Gitter von ±0,010° um diese Marke in Schritten von 0,001° liegen alle 441 Prüfpunkte innerhalb beider veröffentlichten Gebietsgrenzen für [Punktwolke](https://github.com/OpenTopography/Data_Catalog_Spatial_Boundaries/blob/9b324a3d0c75bb3863c6b1ad3e61bbf0671234b7/OpenTopography_Point_Cloud_Lidar/MX19_Inomata.geojson) und [Raster](https://github.com/OpenTopography/Data_Catalog_Spatial_Boundaries/blob/9b324a3d0c75bb3863c6b1ad3e61bbf0671234b7/OpenTopography_Raster/MX19_Inomata.geojson). Diese Prüfung der Polygone sagt nichts über lokale Datenlücken oder Höhen aus.
- Als Nächstes Bodenpunkte und Lücken prüfen, dann Längs- und Querprofile mit gleich großen, vorab ausgewählten Nachbarflächen vergleichen. Das Raster schrittweise vergröbern. Pro Auflösung dokumentieren, wann der Detektor das Plateau verliert oder es als Pyramide einstuft. Ein Höhenraster und ein Radarbild messen verschiedene Eigenschaften. Die Übertragung auf Magellan bleibt ein eigener Versuch.
