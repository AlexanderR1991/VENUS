# Folgeversuch 02 · West und Ost

**Vor der Auswertung festgelegt.** Je acht neue, räumlich getrennte 28,8-km-Felder westlich und östlich von Maxwell Montes und Alpha Regio. Sie liegen in derselben Breitenzone wie die ersten Fenster. Ein Abstand von mindestens 64 nominellen Pixeln (rund 4,8 km auf der mittleren Breite) trennt sie seitlich vom Ausgangsbild. Die alten Vergleichsstreifen liegen nördlich bzw. südlich. Der Download bestätigt die Orientierung über die Prüfsumme des alten Mittelteils und verwirft ihn anschließend.

| Ausgangspunkt | Verschiebung 1 | Verschiebung 2 |
| --- | --- | --- |
| Maxwell Montes A3 | 81° · 4,950 km | 168° · 4,800 km |
| Alpha Regio B3 | 51° · 5,625 km | 114° · 4,500 km |

In jeder der 32 neuen Flächen sollen bei beiden Verschiebungen die normierten Autokorrelationen bei halbem, einfachem, anderthalbfachem und doppeltem Abstand die Vorzeichenfolge −, +, −, + zeigen. Der ursprüngliche Filter hat Vorrang. Wir weisen das Ergebnis mit dem zweiten Filter zusätzlich aus. Ein einziger fehlender Rohwert sperrt das betreffende Feld. Wir suchen weder einen besseren Winkel noch einen anderen Abstand. Die Fenster stammen aus demselben Linksbildprodukt und sind nicht als unabhängige Missionen zu verstehen.

Getrennt davon prüfen wir die vier Streifen mit dem unveränderten [Formfilter](../pyramids.md) auf quadratische Umrisse mit vier unterschiedlich hellen Dreiecksflächen in der Größenklasse 1,5 bis 12 km. Die Anzeige eines Kandidaten wäre kein Nachweis eines Bauwerks. Für beide Tests bleiben Auslassungen und gescheiterte Übertragungen erhalten.

## Ergebnis · 0 von 28 vollständig auswertbaren Feldern

Vier der 32 Felder enthalten fehlende Radarwerte. Alle vier liegen westlich von Maxwell Montes. In keinem der 28 vollständigen Felder tritt die vorab festgelegte Kombination auf. Das gilt auch beim zweiten Filter. Einzelne Richtungen erfüllen die Vorzeichenfolge, ohne dass die andere Richtung im selben Feld mitzieht.

| Streifen | Vollständig | Nur Richtung 1 | Nur Richtung 2 | Beide |
| --- | ---: | ---: | ---: | ---: |
| [Maxwell West](PIA00149-A3-W.png) | 4/8 | 2 | 0 | 0 |
| [Maxwell Ost](PIA00149-A3-E.png) | 8/8 | 1 | 0 | 0 |
| [Alpha West](PIA00147-B3-W.png) | 8/8 | 0 | 2 | 0 |
| [Alpha Ost](PIA00147-B3-E.png) | 8/8 | 1 | 1 | 0 |

Die Tabelle zeigt den ursprünglichen Filter. Die PNG-Dateien bewahren die unveränderten Rasterwerte. Bei hohen Breiten ist die Ost-West-Ausdehnung auf dem Bild gedehnt. Für die Messung rechnen wir jede Zeile auf die mittlere Breite des Ortes um. Positionsangaben in der Datei verwenden positive Ostlängen.

Im getrennten Formtest lieferte keiner der vier kontinuierlichen Radarstreifen einen Kandidaten. Dabei gelten die Masken des Formfilters pro Suchposition. Dieser Test wertet gültige Bereiche auch dann aus, wenn eine andere Stelle des Streifens eine Lücke aufweist. Schwache Kontraste, Datenlücken und begrenzte Auflösung bleiben wesentliche Einschränkungen.

Die [ersten acht Vergleichsfelder](../holdout.json) zeigten ebenfalls keine gemeinsame Fortsetzung. Damit sind für die zwei Ausgangsmuster **36 auswertbare Kontrollfelder ohne gemeinsame Wiederholung** dokumentiert. Die Flächen sind räumlich getrennt, entstammen aber demselben FMAP-Produkt. Wir haben keine globale Häufigkeit geschätzt.

## Nachvollziehen

Unter Python 3.11 im Projektstamm ausführen. Die Prüfung verwendet nur die vier mitgelieferten Streifen. Die Option `--download` lädt die betreffenden Zeilen erneut aus dem USGS-Archiv, prüft den verworfenen Mittelteil auf Bytegleichheit und schreibt Dateien und Messprotokoll neu.

```sh
python -m pip install -r requirements-scan.txt scipy==1.15.3
python -m tools.east_west
python -m unittest discover -s tests -p test_east_west.py
```

[Ergebnisse je Feld](results.json) · [Code](../../tools/east_west.py) · [Erster Lauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52388122594) · [USGS-FMAP](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m)
