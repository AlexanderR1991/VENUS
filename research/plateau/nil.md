# Vom Plateau zum Nildelta

**Wo lag das Wasser zur Zeit des Pyramidenbaus?** Die drehbare [Karte in VENUS](../../site/nile.js) zeigt zunächst die heutige Landschaft. Nordwärts führt der Nil aus dem schmalen Tal in die Ebene. Bei Kairo teilt er sich in die beiden Hauptarme Rosetta und Damietta. Gizeh und Zawyet el-Aryan liegen südlich dieser Gabelung am westlichen Talrand.

## Was lässt sich nachmessen?

Die Mündungen liegen auf der Karte bei (−60,56 | −93,50) und (78,13 | −102,58) km. Ihre Luftlinie beträgt im ebenen Modell √(138,69² + 9,08²) ≈ **139 km**. Die [ESA](https://www.esa.int/et/articles/about-us/directorates/earth-observation-programmes/the-nile-delta-and-the-sinai-peninsula) nennt rund 140 km. [Radaraufnahme der NASA](https://science.nasa.gov/photojournal/space-radar-image-of-nile-river-delta-egypt/) zur Orientierung.

Diese Übereinstimmung prüft den regionalen Maßstab. Aus den heutigen Flusslinien allein lassen sich weder der alte Uferabstand eines Bauwerks noch eine beabsichtigte geometrische Anordnung ablesen. Auch die beiden Marker bei Gizeh liegen nur gut vier Kilometer auseinander. Ihre Größe dient der Bedienung.

## Zwei Blicke in die Vergangenheit

- [Sheisha et al., PNAS, 2022](https://doi.org/10.1073/pnas.2202530119) rekonstruierten anhand von Pollen in Sedimenten die Wasserverfügbarkeit am Cheops-Arm bei Gizeh. Ihre Ergebnisse stützen die Möglichkeit, Material zur Zeit der großen Pyramiden auf dem Wasserweg in die Nähe der Baustellen zu bringen.
- [Ghoneim et al., Communications Earth & Environment, 2024](https://www.nature.com/articles/s43247-024-01379-7) fanden mit Radar, geophysikalischen Messungen und Bohrkernen Spuren eines früheren Arms am westlichen Talrand zwischen Lischt und Gizeh. Für diesen rund 64 km langen Verlauf schlagen sie den Namen Ahramat vor.

Beide Arbeiten untersuchen unterschiedliche Ausschnitte und Zeiträume. Ob einzelne Abschnitte gleichzeitig schiffbar waren und wo genau die Ufer zur Bauzeit eines bestimmten Monuments lagen, erfordert lokale Datierungen. Deshalb sind in Türkis nur moderne Hauptläufe eingezeichnet. Eine Verbindung zu Funktion oder Inhalt der Granitwanne in Zawyet bleibt offen.

## Daten und Grenzen des Modells

- **Raum** · Ausschnitt von 336 × 272 km. Lokale Projektion mit konstanter Längenskala. Mit Länge λ und Breite φ in Grad gilt x = (λ − 31,03) × 95,90 km ostwärts und z = (30,60 − φ) × 110,86 km südwärts. Das Raster zeigt halbe Grad. Die Maßstabsleiste misst 50 km in der Kartenebene. Perspektive und Relief beeinflussen die scheinbare Länge am Bildschirm.
- **Orte** · Mittelpunkt der Cheops-Basis aus [GIZA](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/globus.md) bei 29,979180° N und 31,134204° E. [Nördliche Pyramide von Zawyet el-Aryan](https://en.wikipedia.org/wiki/Unfinished_Northern_Pyramid_of_Zawyet_El_Aryan) als ungefähre Standortangabe bei 29,94012° N und 31,15156° E. Der Marker steht für den Fundort und erlaubt keine Vermessung der Wanne.
- **Küste und Wasser** · [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) 1∶10 Millionen, gemeinfrei. Land, Großer Bittersee und [Flusslinien](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-rivers-lake-centerlines/) sind kartografisch generalisiert. Der Ausschnitt enthält die Linien Nile, Rosetta Branch und Damietta Branch. Ihre Enden und ihr gemeinsamer Knoten liefern die Wasserstationen. Nach dem Zuschnitt sind die Linien mit 120 m Toleranz vereinfacht, Küste und See mit 280 m. Koordinaten sind auf 0,01 km gerundet. Bei dieser Auflösung fehlen Nebenarme, Kanäle und kleinere Wasserflächen. Strichstärken sind symbolisch.
- **Gelände** · [Mapzen Terrain Tiles](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md), Terrarium-PNGs von `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/8/{x}/{y}.png`, Spalten 148–151 und Zeilen 104–106. Pro Pixel ergibt sich die Höhe in Metern aus 256 R + G + B/256 − 32768. Werte unter −60 m wurden vor der Gauß-Glättung (σ = 1,25 Pixel) begrenzt. Bilineare Abtastung im Web-Mercator-Kachelraster auf 169 × 137 Punkte im Abstand von 2 km. Meer und Bittersee auf 0 m gesetzt. Die lokale Ein-Byte-Kodierung rundet 7 √(Höhe + 64), die Rückrechnung lautet (Wert/7)² − 64. Das Gelände ist **20-fach überhöht**. Farbverlauf und Schummerung zeigen relative Höhe und Hanglage. Sie erlauben keine Aussage über Landnutzung, Vegetation oder Überflutungen. Der dunkle Sockel ist eine Schnittkante.

### Nachweise

[Mapzen Terrain Tiles attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Global ETOPO1 terrain data U.S. National Oceanic and Atmospheric Administration. Global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey. Processing, colouring and vertical exaggeration by VENUS. No endorsement implied.

| Eingabe | SHA-256 |
| --- | --- |
| [Land 5.1.1](https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip) | `e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc` |
| [Flüsse 5.0.0](https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_rivers_lake_centerlines.zip) | `ded71b01870855ccfe19b51f2ec14c9bb48fae23c0e9f3c11974d426433b5c38` |
| [Seen 5.0.0](https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_lakes.zip) | `0803a06f9c3cb4671d89b68c48b142aad9366ba40f665245e12a913fbc61722a` |
| Terrarium, zwölf PNG-Dateien zeilenweise von Nord nach Süd und jeweils West nach Ost aneinandergefügt | `e3dc5b14a9fb9cda161780b768a45c8c54b1cd132fbab7ec7a598ceb30f8659b` |
