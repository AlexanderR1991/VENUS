# Maxwell Montes · Vergleich in 28 Streifen

### Eine helle Querlinie in Alpha Regio

![Alpha Regio. Übersicht und Detail mit zwei Messpunkten in 4,1 km Abstand](alpha-scale.png)

Die helle Querlinie trifft auf mehrere fast parallel verlaufende Bänder. Rechts bilden zwei davon mit der Querlinie eine eckige Figur. Die markierten Stellen liegen in der Kartenebene **rund 4,1 km** auseinander. Die obere und die untere Begrenzung einer geschlossenen Fläche lassen sich aus diesem Bild nicht zuverlässig bestimmen. [NASA/JPL](https://www.jpl.nasa.gov/images/pia00147-venus-false-color-image-of-alpha-regio/) beschreibt für Alpha Regio mehrere sich kreuzende Systeme von Rücken, Senken und Verwerfungen. Sie bilden von Natur aus vieleckige Muster.

Die Stelle fiel bei einer **zusätzlichen** Suche nach ausgeprägten Linien in den zehn lokalen Streifen auf. Die beiden Punkte wurden anschließend von Hand gewählt. [Zweite Stelle bei Maxwell Montes und Messweg](linien.md) · [Drei ursprüngliche Ausschnitte](../maxwell-scale/)

## Wie viel wiederholt sich?

Für 26 Streifen ließen sich Suchfenster auswerten. Im linken Radarbild fehlten zwei weitere Streifen in Lavinia komplett. Die übrigen enthielten rund **167.650 km²** gültige Rasterwerte vor Abzug der Suchränder. Alle Messungen sind Bildvergleiche. Sie bestimmen weder die Höhe noch den Ursprung eines Objekts.

| Vorlage | Stärkste Bildähnlichkeit | Mitte, positive Ostlänge | Korrelation | Gleich gute oder bessere Zufallsvorlagen |
| --- | --- | --- | ---: | ---: |
| 1 · dunkle Streifen | Lavinia 6 | 60,66652° S, 353,88496° O | 0,625 | 15 / 20 |
| 2 · unterbrochene Bögen | Eistla | 12,17113° N, 8,56298° O | 0,365 | 19 / 20 |
| 3 · kleine Striche | Lakshmi 3 | 30,06932° N, 332,64251° O | 0,876 | 7 / 20 |

Verglichen wird je Vorlage der Höchstwert über die gesamte Suche, einschließlich aller vier Drehungen und drei Maßstäbe. Es gab 15.134.012, 12.534.376 und 16.506.798 auswertbare Fensterpositionen mit Transformationen. Sie überlappen stark. Jede Zufallsvorlage stammt von einer anderen vorab gezogenen Position in Maxwell Montes. Die Größen der drei Vorlagen unterscheiden sich. Die Punktzahlen verschiedener Größen sind nicht direkt vergleichbar.

## Vorlage und bestes Fenster

Links steht die Vorlage aus Maxwell Montes, rechts die jeweils beste Entsprechung. Die farbigen Ecken begrenzen den Vergleich. In Zeile 1 ist die Orientierung gleich, für 2 und 3 wurde die Vorlage um 90° gegen den Uhrzeigersinn gedreht. Norden ist in allen rechten Bildern oben. Alle drei Maxima stammen vom kleinsten getesteten Größenfaktor 0,8. Kleine Ausschnitte können schon mit wenigen Strichen hohe Werte erreichen.

![Vorlagen eins und zwei mit Lavinia und Eistla](others.png)

![Vorlage drei und ein Stück der parallelen Bänder bei Lakshmi](laksh.png)

Die gerade Linie in Lakshmi läuft über die Grenzen des Fensters hinaus. Ein früherer [Treffer westlich von Alpha Regio](atlas.md) lag mit 0,875711 knapp hinter Lakshmi (0,876071). In beiden Fällen tragen kleine Teile größerer Muster zur Übereinstimmung bei.

## Der andere Blick

![Lavinia 3 in zwei Blickrichtungen](lavi.png)

Hier zeigen beide Seiten dieselbe Kartenposition in Lavinia 3 (60,59266° S, 348,07637° O), links im Links- und rechts im Rechtsblick von Magellan. Bei den Streifenmaxima für Vorlage 3 mit Gegenblick ist dies der Fall mit der größten schwächeren Korrelation. Die Werte zur Vorlage betragen 0,851 und 0,465. Für den Gesamtsieger der ersten Vorlage in Lavinia 6 fällt der Wert von 0,625 auf 0,013. Relief und Radargeometrie können die Kontraste stark verändern.

## Drei Ausschnitte zusammen

Der beste gemeinsame Ort liegt bei Adivar. Das mittlere Fenster liegt bei 9,13235° N und 75,77362° O, gedreht um 90° im Uhrzeigersinn, Größenfaktor 0,8. Die drei Einzelwerte betragen 0,308, 0,326 und 0,377. Über alle 8.608.911 möglichen Platzierungen gewinnt die Originalanordnung mit 0,308480 nur knapp vor dem besten Tausch mit 0,307244. Die vertauschten Anordnungen haben teils andere Randverluste. Die Reihenfolge ist kein belastbarer Befund.

![Adivar mit denselben drei Messfenstern im Links- und Rechtsblick](adivisp.png)

**Gegenprobe bei Adivar.** Oben der linke Radarblick, unten der rechte. Dieselben Vorlagen ergeben an denselben Kartenpositionen in der zweiten Aufnahme −0,187, −0,038 und −0,034. Keines der drei positiven Kontrastmuster wiederholt sich dort. Das prüft nur das Bildmuster. Eine andere Blickrichtung kann die Helligkeitsverteilung auch bei unverändertem Gelände umkehren. Die Positionen wurden nach der Auswahl nicht verschoben. [Prüfwerte](checks.json) · [Folgeprüfung](../../tools/motif_check.py)

## Daten und Reproduktion

Die Tafeln zeigen den breitenkorrigierten Magellan-Rasterausschnitt mit lokaler Grauwertspreizung zwischen dem 1. und 99. Perzentil je Bild. Bewertet wurde der gefilterte Kontrast im 300-m-Raster. Die Abbildungen zeigen die zugrunde liegenden Werte im 75-m-Raster. Skalenbalken gelten jeweils für ihr eigenes Bild. Fehlende Werte werden verworfen. Unmarkierte Mosaiknähte können unentdeckt bleiben. Die letzten Stellen der Koordinaten dienen dem Wiederfinden der Rasterfenster.

[Versuchsplan](plan.md) · [Atlaswerte](atlas.json) · [Weitere Gebiete](extension.json) · [Lauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52400548615) · [Datenzugriff](../../tools/motif_data.py) · [Suche](../../tools/motif_scan.py)

Python 3.11 oder 3.12 im Projektstamm. Der erste Lauf liest lokale Daten. Der zweite lädt gezielt Zeilenabschnitte aus dem USGS-Archiv (FMAP, Stand über ETags in atlas/sources.json festgelegt). Für jedes Ergebnisverzeichnis einen neuen Namen verwenden. Die NPY-Dateien enthalten je Beispiel die gerundeten Rasterwerte, bei vorhandener Gegenansicht untereinander. Die Schlüssel max0 bis max2 entsprechen den Vorlagen 1 bis 3 im jeweiligen Lauf.

```sh
python -m pip install -r requirements-scan.txt
python -m tools.motif_scan --directory atlas-suche
python -m tools.motif_scan --fresh --directory erweiterung
python -m tools.motif_check --output gegenprobe
```

NASA/JPL · USGS Magellan FMAP [Left Look](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) und [Right Look](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_right_look_global_mosaic_75m). Die drei neuen Bänder sind rund um die NASA-Bildmitten von [Ovda](https://science.nasa.gov/photojournal/venus-interior-of-ovda-regio/), [Lakshmi](https://science.nasa.gov/photojournal/venus-lineated-plains-in-lakshmi-region/) und [Lavinia](https://science.nasa.gov/photojournal/venus-left-and-right-looking-images-of-lavinia-region/) gewählt. Die Suchstreifen reichen über die Abbildungen hinaus.
