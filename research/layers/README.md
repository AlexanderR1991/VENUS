# Pyramiden zuerst · 36 Radarbilder und Kartenfenster

**Keine Stelle erfüllt alle Formkriterien.** Bei 181.179 auswertbaren Kombinationen aus Ort, Größe und Winkel erreichte kein Pyramidenmuster die Schwelle. Auch die Suche nach regelmäßigen Gittern blieb ohne Treffer. Radarhelligkeit allein verrät weder die Höhe eines Objekts noch sein Alter oder seinen Ursprung. Für eine frühere Zivilisation liefern diese Bilder keinen belastbaren Hinweis.

[Messwerte](run.json) · [Datenquellen und Prüfsummen](sources.json) · [Kontrollversuche](recovery.json) · [Suchcode](../../tools/pyramid_layers.py) · [Erster Lauf und Höhenvergleich](../pyramids.md)

![Vier Radaransichten ohne und mit eingezeichneter Prüfschablone. Alle vier unterschreiten den Formwert 0,65.](comparison.svg)

Die mintfarbenen Linien zeigen die **getestete Schablone**. In jeder Spalte steht oben dasselbe Messfeld ohne Linien. Alle vier Ausschnitte verwenden dieselbe lineare Grauskala von 60 bis 210 mit Begrenzung an den Enden. Im Suchlauf bleiben die ursprünglichen Grauwerte erhalten. Die drei FMAP-Ausschnitte sind je rund 4,05 km breit.

## Was knapp aussah

