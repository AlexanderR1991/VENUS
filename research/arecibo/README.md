# Maxwell Montes · Fünf Radarkarten von der Erde aus

Das Arecibo-Observatorium hat den Bereich von A3 in fünf Beobachtungsjahren zwischen 1988 und 2020 mit Radar erfasst. Der Ausschnitt ist auf die nominelle Mitte des Magellan-Felds zentriert (65,13706° N, 6,32226° O). Norden ist oben. Die Bilder lassen sich einzeln öffnen.

Links lassen sich mehrere breite, helle Bänder verfolgen. Rechts oben liegt ein dunkler, nach unten gerundeter Bereich. Beide sind über die Jahre wiederzuerkennen. Die dunkle, abknickende Linie im unteren Bilddrittel liegt südlich von A3. Helligkeitsunterschiede können durch Aufnahmegeometrie, Sendeleistung und Bildverarbeitung entstehen. Sie erlauben hier keine Aussage über Veränderungen an der Oberfläche.

| Beobachtungszeitraum (UTC) | Umgebung · 241 × 161 km | Mitte · 29 × 29 km | Label |
| --- | --- | --- | --- |
| 17.–20.06.1988 | [![Maxwell Montes 1988](maxwell-1988.png)](maxwell-1988.png) | [![A3 1988](a3-1988.png)](a3-1988.png) | [PDS](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_1988_north_ocp_tiff.xml) |
| 26.–31.05.2012 | [![Maxwell Montes 2012](maxwell-2012.png)](maxwell-2012.png) | [![A3 2012](a3-2012.png)](a3-2012.png) | [PDS](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_2012_north_ocp_tiff.xml) |
| 10.–16.08.2015 | [![Maxwell Montes 2015](maxwell.png)](maxwell.png) | [![A3 2015](a3.png)](a3.png) | [PDS](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_2015_north_ocp_tiff.xml) |
| 21.–27.03.2017 | [![Maxwell Montes 2017](maxwell-2017.png)](maxwell-2017.png) | [![A3 2017](a3-2017.png)](a3-2017.png) | [PDS](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_2017_north_ocp_tiff.xml) |
| 24.–30.05.2020 | [![Maxwell Montes 2020](maxwell-2020.png)](maxwell-2020.png) | [![A3 2020](a3-2020.png)](a3-2020.png) | [PDS](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_2020_north_ocp_tiff.xml) |

## Wie viel sieht man in A3?

Die rechte Bildspalte zeigt nur die Mitte der jeweils links abgebildeten Karte. Jeder Block entspricht 1 km im Kartenraster. Die effektive Auflösung liegt meist bei 1–2 km und ist 2012 schlechter. Alle fünf Aufnahmen sind mit Arecibo gesendet worden. 2012 empfing das Green Bank Telescope das Echo.

[Magellan A3 zum Vergleich](../PIA00149-A3.jpg) · [PDS-Kartensatz](https://pds-geosciences.wustl.edu/missions/venus_radar/venus_radar_level2.htm) · [Projektion und Auflösung](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/document/venus_radar_maps_user_guide.pdf)

Das Feld liegt bei Spalte 11390 und Zeile 2480 (ab 0 gezählt, gerundet). Die Kartenprojektion liefert eine ungefähre Zuordnung. Unterschiedliche Blickrichtungen, Relief und Lagefehler können Details gegenüber Magellan verschieben. Das ist eine Sichtprüfung. Eine Bestätigung der beiden Verschiebungsmuster oder der Form im markierten Teil des Magellan-Bildes steht aus.

## Daten und Wiedergabe

B. A. Campbell, Smithsonian Institution · Arecibo Observatory · Green Bank Telescope · NASA Planetary Data System, Venus Radar Level 2. Die [OCP-Nordkarten des Archivs](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/) sind logarithmisch skalierte 8-Bit-TIFFs. Die Darstellung verwendet für alle Jahre dieselbe lineare Grauwertspreizung von 115 bis 247. Werte außerhalb dieses Bereichs erscheinen schwarz oder weiß. Keine Nachzeichnung, Schärfung oder Interpolation der Helligkeiten. Die Projektion übernimmt für jeden Punkt im lokalen Kilometerraster den nächstliegenden Bildwert. Die Karten wurden unabhängig nach den Koordinaten ausgeschnitten, ohne nachträgliche Verschiebung zur Anpassung an sichtbare Formen.

Aus diesem Verzeichnis mit Node.js 22 oder neuer und curl ausführen. Das Skript liest nur die erforderlichen Bytebereiche der jeweiligen Karte. Standardeinstellung ist 2015. Als Jahr sind 1988, 2012, 2015, 2017 und 2020 möglich.

```sh
node ../../tools/arecibo.mjs 1988
```
