# T13 · Hält die Form einem zweiten Blick stand?

**Nur im Rechtsblick.** Östlich von Tellus Tessera überschreitet eine Stelle knapp die Schwelle für eine quadratische Form mit vier dreieckigen Flächen. Am selben Ort im Linksblick verschwindet der Kontrast zwischen den Dreiecken fast vollständig. Die Aufnahme liefert keinen belastbaren Hinweis auf eine Pyramide oder auf eine frühere Zivilisation.

![T13 in drei Radaransichten ohne und mit Prüfschablone. Die rechte Spalte hat eine Datenlücke.](T13.svg)

Die mintgrünen Linien markieren das getestete Modell. Alle Ausschnitte zeigen 80 × 80 Zellen des lokal breitenkorrigierten Rasters. Die Darstellung spreizt Grauwerte von 50 bis 195 auf Schwarz bis Weiß. Berechnet wurde mit den ursprünglichen Helligkeiten. [Messwerte für T13](T13.json) · [Prüfung im Code](../../tools/pyramid_t13.py)

[Weitere Messreihe am Äquator und bei 10,5° Nord](two-strips/) · 32 zusätzliche Fenster, beide Blickrichtungen und 30 Fenstergrenzen. [Vier weitere Streifen](four-strips/) · 64 Fenster, ein Einzelbildtreffer in N20-03 und ein Vergleich mit dem besten neuen Paar in S45-09. Die folgenden Zahlen beziehen sich auf die ursprüngliche Suche in Tellus, Artemis und den NASA-Bildern.

### Die Stelle wiederfinden

**40,177° N · 88,820° O** im Fenster T13. Mittelpunkt (884,5 / 134,5), Seitenlänge der Schablone 33 Pixel oder rund 2,48 km, Drehung 80,898° im Uhrzeigersinn gegen die Bildwaagerechte. Die Nachkommastellen dienen dem Wiederfinden der Schablone. Sie sagen nichts über die Genauigkeit der Geländeposition aus.

| Messung | Rechtsblick | Linksblick | Stereomosaik |
| --- | ---: | ---: | ---: |
| Formwert am gewählten Ort | 0,66067 | 0,05555 | Datenlücke |
| Kleinster Kontrast benachbarter Dreiecke | 24,63 | 1,11 | – |
| Stützung der schwächsten Außenkante | 22 / 29 | 7 / 29 | – |
| Positionen ab 0,65 in der Nachprüfung | 6 / 25 | 0 / 25 | keine auswertbar |

