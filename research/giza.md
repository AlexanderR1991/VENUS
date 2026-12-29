# Gizeh · Wo müsste das dritte Quadrat liegen?

**In keinem der sieben untersuchten Gebiete erreichte die Anordnung die Schwelle.** Im ersten Lauf erhielt das Paar in Alpha Regio die höchste Wertung. Am vorhergesagten Ort des kleinen Quadrats war der Kantenwert mit 0,110 sogar schwächer als an seinem Spiegelort mit 0,297.

![Maßstäbliche Anordnung. Zwei große Quadrate legen einen dritten Ort oberhalb der Verbindungslinie fest. Unterhalb liegt der Spiegelort.](giza.svg)

[Prüfplan und Änderungen](../docs/giza-plan.md) · [Messwerte und Koordinaten](giza.json) · [Suchverfahren](../tools/giza_geometry.py) · [Sieben Originalgebiete](../atlas/registered.json)

**[Weiter zu Gizeh 02 · Wo endet eine Kante?](giza-edges/README.md)** Sechs zusätzliche Radarstreifen, eine Gegenprobe in 56 Teilfeldern und ein Versuch mit teilweise verblassten Konturen.

[Hans Jelittos Vergleich von Pyramiden und Planeten](jelitto/rechnung.md) betrachtet andere Größen. Der hier beschriebene Suchlauf prüft nur die Lage und die Größe dreier Quadrate im Radarbild.

## Zwei fast gleiche Schritte

Nimmt man die Grundseite der **jeweils ersten** Pyramide als Einheit, ergeben sich aus den historischen Achsmaßen zwei fast gleiche Werte.

| Zwischen den Mittelpunkten | Abstand | Bezugsseite | Abstand / Seite |
| --- | ---: | ---: | ---: |
| Cheops → Chephren | 486,88 m | 230,35 m | 2,113665 |
| Chephren → Mykerinos | 453,98 m | 215,26 m | 2,108944 |

Der Unterschied beträgt **0,224 %** bezogen auf den Mittelwert. Das beschreibt die Messdaten. Ob jemand diese Beziehung plante, ist unklar. [Petrie selbst hielt eine geplante Verbindung der Mittelpunkte für unwahrscheinlich](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=164). Die drei Seitenlängen stammen aus den [§§ 25](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=82), [66](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=136) und [80](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=150). Für Mykerinos fehlte die Nordseite. Gerechnet wurde vor dem Runden, mit den [Werten aus GIZA 07](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json).

**Die Vorhersage.** Man geht von A nach B. In B dreht man die Richtung um 11,46° nach links und geht noch 93,24 % der ersten Strecke. Dort muss C liegen. Die Seitenlängen A, B und C verhalten sich wie 1 zu 0,9345 zu 0,4580. Als Kontrolle drehen wir um denselben Winkel nach rechts. Nur der Mittelpunkt wird gespiegelt. Die Quadratseiten bleiben parallel. Abstand, Knick und Größen ergeben zusammen eine Schablone. Die fast gleichen Schritte zählen nicht als zusätzlicher unabhängiger Beleg.

In Bildkoordinaten (rechts, unten) mit $u=B-A$ und $R(x,y)=(-y,x)$ lautet dieselbe Vorhersage

$$C=B+0{,}91383237\,u-0{,}18527191\,R(u).$$

## Was die Radarfenster zeigen

Der erste Suchlauf prüfte **196.775** mögliche Paarlagen einschließlich eng benachbarter Varianten. Er legte pro Gebiet genau ein Paar anhand seiner beiden Kantenwerte fest. Erst danach wurden C und der Spiegelort gemessen. Keine Verschiebung oder Drehung zur Verbesserung des dritten Wertes. Die globale Vorauswahl hatte das gesamte Bild gesehen. Es handelt sich um eine explorative Prüfung an bekannten Bildern.

| Gebiet | Paarprüfungen | Schwächerer Wert A/B | C | Spiegelort |
| --- | ---: | ---: | ---: | ---: |
| Maxwell Montes | 28.988 | 0,376 | 0,035 | 0,087 |
| Danu Montes | 25.630 | 0,494 | 0,204 | 0,058 |
| Eistla Regio | 25.398 | 0,441 | 0,126 | 0,047 |
| Jeanne | 33.027 | 0,474 | 0,198 | 0,068 |
| Adivar | 28.115 | 0,458 | 0,014 | 0,055 |
| Maat Mons | 28.168 | 0,468 | 0,187 | 0,016 |
| Alpha Regio | 27.449 | 0,518 | 0,110 | 0,297 |

