# Was zeigt der Atlas an einem Radarfenster?

Ein Radarfenster umfasst viele mögliche Orte, Winkel und Größen. Die Auswahl im Atlas beantwortet zwei Fragen.

* **Stärkstes Einzelbild.** Welche Schablone fällt in einer Ansicht am meisten auf? Der Gegenwert stammt von derselben Stelle, mit gleicher Seitenlänge und gleichem Winkel. Bei mehreren Treffern über der Schwelle bleiben alle erhalten.
* **Stärkstes Paar.** Wo stimmen beide Ansichten am besten überein? Für jeden beidseitig prüfbaren Vorschlag zählt der kleinere der beiden Werte. Gewonnen hat die Position mit dem größten dieser Mindestwerte. Beim Umschalten können Ort, Winkel und Größe wechseln.

Die Ebene **Wichtige Befunde** ist anfangs sichtbar. Der [Kartenexport](../../tools/atlas_findings.py) zeigt pro Fenster und Musterart höchstens eine Meldung. Die geraden Reihen, Gitter und Pyramidenformen werden jeweils mit ihrem eigenen Prüfverfahren bewertet. [Auswahl und Nachprüfungen](../survey/#wichtige-befunde-im-atlas)

Eine Null ist ein Messwert. Ein fehlender Gegenwert bleibt offen. Eine punktuelle Nachprüfung eines Einzelbilds erlaubt keine Rangliste aller Paare.

Den bisher höchsten Paarwert der Standardsuche erreicht [V161-232](../survey/B161-232.md) mit 0,49124. Die Schwelle liegt bei 0,65. Im folgenden Beispiel A10 lässt sich gut sehen, wie sich die Lage beim Wechsel vom Einzelbild zum Paar verändert.

## Beispiel A10 bei Artemis

| Auswahl | Mitte | Seite | Linksblick | Rechtsblick | Kleinerer Wert |
| --- | --- | ---: | ---: | ---: | ---: |
| Einzelbild | 34,804591° S · 136,711286° O | 1,50 km | 0 | 0,55247 | 0 |
| Paar | 34,754879° S · 136,825716° O | 1,95 km | 0,48276 | 0,44828 | 0,44828 |

Die beiden Mittelpunkte liegen rund 11,23 km auseinander. Die Koordinaten dienen dem Wiederfinden der Schablone. Die Messgenauigkeit ist geringer. Auch das stärkste Paar im [Vergleich von Artemis und Tellus](../paired/README.md) liegt unter der Schwelle von 0,65. Aus dem Formwert folgt keine Wahrscheinlichkeit für ein Bauwerk.

[Messprotokoll A10](../paired/artemis-run.json) · [Auswahl der Paare](../../tools/planet_context.py) · [Atlasdaten](../../site/media/radar/context.json)

## Frühere Messreihen

Im Explorer lässt sich unter den weiteren Ebenen **Frühere Messreihen** zuschalten. Die 114 Messpunkte gehören zu 112 Fenstern. Im Kontrollfenster [LN04](https://alexanderr1991.github.io/VENUS/?punkt=archive%3ALN04-R1&view=1&layers=archive#radar) gibt es drei verschiedene Stellen. Alle drei scheitern im Gegenblick. Bei [N20-03](https://alexanderr1991.github.io/VENUS/?punkt=archive%3AN20-03&view=1&layers=archive#radar) fehlt der Gegenwert. Im [Lada-Streifen](../lada-north/) und den [sechs weiteren Streifen](../transects/) besteht kein Paar. Die Ebene bleibt ohne heutige Farbwertung und getrennt von Flächenbilanz und Bildliste.

## Welche Fläche lässt sich prüfen?

Die 380 Rechtecke markieren die Außenkanten der registrierten FMAP-Fenster. Sie entstehen aus Pixelposition und Kartenprojektion in [den Quelldaten](../../atlas/sources.json). Die Auswertung zählt rund 2.460.586 km² gültige Eingangsfläche. Für 352 Fenster wurden beide Richtungen angefordert. Der Rechtsblick fehlt in V052-016 bis V052-023, in V062-016 bis V062-023, in V078-168 und V078-169, in den 42 Fenstern von V078-206 bis V078-247, in den 32 Fenstern von V079-000 bis V079-031, in V137-040 bis V137-047, V151-320 bis V151-327, V166-280 bis V166-287, V180-048 bis V180-055, V192-104 bis V192-111, V193-104 bis V193-111, V194-104 bis V194-111, V195-104 bis V195-111, V199-128 bis V199-135, V209-104 bis V209-111, V219-160 bis V219-167, V233-140 bis V233-143 und V298-016 bis V298-023. In den übrigen 160 Fenstern liegen rund 959.858 km² mit gültigen Messwerten in beiden Ansichten.

Im [Kontrollgebiet um 50° Nord](../survey/B062-016.md) zieht sich eine fast senkrechte [Punktfolge](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A79cb8111&view=1&layers=visual#radar) durch mehrere Geländebänder. Die Helligkeitssprünge entlang der Spur fallen stärker aus als in vier benachbarten Streifen. Ob die Spur zu einer Bildnaht gehört, bleibt offen.

Im [Streifen um 21° Süd](../survey/B192-104.md) liegen die beiden Markierungen am [kleinen Dreieck in V192-110](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A7c262083&view=1&layers=visual#radar) rund 237 m auseinander. Die Linien reichen über die Ecken hinaus. Der [höchste Wert der Standardsuche](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV192-111&view=1&layers=pyramid#radar) liegt in einem anderen Fenster. Für beide Stellen fehlt ein Gegenblick.

Im [Hochland bei 86° Ost](../survey/B151-240.md) sind in allen acht Fenstern beide Blickrichtungen verfügbar. Von 52.941 km² neuer Fläche lassen sich 46.474 km² direkt vergleichen. In [V151-245](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2f8894e9&view=1&layers=visual#radar) bleibt die Gabel am gewundenen Band in beiden Bildern sichtbar. In drei von vier [Querprofilen](../survey/B151-240-fork.json) ist die Helligkeitskorrelation negativ. Eine im einen Bild helle Flanke kann im anderen dunkel erscheinen.

Im [südlichen Polarstreifen](../survey/B298-016.md) sind vier Linksbilder vollständig. In V298-016, V298-017, V298-021 und V298-022 fehlen zusammen 64.967 Rasterpixel. Der [schwarze Streifen in V298-017](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A9dc83aa5&view=1&layers=visual#radar) unterbricht die Körnung des Radarbilds. Das spricht für eine Bildlücke. Das [Stereomosaik](../survey/B298-016-coverage.json) reicht nicht bis in diese Breiten. Die 52.719 km² kommen daher nur zur einseitig erfassten Fläche hinzu.

Im [Hochland am Äquator](../survey/B153-016.md) liegen in allen acht Fenstern beide Blickrichtungen vor. Von 53.084 km² neuer Fläche lassen sich 52.133 km² direkt vergleichen. In [V153-022](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A56ebe929&view=1&layers=visual&pegel=700&centre=0.247885,-155.329355#radar) ist der Verlauf der schrägen Kette in beiden Bildern zu sehen. Für die einzelnen Glieder bleibt die Zuordnung offen.

Für einzelne Prüfstellen gibt es ergänzende Stereowerte in [B078-208](../survey/B078-208.md), [B078-216](../survey/B078-216.md), [B078-224](../survey/B078-224.md) und [B078-232](../survey/B078-232.md). In [B078-240](../survey/B078-240.md) fehlen gültige Stereovergleiche an allen acht Standardmaxima. In [B079-000](../survey/B079-000.md), [B079-008](../survey/B079-008.md), [B079-016](../survey/B079-016.md), [B219-160](../survey/B219-160.md) und [B079-024](../survey/B079-024.md) fehlen gültige Stereodaten in allen fünf Streifen. Auch [B233-136](../survey/B233-136.md) hat keine Stereodaten. Die vier teilweise verfügbaren Rechtsblicke stammen aus dem separaten FMAP-Rechtsmosaik. In [B187-296](../survey/B187-296.md) lassen sich vier der acht Standardmaxima des Linksblicks im Stereomosaik prüfen. An den sieben Sichtmarken fehlen dagegen alle Stereowerte im Messfeld. In [B151-320](../survey/B151-320.md) fehlt Stereo an den acht Standardmaxima, das abweichende Feinmaximum in V151-321 ist vollständig abgedeckt. In [B161-232](../survey/B161-232.md) sind zwölf der 16 lokalen Feinmaxima im Stereomosaik prüfbar. In [B052-016](../survey/B052-016.md), [B180-048](../survey/B180-048.md), [B195-104](../survey/B195-104.md) und [B137-040](../survey/B137-040.md) fehlen jeweils Stereodaten in allen acht Fenstern. In [B166-280](../survey/B166-280.md) deckt das Stereomosaik zwei der acht registrierten Standardlagen und eine der acht Feinlagen ab. Der Vergleich in V166-287 bezieht sich auf den gemeldeten Treffer. Der beste Vorschlag unterhalb der Schwelle sitzt an einer anderen Stelle. [Suchregister](../survey/)

Die Pyramidensuche braucht einen vollständigen Rand um den Mittelpunkt. Für eine Schablone mit Seitenlänge `d` in Pixeln verlangt die [Prüfung](../../tools/pyramid_layers.py) einen Radius von `0,93 × d + 2` Pixeln. Für ganzzahlige Pixelzentren runden wir den Radius auf und ziehen diesen Rand an jeder Seite ab.

| Seite | Rand je Seite | Mögliche Zentren, höchstens | Davon beidseitig, höchstens |
| ---: | ---: | ---: | ---: |
| 1,5 km | 21 px | 2.074.561 km² | 809.294 km² |
| 3 km | 40 px | 1.920.271 km² | 760.718 km² |
| 6 km | 77 px | 1.629.896 km² | 662.907 km² |
| 12 km | 151 px | 1.103.040 km² | 458.901 km² |

Die Werte sind geometrische Obergrenzen für Rasterzentren bei getrennter Auswertung der Fenster. Pro Fenster nehmen wir die kleinere Anzahl aus verbleibenden inneren Zellen und gültigen Zellen. Für beide Richtungen zählen nur gemeinsam gültige Zellen. Jede Zelle steht näherungsweise für 75 × 75 Meter. Die Lage interner Datenlücken ist in den Zählern unbekannt. Auch ihre Umgebung kann für die Prüfung entfallen. Der Detektor schlägt nur einen Teil aller denkbaren Positionen vor. Die Tabelle gibt weder die tatsächlich getestete Fläche noch eine Entdeckungsrate an.

[Flächenberechnung](../../tools/scan_footprints.py) · [Kartengrenzen](../../site/media/radar/footprints.json) · [Fortschrittsbalken](../scan-progress.md)

## Die Grenzen benachbarter Fenster nachprüfen

Die [ergänzende Randprüfung](../../tools/pyramid_strip.py) liest jeweils 384 korrigierte Pixel links und rechts jeder inneren Fenstergrenze. Sie betrachtet ausschließlich Pyramidenvorschläge, deren Prüfumgebung über diese Grenze reicht. Die zwei Ansichten werden an identischer Position geprüft. Identische Vorschläge werden einmal gezählt, eng benachbarte Treffer räumlich zusammengefasst. Eine Lücke im Gegenbild wird als fehlender Vergleich protokolliert. Die Außenränder der beiden Streifen bleiben bestehen.

In einer synthetischen Kontrolle liegt ein vierflächiges Quadrat direkt auf der Trennlinie. Die getrennten Hälften ergeben keinen Treffer. Die gemeinsame Prüfung ergibt nach Zusammenfassung einen Treffer. Weitere Kontrollen prüfen Lücken, fehlenden Kontrast, die Zuordnung zum richtigen Fenster und beschädigte Eingaben. Das ist ein Funktionstest. Er belegt keine neue Beobachtung auf der Venus.

### Lokal nachvollziehen

Im Projektstamm mit Python 3.11 oder 3.12 ausführen.

```bash
python tools/planet_context.py --check
python tools/scan_footprints.py --check
python -m unittest discover -s tests -p 'test_pyramids_atlas_context.py' -v
python -m pip install -r requirements-scan.txt
python -m unittest discover -s tests -p 'test_pyramids_strip.py' -v
```

Zum Erneuern der beiden Atlasdateien nach einem geprüften Lauf bei den ersten beiden Befehlen `--write` verwenden. Die Randprüfung braucht die verifizierten PNG-Dateien der [gepaarten Suchläufe](../paired/README.md#reproduktion) in `cache/layers/`. Sie liest ausschließlich lokale Dateien und schreibt in neue Ausgabedateien.

```bash
python -m tools.pyramid_strip tellus --out tellus-seams.json
python -m tools.pyramid_strip artemis --out artemis-seams.json
```

Die Ergebnisse stehen getrennt von den bisherigen Messreihen. Sie erhöhen die Eingangsfläche um 0 km². Vor einer gemeinsamen Auswertung sind auch räumlich benachbarte Treffer aus den ursprünglichen Läufen auf Doppelzählung zu prüfen.
