# Küsten auf der Venus als Gedankenexperiment

[Globus drehen und Wasser verändern](https://alexanderr1991.github.io/VENUS/#wasser) · [English](https://alexanderr1991.github.io/VENUS/en.html#wasser) · [Plan vor der Radarauswertung](plan.md) · [Alle 389 Messungen](survey.json)

![Heutiges Relief mit einer angenommenen Wassermenge von 310 m globaler Schicht. Farben und Licht sind simuliert.](../../site/media/ocean.png)

**Frage.** Wenn auf dem heutigen Venusrelief Wasser stünde, wo wäre flaches Land in Küstennähe? Häufen sich dort die [drei markierten Radarmuster aus Maxwell Montes](../maxwell-scale/)?

**Kurzantwort.** Bei 310 m globaler Wasserschicht liegen 58,8 % der erfassten Fläche unter Wasser. Nahe der Modellküste erreichen 10 von 102 Radarfeldern den festgelegten Ähnlichkeitswert. Im Inland sind es 3 von 32. Die beobachteten Anteile liegen nahe beieinander. Die Suche liefert keinen Hinweis auf Städte. Frühere Ozeane sind ungeklärt und frühere Landschaften könnten völlig anders ausgesehen haben.

## Zwei Reglergrößen, zwei Raster

Am Globus lässt sich die globale Wasserschicht zwischen 0 und 11.000 m einstellen. Ein Klick auf **Meeresspiegel** wechselt zum Pegel über der Referenzkugel. Der Regler beginnt an der tiefsten gültigen Zelle und endet beim letzten ganzen Meter, den 11.000 m Schicht erreichen. Die Umrechnung erfolgt ohne Zwischenrundung. Erst eine Bewegung des Reglers setzt einen neuen Wert. Eine Zelle auf Höhe des Pegels zählt als trocken.

Das **Vergleichsraster** (2.048 × 1.024) ist die Grundlage der folgenden Tabellen, Messreihen und Forschungsprofile. **Originalraster** lädt auf Wunsch 31,6 MB in acht verlustfrei komprimierten Blöcken. Es verwendet alle 30.773.408 gültigen Werte des USGS-Rasters (8.192 × 4.096, −2.951 bis +11.687 m). Die Gitterweite von 4,64 km am Äquator beschreibt den Abstand der Rasterpunkte. Eine einzelne Höhenmessung erfasste eine größere Fläche.

Der Globus berechnet Wasserfläche, Pegel und örtliche Höhen im gewählten Raster. Die drei Orte bleiben an denselben Koordinaten. Die veröffentlichten Profile zeigen weiterhin ihre ursprünglichen Höhenzellen mit der aktuellen Wasserlinie. Die Küsteneinteilung der 389 Felder bleibt an die ursprünglichen Vergleichsszenarien gebunden. Die getrennte Küstenübung und der Sonnenzeitraffer verwenden das Vergleichsraster.

Im Originalraster liegt der Pegel bei 310 m globaler Wasserschicht bei +829 m (58,7 % bedeckt). Bei 10.800 m bleibt eine Zelle trocken (64,97° N, 0,46° O). Die Detailansicht zeigt die Umgebung dieser Zelle. Bei +11.687 m erreicht der Pegel die höchste gemessene Stelle. Ab +11.688 m sind alle gültigen Zellen überflutet. Die Ein-Meter-Schritte sind Rechenschritte im Modell. Sie beschreiben keine Messgenauigkeit.

[Letzte trockene Zelle im Originalraster](https://alexanderr1991.github.io/VENUS/?punkt=water%3A1&view=1&layers=water&gtdr=8192&regler=niveau&niveau=11687&centre=64.97314,0.46143#wasser) · [Datenaufbereitung](../../tools/water_native.py) · [Prüfsummen](../../site/media/gtdr-v2/manifest.json)

## Wie die Karte entsteht

Die [Magellan-Höhenmessungen, GTDR v2](https://astrogeology.usgs.gov/search/map/venus_magellan_global_topography_4641m) beziehen sich auf einen Radius von 6.051 km. [Aufbereitung](../../tools/collect.py) auf 2.048 × 1.024 Zellen mittels Mittelwert und Gültigkeitsmaske. Die Zeilen liegen rund 18,56 km auseinander. Die Radaraltimetrie mittelt bereits über große Flächen, siehe [GXDR-Handbuch](https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_gxdr/document/gxdr_userguide.pdf). 1.923.317 gültige Zellen repräsentieren flächengewichtet 97,4 % der Oberfläche. Schraffuren markieren Lücken.

Die globale Äquivalentschicht G beschreibt das Volumen pro Fläche. Für eine Rasterhöhe z und die geografische Breite φ bestimmen wir den einheitlichen Wasserpegel h mit

```text
G = Σ cos(φ) · max(0, h − z) / Σ cos(φ)
```

Beide Summen laufen über die gültigen Zellen. Wir nehmen für diese Fläche dieselbe mittlere Wassermenge pro Quadratmeter an wie für den ganzen Planeten. Alle Senken füllen sich bis zur gleichen Höhe, auch wenn sie voneinander getrennt sind. Die Pegel sind Höhen über der Referenzkugel. Schwerefeld, Entwässerung, Erosion, Wolken und Temperatur werden nicht simuliert. [Rechenmodell](../../site/water-model.js) · [Werte](scenarios.json) · [Darstellung](../../site/planet.js)

| Globale Schicht | Pegel | Wasseranteil im gültigen Raster |
| ---: | ---: | ---: |
| 0 m | – | 0 % |
| 10 m | −246 m | 4,6 % |
| 100 m | +364 m | 30,1 % |
| 310 m | +832 m | 58,8 % |
| 500 m | +1.122 m | 71,7 % |
| 700 m | +1.385 m | 79,6 % |
| 1.000 m | +1.745 m | 86,5 % |
| 2.000 m | +2.834 m | 95,3 % |
| 5.000 m | +5.882 m | 99,88 % |
| 11.000 m | +11.884 m | 100 % |

10 und 310 m sind Beispiele aus [ROCKE-3D](https://gmd.copernicus.org/articles/18/5825/2025/). Wir übernehmen nur die Wassermenge. Andere Annahmen über die frühe Atmosphäre führen zu Modellen, in denen sich nie Ozeane bilden, etwa [Turbet et al.](https://arxiv.org/abs/2110.08801). Die anderen Wasserstände dienen dem Vergleich. Das Modell datiert keine Küsten.

## Wo hätten Menschen unter erdähnlichen Bedingungen Platz?

Wir setzen für diese Frage flüssiges Wasser, erträgliches Klima und eine Versorgung mit Trinkwasser voraus. Dafür haben wir hier keine Nachweise. Die Höhenkarte ermöglicht nur einen groben Vergleich von Gelände und Wassernähe. Sie zeigt weder Häfen noch Flüsse oder Baugrund.

Zwischen 60° S und 60° N filtern wir bei 310 m globaler Schicht nach Land 50–250 m über Wasser. In 75 km Umkreis müssen 55–80 % der Zellen trocken und alle gültig sein. Die nächste nasse Rastermitte muss innerhalb von 30 km liegen. Für diese lokale Suche verwenden wir eine ebene Näherung am jeweiligen Breitengrad. Wir sortieren 21.067 passende Zellen nach der Standardabweichung der trockenen Höhen. Wir wählen nacheinander die erste, die zu allen zuvor gewählten mindestens 3.000 km Abstand hält. Gezeigt sind Zellmitten mit positiver Ostlänge. Die Nachkommastellen dienen der Zuordnung.

| Region | Rastermitte | Höhe über Wasser | Nächste nasse Rastermitte | Trockene Zellen | Streuung an Land |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | 52,3° N · 351,7° O | 52 m | 29 km | 74 % | 16 m |
| 2 | 35,9° N · 238,6° O | 67 m | 24 km | 69 % | 18 m |
| 3 | 55,1° S · 16,6° O | 57 m | 19 km | 57 % | 18 m |

**Gegenprobe am Regler.** Bei 340 m liegen alle drei Mittelpunkte noch trocken. Bei 350 m bleibt nur Punkt 2 knapp über Wasser, bei 360 m sind alle drei überflutet. Das zeigt, wie stark die Auswahl von der gesetzten Wassermenge abhängt. Die absolute Messgenauigkeit reicht nicht für eine metergenaue Uferlinie.

## Vergleich im feineren Radarbild

![Links eine Modellküste, rechts Inland. Ausschnitte mit jeweils 19,2 km Breite aus dem linken Magellan-Radarbild.](../../site/media/coast.png)

Die Abbildung zeigt je Gruppe das höchste Ergebnis für Vorlage 1 bei 310 m. Links liegt das Feld bei 35,77° N und 237,28° O, rechts bei 55,29° S und 19,15° O. Angegeben ist die jeweilige Bildmitte, Norden oben. Je Bild wurde der Kontrast vom 1. bis zum 99. Perzentil gestreckt. [NASA/JPL · USGS FMAP Left Look](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m).

Wir haben pro Region ein rund 922 × 58 km großes Band aus acht Radarstreifen geholt. Von 432 getrennten Quadraten mit 19,2 km Kantenlänge sind 389 vollständig. Ein Treffer liegt vor, wenn mindestens eine von drei Vorlagen ihre eigene Schwelle erreicht. Die Schwellen sind die 90. Perzentile der jeweiligen Maxima aus 172 vollständigen Vergleichsfeldern in zehn vorhandenen Streifen. Daraus ergibt sich keine feste Fehlalarmrate für die kombinierte Suche. Das [Protokoll vor der Auswertung](https://github.com/AlexanderR1991/VENUS/blob/e33cb2c7ab376a669bb413f5a1ce3f3576869eb5/research/water/plan.md) beschreibt Drehungen, Größen und Randabstand.

Für jedes Quadrat zählt die Höhenzelle, in der seine Mitte liegt. Wir messen von deren Zentrum zur nächsten gefluteten Rastermitte per Sehnenlänge auf der Kugel. Küste bedeutet trocken und höchstens 30 km Abstand. Inland beginnt oberhalb 75 km. Der Mittelpunkt kann durch die Rasterzuordnung um rund 13 km verschoben werden. Die Entfernung einer einzelnen Form zum Ufer lässt sich daraus nicht ablesen.

| Region bei 310 m | Küste | Inland | Zwischenzone | Wasser |
| --- | ---: | ---: | ---: | ---: |
| 1 | 4 / 55 | – | 0 / 9 | 13 / 65 |
| 2 | 4 / 26 | 0 / 2 | 2 / 32 | 5 / 58 |
| 3 | 2 / 21 | 3 / 30 | 14 / 75 | 1 / 16 |
| Zusammen | 10 / 102 | 3 / 32 | 16 / 116 | 19 / 139 |

Die meisten Inlandspunkte stammen aus Region 3. Dort allein sind es 9,5 % an der Modellküste und 10,0 % im Inland. Das ist eine nachträgliche Aufschlüsselung. Die benachbarten Felder sind räumlich abhängig. Die kleine Vergleichsgruppe erlaubt auch keinen Beleg für Gleichheit.

| Globale Schicht | Küste | Inland | Zwischenzone | Wasser |
| --- | ---: | ---: | ---: | ---: |
| 100 m | 0 / 4 | 47 / 375 | 1 / 10 | – |
| 310 m | 10 / 102 | 3 / 32 | 16 / 116 | 19 / 139 |
| 500 m | 6 / 37 | 1 / 10 | 0 / 29 | 41 / 313 |

Die 389 Radarquadrate und ihre Ähnlichkeitswerte bleiben gleich. Nur ihre Gruppenzugehörigkeit wechselt. Bei den anderen Pegeln sind die Vergleichsgruppen noch kleiner. Künftig sollten neue, gleich große Gruppen je Region und je Geländeart vor der Auswertung festgelegt und zusätzlich aus einer anderen Blickrichtung geprüft werden.

## Zweite Blickrichtung

[Zwei Felder erreichen je zwei Schwellen.](recheck.md) Die Suchfenster überlappen sich stark. Für eines der Felder fehlt das rechte Radarbild, beim anderen wiederholen sich die Ähnlichkeitswerte dort nicht. [Bilder und Messungen öffnen](recheck.md)

## Nachvollziehen

```sh
python -m pip install -r requirements-scan.txt
python -m tools.coast_survey --output /tmp/venus-coast-new
```

Im Stammverzeichnis ausführen. Das Ziel muss neu sein. Die [Auswertung](../../tools/coast_survey.py) liest die Magellan-Ausschnitte über HTTP-Bereichsanfragen. Sie verifiziert die drei Wassermengen unabhängig und schreibt die Messungen und je Vorlage zwei Bildausschnitte im NPY-Format. In [survey.json](survey.json) stehen Quellfenster und Prüfsummen in `tiles`, die Ergebnisse in `rows`. `score` enthält je Vorlage Korrelation, x, y im lokal angepassten 75-m-Raster, Breite und Höhe im 300-m-Raster, Vierteldrehungen und Maßstab. `counts` enthält je Gruppe die Anzahl aller vollständigen Quadrate, die Anzahl mit mindestens einem Treffer und die drei Einzelzahlen. [Vorige Suche in 28 Streifen](../motifs/)