Kein A/B-Paar erreichte 0,70. Auch in den Gegenblicken bei Adivar und Maat Mons fiel die Messung an den unveränderten Positionen unter die Schwelle. Für die anderen fünf Gebiete gibt es im Atlas keinen solchen Vergleich. Die Messung gilt jeweils für das stärkste ausgewählte Paar. Eine vollständige Durchmusterung aller möglichen Dreiergruppen war das nicht.

## Wie gut findet der Algorithmus bekannte Anordnungen?

In Kopien der Bilder erhielten A und C einen Helligkeitszuschlag und B einen Abzug oder umgekehrt. Die Grauwerte blieben zwischen 1 und 255. Alle Originalbilder blieben unverändert. Wir prüften zusätzlich Kopien mit denselben A- und B-Positionen, aber ohne C. Ein Paar zählt als wiedergefunden, wenn beide Kantenwerte mindestens 0,70 erreichen und die Mittelpunkte höchstens 15 % der A-Seite abweichen. Für C gilt die gleiche Schwelle und eine Lagetoleranz von 15 % seiner eigenen Seite.

| Eingesetzte Dreiergruppen | Änderung in Graustufen | Erster Test | Erweitert |
| --- | ---: | ---: | ---: |
| Erste sieben Anordnungen | 85 | 3/7 | 7/7 |
| Zweite Serie | 85 | 0/7 | 6/7 |
| Zweite Serie, schwächer | 40 | 0/7 | 6/7 |
| Dritte Serie, neue Positionen | 85 | 2/7 | 7/7 |

In den 21 Kontrollen ohne C fand der erweiterte Filter 21 eingesetzte Paare und meldete **keine vollständige Dreiergruppe**. Die Erkennung künstlicher Quadrate auf diesen Hintergründen ist ein Funktionstest. Er simuliert weder Radarstreuung noch Erosion. Die dritte Serie prüft neue Größen und Lagen auf denselben sieben Hintergründen. Daraus lässt sich keine Trefferquote für die Venus ableiten.

**Was sich änderte.** Kleine Fehler in A und B verschieben die vorausberechnete Lage von C. Außerdem passten einige Größen schlecht ins erste Suchraster. Die Erweiterung prüft zusätzliche Größen und beide Reihenfolgen der großen Quadrate. Sie verfeinert nur A und B anhand der Kanten. C und der Spiegelort bleiben reine Vorhersagen. In den sieben Originalgebieten kamen 2.490 Paarprüfungen hinzu. Auch bei dieser nachträglichen Auswertung erreichte keine Anordnung die Schwelle. Im zweiten Radarbild von Maat Mons fehlt für das verfeinerte Paar ein vollständiger Messbereich bei A. Dieser Gegenblick ist im Protokoll als unvollständig markiert.

