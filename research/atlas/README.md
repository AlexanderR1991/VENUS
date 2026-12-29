# Was zeigt der Atlas an einem Radarfenster?

Ein Radarfenster umfasst viele mögliche Orte, Winkel und Größen. Die Auswahl im Atlas beantwortet zwei Fragen.

* **Stärkstes Einzelbild.** Welche Schablone fällt in einer Ansicht am meisten auf? Der Gegenwert stammt von derselben Stelle, mit gleicher Seitenlänge und gleichem Winkel. Bei mehreren Treffern über der Schwelle bleiben alle erhalten.
* **Stärkstes Paar.** Wo stimmen beide Ansichten am besten überein? Für jeden beidseitig prüfbaren Vorschlag zählt der kleinere der beiden Werte. Gewonnen hat die Position mit dem größten dieser Mindestwerte. Beim Umschalten können Ort, Winkel und Größe wechseln.

Eine Null ist ein Messwert. Ein fehlender Gegenwert bleibt offen. Eine punktuelle Nachprüfung eines Einzelbilds erlaubt keine Rangliste aller Paare.

## Beispiel A10 bei Artemis

| Auswahl | Mitte | Seite | Linksblick | Rechtsblick | Kleinerer Wert |
| --- | --- | ---: | ---: | ---: | ---: |
| Einzelbild | 34,804591° S · 136,711286° O | 1,50 km | 0 | 0,55247 | 0 |
| Paar | 34,754879° S · 136,825716° O | 1,95 km | 0,48276 | 0,44828 | 0,44828 |

Die beiden Mittelpunkte liegen rund 11,23 km auseinander. Die Koordinaten dienen dem Wiederfinden der Schablone. Die Messgenauigkeit ist geringer. Auch das stärkste Paar im [Vergleich von Artemis und Tellus](../paired/README.md) liegt unter der Schwelle von 0,65. Aus dem Formwert folgt keine Wahrscheinlichkeit für ein Bauwerk.

[Messprotokoll A10](../paired/artemis-run.json) · [Auswahl der Paare](../../tools/planet_context.py) · [Atlasdaten](../../site/media/radar/context.json)

## Welche Fläche lässt sich prüfen?

Die 180 Rechtecke markieren die Außenkanten der registrierten FMAP-Fenster. Sie entstehen aus Pixelposition und Kartenprojektion in [den Quelldaten](../../atlas/sources.json). Insgesamt wurden rund 1.119.755 km² gültige Eingangsfläche verarbeitet. Für 152 Fenster wurden beide Raster abgerufen. In 96 davon konnten wir gemeinsame Positionen prüfen. Für 56 fehlt der Rechtsblick ganz. Gemeinsam gültig sind rund 595.242 km². [Äquator und 10,5° Nord](../paired/two-strips/) · [Vier weitere Streifen](../paired/four-strips/)

Die Pyramidensuche braucht einen vollständigen Rand um den Mittelpunkt. Für eine Schablone mit Seitenlänge `d` in Pixeln verlangt die [Prüfung](../../tools/pyramid_layers.py) einen Radius von `0,93 × d + 2` Pixeln. Für ganzzahlige Pixelzentren runden wir den Radius auf und ziehen diesen Rand an jeder Seite ab.

| Seite | Rand je Seite | Mögliche Zentren, höchstens | Davon beidseitig, höchstens |
| ---: | ---: | ---: | ---: |
| 1,5 km | 21 px | 1.035.127 km² | 558.012 km² |
| 3 km | 40 px | 959.530 km² | 520.278 km² |
| 6 km | 77 px | 815.796 km² | 446.228 km² |
| 12 km | 151 px | 554.498 km² | 306.532 km² |

Die Werte sind geometrische Obergrenzen für Rasterzentren bei getrennter Auswertung der Fenster. Pro Fenster nehmen wir die kleinere Anzahl aus verbleibenden inneren Zellen und gültigen Zellen. Für beide Richtungen zählen nur gemeinsam gültige Zellen. Jede Zelle steht näherungsweise für 75 × 75 Meter. Die Lage interner Datenlücken ist in den Zählern unbekannt. Auch ihre Umgebung kann für die Prüfung entfallen. Der Detektor schlägt nur einen Teil aller denkbaren Positionen vor. Die Tabelle gibt weder die tatsächlich getestete Fläche noch eine Entdeckungsrate an.

[Flächenberechnung](../../tools/scan_footprints.py) · [Kartengrenzen](../../site/media/radar/footprints.json) · [Fortschrittsbalken](../scan-progress.md)

## Die Grenzen benachbarter Fenster nachprüfen

Die [ergänzende Randprüfung](../../tools/pyramid_strip.py) liest jeweils 384 korrigierte Pixel links und rechts jeder inneren Fenstergrenze. Sie betrachtet ausschließlich Pyramidenvorschläge, deren Prüfumgebung über diese Grenze reicht. Die zwei Ansichten werden an identischer Position geprüft. Identische Vorschläge werden einmal gezählt, eng benachbarte Treffer räumlich zusammengefasst. Eine Lücke im Gegenbild wird als fehlender Vergleich protokolliert. Die äußeren Ränder jedes Streifens bleiben bestehen.

Bei den [ersten beiden Streifen](../paired/two-strips/) ergaben die 30 inneren Grenzen 3.943 beidseitige Vergleiche. Weitere 161 Vorschläge ließen sich im Gegenblick nicht vollständig messen. Der stärkste Paarwert an einer Grenze lag bei 0,37931. An den weiteren 60 Grenzen der [vier Folgestreifen](../paired/four-strips/) kamen 1.531 Vergleiche hinzu. Der höchste Paarwert dort betrug 0,30000.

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
