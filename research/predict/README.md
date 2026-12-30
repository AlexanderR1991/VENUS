# Wo liegt die dritte Reihe?

[Im Radarbild ausprobieren](https://alexanderr1991.github.io/VENUS/verfahren.html#prediction) · [Gizeh im Simulator](virtual.md) · [Gelände und Kontrollen](terrain.md) · [Gebietswahl](../review/priority.md) · [English viewer](https://alexanderr1991.github.io/VENUS/methods.html#prediction)

**V161-236** zeigt neun dunkle Punkte im Linksblick. Vier sitzen genau auf ihrem Rasterplatz, fünf in der direkten Nachbarschaft. Beim Verschieben der letzten Reihe um vier Spalten und eine Zeile in beide Richtungen fallen alle drei vorhergesagten Punkte weg. Der Rechtsblick findet am selben Raster nur einen der neun dunklen Punkte. In V161-239 bleibt von neun keiner. Das schwächt die beiden Bildmuster. Eine andere Blickrichtung kann reale Hänge anders abbilden.

## Entwicklung und räumlich getrennte Vergleiche

Die [bisherige Punktsuche](../review/matrix.md) bleibt der feste Vergleich. Sie erkennt vier von 20 idealen hellen Quadraten mit ganzzahligen Schritten von fünf bis sieben Pixeln. Die [Erweiterung](../../tools/lattice_predict.py) erkennt alle 20, einschließlich des Schritts (4, 3) bei 36,87°. Diese künstlichen Felder ohne Hintergrundkörnung testen, ob der Suchweg die Orientierung erfasst.

Die sieben bekannten Linksbilder dienen zur Entwicklung. Anschließend haben wir den unveränderten Code auf acht bereits gesichtete, räumlich getrennte Fenster aus B161-232 mit jeweils zwei Blickrichtungen angewendet. Das ist eine Gegenprobe für die neue Methode. Die alten Sichtungen bleiben erhalten. Alle Zahlen zählen Rasterlagen, auch wenn sie einander überlappen.

| Stichprobe | Vorhersagen | 8/9 | 9/9 | Zusammen ≥8 | Versatz − ≥8 | Versatz + ≥8 |
|---|---:|---:|---:|---:|---:|---:|
| [Sieben Ansichten](../review/runs/predict/atlas-seven-cbab2038eba78373.json) | 3.186 | 22 | 2 | 24 | 40 | 39 |
| [B161-232, 16 Ansichten](../review/runs/predict/B161-232-cbab2038eba78373.json) | 3.907 | 43 | 2 | 45 | 44 | 27 |
| [B166-280, 8 Ansichten](../review/runs/predict/B166-280-cbab2038eba78373.json) | 1.460 | 5 | 0 | 5 | 11 | 11 |
| [B052-016, 8 Ansichten](../review/runs/predict/B052-016-cbab2038eba78373.json) | 3.908 | 41 | 2 | 43 | 50 | 51 |
| [B153-016, 16 Ansichten](../review/runs/predict/B153-016-cbab2038eba78373.json) | 6.255 | 43 | 3 | 46 | 61 | 53 |
| [B298-016, 8 Ansichten](../review/runs/predict/B298-016-cbab2038eba78373.json) | 781 | 3 | 0 | 3 | 1 | 1 |

In B161-232 steht ein Kontrollwert fast gleichauf. Von 33 angezeigten Beispielen hatten 31 einen prüfbaren Gegenblick. Keines davon erreicht dort acht Punkte, auch bei getauschter Helligkeit. Für zwei fehlen gültige Rasterwerte. Eine höhere Fundrate oder eine künstliche Herkunft lässt sich daraus nicht ableiten. Die beiden Bildbeispiele wurden nach Sichtung der Messwerte ausgewählt.

In [B166-280](../survey/B166-280.md) lagen die anonymen Notizen bereits vor, als das neue Verfahren hinzukam. Alle fünf Treffer sind dunkel. Bei drei ist das Stereomosaik vollständig genug für eine Zusatzprobe. Keines dieser drei Raster erreicht dort acht Punkte. Bei den anderen zwei fehlt die Abdeckung. Der Rechtsblick fehlt durchgehend. [Zwei Beispiele aus V166-280 verschieben](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV166-280&view=1&layers=pyramid#radar).

In [B052-016](../survey/B052-016.md) treffen zwei dunkle Raster alle neun Stellen. Nur fünf und drei Punkte sitzen exakt. [Verschiebe die Reihe in V052-023](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV052-023&view=1&layers=pyramid#radar). Hier sinkt die Zahl auf sechs oder sieben. Im ganzen Paket liefern beide Verschiebungen dennoch je zwei vollständige Raster. Die [getrennten Kontrollen](../survey/B052-016-controls.json) zählen helle und dunkle Muster. Wie viele davon teilen Punkte miteinander?

In [B153-016](../survey/B153-016.md) erreichen drei dunkle Raster neun Punkte. Zwei davon liegen in V153-023 im Linksblick. Nur drei ihrer neun Sollpositionen sind identisch. Mit einem Pixel Toleranz pro Achse stützen dieselben neun dunklen Punkte beide Raster. Über alle drei Varianten lassen sich 129 von 131 ausgewählten Beispielen im Gegenblick prüfen. Keines erreicht dort acht Punkte, auch bei umgekehrter Helligkeit. [Überlappungen und Gegenproben](../survey/B153-016-controls.json) · [Schnittmengen mit `--pairs` nachprüfen](../survey/B153-016-controls.py)

In [B298-016](../survey/B298-016.md) erreichen zwei helle Raster in V298-016 und ein dunkles in V298-023 je acht Punkte. Nur vier, vier und drei Punkte sitzen exakt. Bei diesen drei Rastern trifft die verschobene letzte Reihe in beiden Richtungen jeweils keinen Punkt. An anderen Orten erreichen die Kontrollen ebenfalls acht Punkte, einmal in V298-017 und einmal in V298-019. Für alle fünf Lagen fehlt der reguläre Gegenblick.

Die [Zusatzprüfung](../survey/B298-016-controls.json) gruppiert vollständige Raster vor der Auswahl der Beispiele. Pro Bild, Helligkeitsrichtung und Variante zählt dieselbe Menge möglicher Stützpunkte nur einmal. Für den Gegenblick gilt die Lage mit den meisten exakten Quellpunkten, bei Gleichstand die erste in der Suchreihenfolge. In allen drei Varianten blieb der neunte Punkt aus. Die [Gruppierung](../survey/B298-016-controls.py) muss deshalb in einem weiteren Gebiet mit vollständigen Rastern geprüft werden.

## Welche Punkte zählen?

1. Helle Spitzen und dunkle Senken getrennt prüfen. Grundlage sind die drei lokalen Filter der bisherigen Suche im breitenkorrigierten FMAP-Raster. Eine Spitze im 3×3-Mittel braucht je eine Stütze im ungeglätteten Raster und im Gaußbild innerhalb eines Pixels pro Achse. Die Filter verwenden dasselbe Bild.
2. 226 ganzzahlige Paare von Richtungsvektoren testen. Die Schritte sind 5 bis 8 Pixel lang, der Winkel zwischen den beiden Achsen darf etwa 10,2° vom rechten Winkel abweichen. Die erste Richtung liegt zwischen 0° und unter 90° zur Bildwaagerechten. Damit sind viele gedrehte und rechteckige Raster erreichbar. Die Suche ist diskret und lässt Orientierungen und Größen aus.
3. Eine der ersten beiden Reihen muss drei exakte Stützpunkte haben. Für die andere müssen mindestens zwei Positionen innerhalb eines Pixels pro Achse passen. Die dritte Reihe liegt einen weiteren festen Schritt entfernt. Für die Kontrollen verschieben wir nur diese letzte Reihe um einen halben ersten Schritt, komponentenweise auf ganze Pixel aufgerundet. Jede Lage zählt nur bei vollständiger Abdeckung aller Prüfbereiche.
4. Eine Prognose zählt bei acht oder neun passenden Stellen. Ein fehlender Punkt ist zulässig, ein fehlender Messwert sperrt die Prüfung. Dasselbe gilt für Kontrolllagen. Die letzte Reihe geht nicht in die Auswahl der ersten beiden ein. Andere geprüfte Raster können dieselben Pixel verwenden.
5. Höchstens drei Beispiele je Helligkeitsrichtung und Ansicht anzeigen. Zuerst zählt die Zahl der passenden, dann die der exakten Punkte. Benachbarte Varianten werden für die Anzeige zusammengefasst. Nur diese Beispiele am festen Ort in der zweiten Ansicht prüfen. Beide Kontrastrichtungen und fehlende Werte getrennt berichten. Die beiden Versatzkontrollen innerhalb einer Ansicht ersetzen keinen Gegenblick.

Die [Geländeauswertung](terrain.md) vergleicht jedes Fenster mit anderen, räumlich nicht überlappenden Fenstern desselben Pakets und derselben Blickrichtung. Das Protokoll speichert die Vergleichsgruppe, die Zahl passender Hintergründe und mögliche Streifengrenzen. Bei wenigen Bildern bleibt der Vergleich offen.

## Ausführen und nachprüfen

Die Pakete aus `requirements-scan.txt` installieren. Beim normalen [Suchlauf](../../AGENTS.md) erzeugt `focus` nach dem Festschreiben der Blindnotizen zusätzlich `prediction.json`. Erst die Bildausschnitte und Kontrollen prüfen. Nach `seal` kann die geprüfte Messung mit `--save` einmalig abgelegt werden. Mit `--check` wiederholen. Messdateien werden nicht überschrieben. Andere Farben und zusätzliche Fläche erzeugt dieser Schritt nie.

```bash
python -m tools.visual_priority --predict --count 10
python -m tools.predict --pilot --check
python -m tools.predict --id B161-232 --download --check
python -m tools.predict_panel
python -m tools.virtual_magellan
```

Der Pilot nutzt nur Dateien aus dem Repository. Der dritte Befehl lädt bei Bedarf die registrierten Radarstreifen und prüft die gespeicherten Grauwert-Prüfsummen. Der vierte vergleicht danach die Zahlen für die Website. Die 64 × 32 realen Werte ab (1339, 64) werden für die Anzeige gerundet. Die Messung selbst nutzt die ungerundeten Werte. Die simulierten Ansichten zeigen je 192 × 192 Werte aus dem [Modelllauf](virtual.json). Das Datenformat für beide Ansichten ist ein zeilenweise kodiertes Graustufenfeld mit 8 Bit pro Wert.

**Nächste Probe.** Schrittweiten und Regeln vor einem weiteren räumlich getrennten Paket festhalten. Je Paket die beiden Kontrollen, die Menge der tatsächlich prüfbaren Vorhersagen und die Zahl der wiedergefundenen Beispiele getrennt ausweisen. Dabei auch die besten verschobenen Raster nach derselben Regel auswählen und am festen Ort prüfen. Einzeltreffer ändern keine Schwelle.