[Erster Lauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52387630193) · [Genauere Mittelpunkte](https://github.com/AlexanderR1991/VENUS/actions/runs/52387904865) · [Zusätzliche Größen](https://github.com/AlexanderR1991/VENUS/actions/runs/52388330223)

## Eine einzelne Pyramide · was leisten π und der Goldene Schnitt?

Für die rekonstruierte Cheopspyramide liefern die Maße von Petrie mit Höhe $h$ und Grundseite $b$ das Verhältnis $r=h/b≈0{,}63691$. Daraus folgen für eine gerade quadratische Pyramide zwei auffällige Zahlen.

| Größe | Formel | Cheops |
| --- | --- | ---: |
| Grundumfang durch doppelte Höhe | $2/r$ | 3,14017 ≈ π |
| Höhe einer Seitenfläche durch halbe Grundseite | $\sqrt{1+4r^2}$ | 1,61945 ≈ φ |

Beide Zahlen hängen von **derselben** Proportion ab. Wer sie einzeln als Belege wertet, zählt dieselbe Information doppelt. Eine Absicht lässt sich daraus nicht ableiten.

Der Modus `--kind dem` gibt bei bereits passenden Höhenformen mit ausdrücklich in Metern ausgewiesener Höhenachse ein `giza_profile` aus. Es enthält geschätztes Relief geteilt durch Grundseite, den daraus folgenden Flankenwinkel und die Differenzen zu Cheops (0,63691), Chephren (0,66833) und Mykerinos (0,61730). Verwendet wird die erste Höhenrekonstruktion des [Messbuchs](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json). Dieser Vergleich ändert die Auswahl der Höhenformen nicht. Geprüft wurde er mit einem künstlichen Höhenraster. Die sieben Radarbilder liefern dafür keine Höhenmessung.

## Was der Filter misst

- **Bilddaten.** Das Programm prüft die Rohwerte der PNG-Dateien gegen die registrierten Prüfsummen. Es mittelt Spalten flächengewichtet mit dem Kosinus der mittleren Breite. Zellen mit einem Beitrag aus einer Datenlücke und unvollständige Prüfflächen werden ausgelassen. Die geografischen Positionen im Protokoll dienen zum Wiederfinden im Kartenraster.
- **Größe.** Im [FMAP-Raster](https://pds.nasa.gov/ds-view/pds/viewDataset.jsp?dsid=MGN-V-RDRS-5-DIM-V1.0) von nominell 75 m belegen Cheops und Mykerinos in Originalgröße rund 3,1 und 1,4 Rasterzellen. Wir suchen vergrößerte Kopien mit nominell 3,6 bis 12 km für A und 1,65 bis 5,50 km für C. Die genaue Größe folgt aus dem gefundenen Paar. Die Rasterweite ist keine Ortsgenauigkeit.
- **Kanten.** An 13 Punkten je Seite misst der Filter Helligkeitsunterschiede innen gegen außen. Bei Abständen von 5 und 15 % der Seitenlänge zur Kante ist die gewichtete Differenz $d=(3\Delta_{5}-\Delta_{15})/2$. Ein linearer Helligkeitsverlauf fällt dadurch weg. Der Betrag des Mittelwerts von $d$, geteilt durch $\sqrt{\mathrm{Mittel}(d^2)+100}$, bewertet gleichgerichtete Kontraste. Der Zusatz entspricht 10 Graustufen im quadratischen Mittel. Von vier Seiten zählt die schwächste.
- **Entscheidung.** A, B und C müssen einzeln mindestens 0,70 erreichen. Die Schwelle ist heuristisch, der Wert ist keine Wahrscheinlichkeit. Ein künftiger Treffer bräuchte einen zweiten Radarblick und geeignete Höhendaten für den [Einzelobjekt- und Höhenvergleich](pyramids.md). Rechtwinklige Brüche [kommen auf der Venus natürlich vor](https://science.nasa.gov/photojournal/venus-ovda-regio-2/). Radarverkürzung, Überlagerungen und Mosaiknähte können die Geometrie im Bild ändern.

## Reproduzieren

Im Repository mit Python 3.11. Der [automatische Vergleich](../.github/workflows/giza.yml) nutzt dieselben Paketversionen.

```bash
python -m pip install numpy==1.26.4 Pillow==11.3.0 scipy==1.15.3
python -m unittest discover -s tests -p "test_giza*.py" -v
python -m tools.giza_pilot --check research/giza.json
```

Für die [Stapelverarbeitung](pyramids.md#eigene-szenen) gibt es den Modus `--kind giza`. Dafür in einer eigenen Umgebung `requirements-scan.txt` installieren. Ein lokal entzerrtes 8-Bit-Radarbild pro Datei, Nord oben und quadratische Pixel. Die Option `--nodata 0` markiert Nullen als Lücken und ist nur für entsprechend kodierte Daten geeignet.

```bash
python -m tools.pyramid_scan --kind giza --nodata 0 --out anordnung.jsonl szene.tif
```

Pro Eingabedatei wird eine einzige Szene ausgewertet. Beide Bildmaße müssen in `--tile` passen (Vorgabe 2048, höchstens 4096). Die Suchstufen sind fest, `--max-side` bleibt bei 160. `hits` enthält nur den vorab festgelegten Test. Unter `giza.coarse` und `giza.refined` stehen die beiden Ergebnisse samt Spiegelort, auch bei Unterschreiten der Schwelle. `null` bedeutet fehlende Auswertbarkeit. Eine Übereinstimmung in einer anderen Projektion oder bei einem anderen Sensor muss eigenständig geprüft werden.

### Eine historische Verbindung zur Venus

In [§25 auf Seite 43](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=82) erwähnt Petrie einen Stab, den die Expedition zum Venustransit von 1874 auf der Cheopspyramide errichtet hatte. Er bezog ihn in seine Vermessung ein. Das verbindet zwei Messkampagnen des 19. Jahrhunderts. Über den Zweck der Pyramide sagt es nichts aus.
