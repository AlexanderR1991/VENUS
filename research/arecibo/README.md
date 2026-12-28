# Maxwell Montes · Arecibo, August 2015

Das Arecibo-Observatorium hat den Bereich von A3 mit Radar von der Erde aus erfasst. Der Ausschnitt ist auf die nominelle Mitte des Magellan-Felds zentriert (65,13706° N, 6,32226° O). Die Orientierung ist Norden oben, Osten rechts.

![Umgebung von A3, etwa 241 × 161 km](maxwell.png)

Die breiten hellen Bänder links im Bild lassen sich über viele Kilometer verfolgen. Der kleinere Ausschnitt unten zeigt die **Mitte** desselben Bildes mit rund 29 × 29 km. Jede Zelle entspricht einem Kilometer im Kartenraster. Die effektive Auflösung ist gröber als der Rasterabstand.

![Arecibo-Karte, 29 × 29 Rasterzellen](a3.png)

[Magellan A3 zum Vergleich](../PIA00149-A3.jpg) · [PDS-Kartensatz](https://pds-geosciences.wustl.edu/missions/venus_radar/venus_radar_level2.htm) · [Projektion und Auflösung](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/document/venus_radar_maps_user_guide.pdf)

Das Feld liegt bei Spalte 11390 und Zeile 2480 (ab 0 gezählt, gerundet). Die Kartenprojektion liefert eine ungefähre Zuordnung. Unterschiedliche Blickrichtungen, Relief und Lagefehler können Details gegenüber Magellan verschieben. Das ist eine Sichtprüfung. Eine Bestätigung der beiden Verschiebungsmuster oder der Form im markierten Teil des Magellan-Bildes steht aus.

## Daten und Wiedergabe

B. A. Campbell, Smithsonian Institution · Arecibo Observatory · NASA Planetary Data System, Venus Radar Level 2. [Nordkarte 2015, OCP, TIFF](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_2015_north_ocp_tiff.tif) (240 MB) · [PDS4-Label](https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/browse/venus_2015_north_ocp_tiff.xml). Aufnahme vom 10. bis 16. August 2015. Das TIFF ist die vom Archiv logarithmisch skalierte 8-Bit-Ansicht. Beide Ausschnitte verwenden dieselbe lineare Grauwertspreizung von 115 bis 247. Keine Nachzeichnung, Schärfung oder Interpolation der Helligkeiten. Die Projektion übernimmt für jeden Punkt im lokalen Kilometerraster den nächstliegenden Bildwert. Das Hochland kann das Radarbild gegenüber der idealisierten Kugel verschieben.

Aus diesem Verzeichnis mit Node.js 22 oder neuer und curl ausführen. Das Skript liest nur die benötigten Bytebereiche und schreibt die beiden PNGs.

```sh
node ../../tools/arecibo.mjs
```
