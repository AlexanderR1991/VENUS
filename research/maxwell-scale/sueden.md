# Maxwell Montes · Was setzt sich südlich fort?

**Rund 93 km südsüdöstlich des kleinen Dreiecks** kreuzt eine knapp sechs Kilometer lange Messlinie sieben dunkle Streifen. Im zweiten Radarwinkel liegen fünf Minima in den sieben erwarteten Fenstern. **Vier davon** liegen höchstens zwei Pixel von der jeweils ersten Messung entfernt. Besonders gut sieht man das an den Stellen 2, 3 und 4 in der Bildmitte.

![Links sieben dunkle Stellen. Im Stereoausschnitt fehlen Nummer 5 und 7. Die zwei Kurven zeigen denselben Messweg im jeweiligen Bild.](suedost.png)

Die kurzen Striche markieren die Breite, über die wir die Grauwerte mitteln. Rechts fehlen zwei Zahlen, weil die Werte dort die Messregel verfehlen. Bei Nummer 1 liegt das Minimum links zwei Pixel hinter der Sollstelle und im Stereobild zwei Pixel davor. Das sind rund 310 m Unterschied. Nummer 6 liegt in Stereo mit 5,08 Graustufen nur knapp über der Schwelle von 5.

## Wie die Stellen zusammenhängen

Die gestrichelte Linie trennt die [lila Ausgangsszene](README.md) von der 57,6 km langen Erweiterung nach Süden. Die hellen und dunklen Bänder setzen sich über die Bildgrenze fort. Im Osten sieht man besonders gut, wie eine helle Kante abknickt und daneben mehrere kürzere, fast parallele Streifen erscheinen.

![Maxwell und die unmittelbar anschließende Fläche mit drei markierten Stellen. Rechts der östliche Ausschnitt aus zwei Radarwinkeln.](suedrand.png)

| Stelle im neuen Ausschnitt | Abstand vom kleinen Dreieck | Was bleibt bei einem anderen Radarwinkel? |
| --- | ---: | --- |
| Südost · 64,246° N, 6,817° O | 93 km | Vier von sieben Minima liegen paarweise innerhalb von zwei Pixeln. Die Einzelabstände im Linksbild reichen von 0,69 bis 1,23 km. |
| Südwest · 64,224° N, 5,393° O | 104 km | Sieben Minima im Linksbild, zwei im jeweiligen Sollfenster in Stereo. Nur eines stimmt paarweise innerhalb von zwei Pixeln überein. Westlich davon liegt eine Datenlücke im Linksbild. |
| Ost · 64,529° N, 6,967° O | 66 km | Fünf kurze Streifen mit kleineren Abständen von 0,69 bis 0,84 km. Drei liegen auch im zweiten Bild an vergleichbarer Stelle. |

**Was für das Raster fehlt.** Bei der [Fünferreihe in A3](reihen.md) lagen die Abstände ebenfalls um einen Kilometer. Verschiebt man im Südosten die Messlinie um nur drei Pixel seitwärts, bleibt auf jeder Seite nur ein eng übereinstimmendes Paar an den sieben Sollstellen. Auch die zwei großräumigen Richtungen aus A3 treten in keinem vollständig belegten Testfeld gemeinsam auf. Die ursprüngliche Kombination aus kleinem Dreieck, unterbrochenen Bögen und „RX“ konnte ich hier nicht wiederfinden. Die lila Einstufung der Ausgangsszene bleibt unverändert.

**Geologische Lesart.** Wiederholte Flanken von Rücken und Rinnen können im Radarbild zu solchen Reihen führen. Je nach Blickwinkel ändern sich die Helligkeit und die scheinbare Lage steiler Flanken. Die Messung erfasst Minima der Rückstreuung. Ob darunter eine Vertiefung liegt, lässt sich daraus allein nicht ableiten. Die nächste Gegenprobe wäre ein nutzbarer Blick von der anderen Seite mit Geländekorrektur. Dafür sind die Stellen 2 bis 4 im Südosten am besten geeignet.

## Weiter westlich · ein Vergleich für das Auge

![Am Übergang zu Lakshmi Planum kreuzen sich Linien in einer hellen Insel im dunklen Gelände.](lakshmi.png)