- **[Dickinson, PIA00479](https://science.nasa.gov/photojournal/venus-complex-crater-dickinson-in-ne-atalanta-region/)** · 0,64650. Bei Bildpixel (1008,5 / 1916,5) passt die Helligkeit innerhalb der vier Dreiecke zu wenig zu vier einheitlichen Flächen. Das Motiv ist 23 Pixel breit. Aus dem veröffentlichten JPEG übertragen wir keine Ortskoordinaten.
- **Südlich von Alpha Regio** · 0,64432. Bei 25,3978° S und 3,9617° O, im Fenster PIA00147-B3-external, beträgt der schwächste Kontrast benachbarter Dreiecke 12,89 statt der mindestens geforderten 13 Graustufen. Die geprüfte Seitenlänge von 1,50 km liegt genau am unteren Suchrand. Eine nachträgliche Abfrage im Rechtsblick und im Stereomosaik ergab an dieser Position jeweils nur fehlende Werte. Der Befund bleibt ungeklärt.
- **Lada Terra** · 0,55172 im Linksblick und 0,15985 am gleichen Ort im Rechtsblick. Bei 50,7747° S und 14,4505° O stützen nur 16 von 29 Messpunkten die schwächste Außenkante. Die zweite Ansicht bestätigt das Muster ebenfalls nicht. Bei allen acht neuen Fenstern bleibt der Gegenblick des jeweils besten Pyramidenvorschlags unter 0,19.

Diese Beispiele wurden nach der Suche ausgewählt. Bei vielen Versuchen können Zufallsformen dicht an der Schwelle liegen. Eine abweichende Blickrichtung kann außerdem die Helligkeit derselben Landform verändern. Die Formwerte sind keine Wahrscheinlichkeiten.

## Welche Daten neu sind

| Bestand | Anzahl | Gültige Bildpunkte vor Randabzug | Geprüfte Pyramidenlagen | Gittervorschläge vor Prüfung |
| --- | ---: | ---: | ---: | ---: |
| Vorhandene [FMAP-Fenster](../crossings/) | 20 | 16.563.348 | 58.175 | 18 |
| Neue FMAP-Fenster in Lada Terra | 8 | 9.437.184 | 45.775 | 2 |
| Weitere NASA/JPL-Bildprodukte | 8 | 23.654.820 | 77.229 | 51.935 |

Die acht benachbarten Fenster bilden einen rund 922 × 58 km langen Streifen um 51° S und 21° O. Grundlage sind [USGS Magellan FMAP links](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) und [rechts](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_right_look_global_mosaic_75m). Wir korrigieren die Breite jedes Fensters mit dem Kosinus seiner mittleren Breite. Jede beteiligte Nullstelle sperrt die betreffende Zelle. Die Suchbereiche werden an Fensterrändern beschnitten. In Lada Terra sowie bei Adivar und Maat Mons prüfen wir die Schablonen im Gegenblick an unveränderter Position, Größe und Orientierung. Diese zehn Gegenblicke zählen nicht als weitere Suchfenster.

Die acht zusätzlichen Bilder zeigen [Lada Terra](https://science.nasa.gov/photojournal/venus-lada-terra-region/), [einen langen Kanal](https://science.nasa.gov/photojournal/venus-600-kilometer-segment-of-longest-channel-on-venus/), [Wanda](https://science.nasa.gov/photojournal/venus-wanda-crater-in-akna-montes/), [einen gewundenen Kanal](https://science.nasa.gov/photojournal/venus-sinuous-channel/), [einen Hangrutsch](https://science.nasa.gov/photojournal/venus-landslide-in-navka-region/), [Sachs Patera](https://science.nasa.gov/photojournal/venus-sag-caldera-sachs-patera/), [einen Krater in Navka](https://science.nasa.gov/photojournal/venus-impact-crater-in-eastern-navka-region/) und [Dickinson](https://science.nasa.gov/photojournal/venus-complex-crater-dickinson-in-ne-atalanta-region/). Diese JPEGs unterscheiden sich in Maßstab, Kontrast und Kompression. Schwarz zählt hier als Bildwert. Die Suche darin ist explorativ. Flächen können sich mit den FMAP-Ausschnitten überschneiden. Weder die Bilder noch die einzelnen Messungen sind unabhängige Stichproben.

### Zwei Suchstufen

1. **Pyramidenformen.** Die bisherige Kontursuche und ein neuer Filter für die Innenflächen schlagen unabhängig voneinander Positionen vor. Der neue Filter misst auf Kreisscheiben die Helligkeitsanteile entlang cos(2φ) und sin(2φ). Damit lassen sich auch gedrehte, abwechselnd helle und dunkle Flächen ohne geschlossenen Umriss finden. Beide Wege prüfen anschließend dieselbe Geometrie auf einem 53 × 53 großen Raster. Der kleinste von vier Werten entscheidet. Das sind der durch vier Flächenmittel erklärte Varianzanteil, die Stützung der schwächsten Außenkante, die Stützung der schwächsten Diagonale vom Zentrum zur Ecke und der kleinste Helligkeitsabstand benachbarter Dreiecke geteilt durch 20. Ab 0,65 bestehen alle vier Kriterien. Einseitig beleuchtete oder beschädigte Formen können entgehen.
2. **[Regelmäßige Gitter](../../tools/pyramid_grid.py).** Gesucht sind zwei zueinander senkrechte Gruppen mit je drei parallelen, gleichmäßig verteilten Linien. Die Abstände dürfen sich zwischen den Gruppen unterscheiden. Bei 5° Winkelschritten und Nachprüfung größerer Vorschläge bis ±2° benötigen alle zwölf halben Linien an mindestens 9 von 13 Punkten einen Kontrast von mindestens fünf Graustufen gegen beide Flanken. Auch der schwächste mittlere Flankenkontrast muss 11,7 Graustufen erreichen. Das Gitter ist eine enge geometrische Suchhypothese. Natürliche Bruchsysteme und Mosaiknähte können ähnliche Linien erzeugen.

Die beiden Stufen unterdrücken nahe Doppelmeldungen getrennt. In der Ergebnisliste stehen alle bestandenen Pyramidenformen vor jedem Gitter. Der jeweils stärkste verworfene Vorschlag steht nur zur Diagnose unter `counts.*.best`. Ein fehlender Gegenblick hat den Wert `null`. Der bekannte globale Höhentest bleibt getrennt.

### Wie klein darf eine Form sein?

Bei 75 m Rasterabstand sucht Stufe 1 Seiten von **1,5 bis 12 km** (20–160 Pixel). Stufe 2 sucht Gitter von 2,4 bis 12 km Ausdehnung je Achse (32–160 Pixel). Eine Grundseite von 230 m belegt nur etwa drei Rasterzellen und liegt unter der Nachweisgrenze. Die Bereiche bezeichnen getestete Größen, keine lückenlose Abdeckung aller Winkel und Zwischenmaße.

### Vergleich mit künstlichen Formen auf echten Hintergründen

| Maximaler eingesetzter Kontrast | Bisheriger Filter | Neue Kombination |
| --- | ---: | ---: |
| 80 Graustufen | 70 / 84 | 84 / 84 |
| 40 Graustufen | 37 / 84 | 81 / 84 |
| 20 Graustufen | 10 / 84 | 57 / 84 |

Beide Verfahren erhalten dieselben sieben Hintergründe und dieselben 84 Geometrien aus dem [Pilotversuch](../pyramids.md). Jede Form zählt höchstens einmal. Toleranzen für Mittelpunkt, Seite und Drehung sind 15 % der Seite, 20 % und 10°. Bei den drei Kontrasten meldete der neue Filter keine zusätzlichen unzugeordneten Treffer. Diese bekannten Testmuster entsprechen dem gesuchten Wechsel heller und dunkler Dreiecke. Die Werte lassen sich nicht als Trefferquote für echte Bauwerke lesen.

Der Gittertest findet 28 von 28 stark und 21 von 28 schwächer eingesetzten Gittern. Bei 28 einzeln eingesetzten Kreuzen gibt es keine Gittermeldung. Die 256 × 256 Pixel großen Testfelder stammen ebenfalls aus den sieben Pilotgebieten. Gefordert sind maximal drei Pixel Ortsabweichung, fünf Grad Winkelabweichung und vier Pixel Abweichung pro Ausdehnung.

## Nachrechnen

Im Repository-Stamm mit Python 3.11 oder 3.12. Der erste Lauf verwendet nur die 20 lokalen Fenster. Die Ausgabedatei muss neu sein.

```bash
python -m pip install -r requirements-scan.txt
python -m unittest discover -s tests -p 'test_pyramids*.py' -v
python -m tools.pyramid_survey --out atlas-layers.json
python -m tools.pyramid_recovery
```

Der vollständige [Suchlauf](../../tools/pyramid_survey.py) lädt bei Bedarf acht JPEGs sowie zwei Dateiköpfe und je 768 Zeilenabschnitte per HTTP Range. Er prüft die SHA-256-Werte der JPEG-Dateien und der unkomprimierten FMAP-Fenster. Das Verzeichnis `cache/layers/` bleibt lokal. Mit vorhandenem Cache entfällt `--download`. Einzelgruppen heißen `atlas`, `lada` und `nasa`.

```bash
python -m tools.pyramid_survey --group all --download --out survey.json
python -m tools.pyramid_scan --kind layered --tile 4096 --out local.jsonl radar.tif
```

Für eigene Daten gelten die [Vorgaben des Stapellaufs](../pyramids.md#eigene-szenen). Der kombinierte Modus verarbeitet pro Datei eine vollständige Szene bis 4096 × 4096 Pixel mit fester maximaler Seite von 160 Pixeln. Die bisherigen Modi bleiben verfügbar.

Die gesonderte Kontrolle für Alpha Regio verwendete 1.700 × 64 Originalzellen ab Spalte 258246, Zeile 154014 im [Rechtsblick](../../atlas/sources.json) und Zeile 144250 im [Stereomosaik](https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/Venus_Magellan_StereoLook_mosaic_global_75m.tif). Die unterschiedlichen Zeilen ergeben sich aus dem jeweiligen Kartenursprung. Beide Blöcke enthielten ausschließlich Nullwerte. SHA-256 beider Rohblöcke `8a444883de6eed72f39d80695e67c237575365e3712bb6ff61b8b6ec9454596c`.

Radaraufnahmen und Kartenprodukte von NASA/JPL und USGS, Mission Magellan.