**Nachprüfung.** Wir verschoben den Mittelpunkt für beide Achsen um −2 bis +2 Pixel (je 75 m), bei unverändertem Winkel und unveränderter Größe. Auch die beste dieser 25 Positionen kommt im Linksblick nur auf 0,1478. Die kleine Umgebung prüft die Empfindlichkeit gegenüber geringen Lagefehlern. Sie war kein Teil der ursprünglichen Auswahl. Im [Stereomosaik](https://astrogeology.usgs.gov/search/map/Venus/Magellan/Venus_Magellan_StereoLook_mosaic_global_75m) liegen einzelne Werte im Zentrum vor. Der für die Prüfung benötigte Rand ist lückenhaft. Alle 25 Positionen bleiben deshalb ohne Bewertung.

Im weiteren Umfeld verlaufen mehrere Bänder über den geprüften Umriss hinaus. Ein Wechsel der Radarblickrichtung verändert die Rückstreuung und kann gegenüberliegende Hänge hervorheben. Auf diesen Bildern lässt sich weder ein geschlossener Baukörper noch seine Höhe bestimmen.

## Was wir neu abgesucht haben

Wir wählten zwei Breitenstreifen nach beidseitiger Datenabdeckung und unterschiedlichen Geländeformen. Jeder Streifen besteht aus benachbarten Fenstern. Pro Fenster haben wir den [Linksblick](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) und den [Rechtsblick](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_right_look_global_mosaic_75m) getrennt durchsucht. Zusammen mit neun weiteren Bildprodukten sind das **121 Suchbilder**. Das zusätzliche Stereofenster diente ausschließlich der Nachprüfung.

| Bereich | Fenster und Ansichten | Geprüfte Pyramidenlagen | Davon im Gegenblick prüfbar | Höchster gemeinsamer Wert |
| --- | ---: | ---: | ---: | ---: |
| [40° N · Tellus und östliches Umland](tellus-run.json) | 24 × 2 | 253.194 | 235.527 | 0,43690 |
| [35° S · Artemis und östliches Umland](artemis-run.json) | 32 × 2 | 288.646 | 287.046 | 0,44828 |
| [NASA/JPL · weitere JPEGs](nasa-run.json) | 9 | 50.620 | – | – |
| **Gesamt** | **121** | **592.460** | **522.573** | **0,44828** |

**Keiner der 522.573 Vergleiche erreicht in beiden Blickrichtungen 0,65.** Die stärkste gemeinsame Ähnlichkeit liegt in A10 bei 34,755° S und 136,826° O. Die Einzelwerte sind 0,48276 und 0,44828. Die nachgeordnete Gittersuche meldet in keinem Suchbild drei regelmäßige Linien je Richtung mit ausreichender Stützung.

- Der nördliche Streifen reicht von 70,91° bis 105,09° O. Nur sein westlicher Teil quert [Tellus Tessera](https://planetarynames.wr.usgs.gov/Feature/5909). Der [USGS-Kartierungsbericht](https://pubs.usgs.gov/of/2006/1263/of2006-1263.pdf#page=23) beschreibt sich kreuzende Rücken und Senken. [Fenster und Prüfsummen](tellus.json)
- Der südliche Streifen reicht von 124,70° bis 167,30° O und quert [Artemis Corona](https://pubs.usgs.gov/sim/3099/). Der [ringförmige Graben und tektonische Brüche](https://science.nasa.gov/photojournal/artemis-corona-c2-midr/) liefern natürliche Vergleichsformen. [Fenster und Prüfsummen](artemis.json)
- Die [neun NASA-Bilder](nasa.json) umfassen unter anderem Sapas Mons, die Krater Somerville und Barton sowie das [verzweigte Bruchnetz bei Hestia Rupes](https://science.nasa.gov/photojournal/venus-complex-network-of-narrow-fractures-near-hestia-rupes-region/). Die JPEGs haben unterschiedliche Maßstäbe und Kompression. Sie dienen einer ergänzenden Bildsuche ohne Übertragung der Pixel in geographische Koordinaten.

## Was sich am Verfahren geändert hat

Die [bisherige Reihenfolge und die Schwellen](../layers/) bleiben gleich. Zuerst werden Pyramidenformen gesucht, danach regelmäßige Gitter. Für jede vorgeschlagene Pyramidenlage mit vollständigen Messwerten prüfen wir jetzt **vor der Aussortierung** die identische Lage im zweiten Raster. Ein Vorschlag kann aus jeder Blickrichtung stammen. Der kleinere Formwert zählt gemeinsam. Eine fehlende Zelle im erforderlichen Umfeld sperrt den Vergleich. Für Gitter werden wie bisher Treffer und die beste verworfene Lage je Bild nachgeprüft.

Eine Lage kombiniert Ort, Größe und Winkel. Dasselbe Gelände kann mehrfach eingehen. Die Zähler sind weder eine Zahl unabhängiger Objekte noch eine Wahrscheinlichkeit. Die Suchgröße für Pyramiden beträgt im FMAP-Raster 1,5 bis 12 km. Kleinere Strukturen und schwach erkennbare Formen können entgehen.

## Reproduktion

Python 3.11 oder 3.12 im Repository-Stamm. Die ersten drei Suchbefehle lesen die [USGS-Quelldaten](../../atlas/sources.json) beziehungsweise NASA-JPEGs und prüfen die SHA-256-Werte. Pro Streifen und Blickrichtung werden 768 zusammenhängende Zeilenabschnitte geladen. Der letzte Befehl nutzt das bereits geladene T13-Paar und liest 156 zusätzliche Zeilenabschnitte des Stereomosaiks. Der Cache liegt in `cache/layers/`. Bei vollständigem Cache entfällt `--download`.

```bash
python -m pip install -r requirements-scan.txt
python -m unittest discover -s tests -p 'test_pyramids*.py' -v
python -m tools.pyramid_pairs tellus --download --jobs 4 --out north.json
python -m tools.pyramid_pairs artemis --download --jobs 4 --out south.json
python -m tools.pyramid_pairs nasa --download --out photos.json
python -m tools.pyramid_t13 --download
```

[Auswertung der Bildpaare](../../tools/pyramid_pairs.py) · [Kontrolltests](../../tests/test_pyramids_pairs.py) · Radarwerte von NASA/JPL und USGS, Mission Magellan.