In der regionalen [Magellan-Aufnahme PIA00241 von NASA/JPL](https://www.jpl.nasa.gov/images/pia00241-venus-lakshmi-planum-and-maxwell-montes/) erscheinen mehrere Rauten nebeneinander. Links und unten enden Linien an der dunklen Ebene. JPL beschreibt ein von Gräben durchzogenes Gebiet, das teilweise mit Lava bedeckt ist. Die dort angegebenen 1 bis 2 km bezeichnen die **Breite** der Gräben. Hier vergleichen wir die Anordnung der Linien. Das Bild liegt weiter westlich und zählt nicht zur südlichen Messfläche. Der gezeigte Detailausschnitt beginnt im 796 × 1000 Pixel großen JPEG bei (162 | 291) und umfasst 231 × 175 Pixel.

<details>
<summary>Daten, Gegenproben und Rechenweg</summary>

### Messfläche

NASA/JPL Magellan SAR · [USGS FMAP](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) · [Linkes und rechtes Mosaik](../../atlas/sources.json) · [Stereomosaik](../../tools/pyramid_t13.py) · [Referenz](../../atlas/registered.json) · [Radarhelligkeit](https://www.lpi.usra.edu/publications/slidesets/venus/slide_6.shtml).

Gezielte Nachprüfung der Maxwell-Szene außerhalb der automatischen Paketzählung. Direkt anschließend an die letzte Zeile der Referenz, ohne Überschneidung. Linkes und rechtes Fenster ab (260095 | 27137), Stereo ab (260095 | 17373). Jeweils 3634 × 768 Quellpixel, getrennt in zwei Bänder von 384 Zeilen. Fenster von 64,72801° bis 64,18260° N, 4,70930° bis 7,29003° O. Im Linksbild sind 2.510.261 von 2.790.912 Werten gültig (89,94 %), in Stereo 2.164.842 (77,57 %), im Rechtsbild keiner. Stereo bietet einen zweiten Einfallswinkel. Der entgegengesetzte Blick fehlt. Das ist eine Datenlücke.

Zeilenweise mit 75² m² × cos(Breite) gewichtet ergeben sich rund 6.770 km² Kartenfläche, davon 6.679 km² mit mindestens einem Messwert und 4.670 km² mit beiden Blickwinkeln. Vorhandene Überdeckungen mit anderen Atlasaufträgen wurden nicht abgezogen. Diese Flächen erhöhen den offiziellen Suchzähler nicht.

### Wiederholung

Mit Python 3.11 im Hauptordner nach Installation der [Abhängigkeiten](../../requirements-scan.txt) `python -m tools.maxwell_south` ausführen. Das [Skript](../../tools/maxwell_south.py) verifiziert die sechs Teilfenster per SHA-256 und wiederholt Formsuche, A3-Test, Zählung und beide Siebenerprofile mit den unten dokumentierten Versätzen. [Prüflauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52860094262). Die Auswahl der Blickversätze, der östliche Bildvergleich und die drei gemeinsam verschobenen Rahmen sind nachfolgend separat dokumentiert.

Die [Pyramidenprüfung](../../tools/pyramids.py) mit lokaler Breitenkorrektur auf 1567 Spalten behielt in beiden verfügbaren Ansichten **null** Kandidaten. Ein Vorschlag im Linksbild fiel vor der Endauswahl heraus. Für die Vergleichsprofile und A3 wurden wie zuvor alle Zeilen flächengewichtet auf 1536 Spalten gebracht. Zellen mit fehlenden Quelldaten blieben ungültig. Die Abbildungen zeigen den Grauwertbereich 108 bis 221. Messwerte stammen aus den ungespreizten Daten. Im Südosten sind es rund 77,1 m je Spalte und 75 m je Zeile. Die Längen sind Kartenabstände. Die Koordinaten dienen zum Wiederfinden im Linksbild.

### Profile und Abstandsvergleich

[Profilregel wie bei A3](reihen.md) mit 30° nach rechts oben, Breite ±7 Pixel, Mindestkontrast 5 zu beiden Seiten in ±6 Pixeln Abstand. Sollstellen bei 0, 13, 26, 39, 52, 65 und 78 Pixeln, jeweils ±2 Pixel Spielraum. Für den Stereoabgleich wird jedes Fenster einzeln gewertet, auch nach einer Lücke. Die engere paarweise Prüfung vergleicht zusätzlich die gemessenen Minima direkt miteinander. Ein Profilursprung ergibt sich aus (864 | 134) + 3z·(sin 30° | cos 30°) + k·(cos 30° | −sin 30°).

| Profil | z, k | Links in Pixeln | Stereo in Pixeln nach Abgleich |
| --- | --- | --- | --- |
| Südost | 222, 27 | 2 · 15 · 24 · 38 · 51 · 64 · 80 | −2 · 15 · 24 · 40 · fehlt · 66 · fehlt |
| Südwest | 90, −723 | −1 · 15 · 28 · 40 · 51 · 64 · 76 | fehlt · 13 · fehlt · 37 · fehlt · fehlt · fehlt |

Anzahl der Starts mit mindestens fünf aufeinanderfolgenden Minima für sieben Sollabstände. Die Startpunkte überlappen stark. Eine einzige Struktur kann mehrere Starts liefern.

| Ansicht | Starts | 10 px | 11 px | 12 px | 13 px | 14 px | 15 px | 16 px |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Links | 283.168 | 10 | 27 | 58 | **50** | 49 | 15 | 7 |
| Stereo | 245.834 | 3 | 19 | 59 | **67** | 61 | 40 | 22 |

Bei 13 Pixeln erreichen zwei Starts links und keiner in Stereo sieben aufeinanderfolgende Minima. Der Kilometerabstand ist im Vergleich mit benachbarten Abständen nicht klar bevorzugt. Die Auswahl der beiden längsten Folgen ist explorativ.

### Gleiche Stelle aus zwei Blickwinkeln

Für jedes Paar wurde der Versatz aus dem umliegenden Gelände bestimmt. Im äußeren Rechteck jeden zweiten Pixel je Achse nehmen, inneres Rechteck samt 14 Pixeln Rand aussparen. Für ganzzahlige Versätze von ±32 horizontal und ±12 vertikal die Pearson-Korrelation bei mindestens 90 % gültigen Vergleichspaaren maximieren. Anschließend die Korrelation im ausgesparten inneren Rechteck auf allen gültigen Pixelpaaren messen. Koordinaten einschließlich beider Grenzen. Versatz vom Linksbild ins Stereobild.

| Ort | Innen x / y | Außen x / y | Versatz x / y | Innen vorher → nachher |
| --- | --- | --- | --- | --- |
| Südost | 1208–1303 / 644–711 | 1080–1360 / 552–754 | −15 / −6 | 0,037 → 0,329 |
| Südwest | 361–456 / 676–743 | 233–513 / 584–754 | −15 / −4 | −0,008 → 0,220 |
| Ost | 1300–1380 / 235–305 | 1210–1490 / 187–379 | −15 / −5 | 0,149 → 0,486 |
| Mitte | 655–732 / 214–256 | 570–850 / 175–376 | −7 / −4 | −0,079 → 0,025 |
| Kurze schräge Striche | 740–795 / 271–308 | 570–850 / 175–376 | −9 / −6 | −0,066 → 0,107 |

Der Südostvergleich ist empfindlich. Verändert man den **horizontalen Blickversatz** um einen Pixel nach links oder rechts, bleibt in beiden Fällen nur ein enges Paar. Die 49 Versätze innerhalb von ±3 Pixeln je Achse ergaben höchstens vier enge Paare. Im Südwesten erhöht ein zusätzlicher Versatz um fünf Pixel nach links die innere Korrelation auf 0,409. Dieser nachträglich optimierte Wert wurde für die Zählung verworfen. Ein einheitlicher Versatz kann Geländeverzerrungen nicht vollständig ausgleichen.

Das horizontale Ostprofil bei y = 280 wurde nach Sichtung gewählt. Links liegen die Minima bei x = 1323, 1334, 1343, 1353 und 1362. Nach Rückverschiebung liegen die ausreichend dunklen Minima in Stereo bei 1324, 1343 und 1354. Die Stelle bei 1335 hat nur 1,6 Graustufen Kontrast. Dies ist eine eigene Sichtprobe mit kleineren Abständen.

### Zwei Richtungen und drei Rahmen

Die [A3-Prüfung](../../tools/correlate.py) verwendet acht feste 384 × 384 Felder je Bild und die beiden Richtungen 81° bei 4,95 km und 168° bei 4,80 km im nominellen 75-m-Raster. Sechs Felder links und eines in Stereo sind lückenlos. Nur die erste Richtung besteht in zwei linken Feldern. Beide zusammen bestehen in keinem Feld.

Die [drei Rahmen der Referenz](README.md) wurden wie im [ersten Versuch](reihen.md) in Viererschritten ohne Drehung über dieselbe korrigierte Fläche verschoben. Unter 24.725 gültigen Platzierungen links ist das beste Tripel der Korrelationen 0,159 · 0,184 · 0,163 bei (+328 | +42). In Stereo sind es 0,216 · 0,162 · 0,217 bei (+312 | +38) unter 11.729 Platzierungen. Maßgeblich ist jeweils die schwächste der drei Korrelationen. Die Werte sind gering und die beiden Mosaike zeigen dasselbe Gelände.

</details>
