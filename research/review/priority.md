# Optionale Paketwahl nach Relief und Modellpegeln

[visual_priority.py](../../tools/visual_priority.py) empfiehlt freie FMAP-Pakete für einen Vergleich verschiedener Geländearten. Die heutige Topografie und hypothetische Wasserstände bestimmen die Stichprobe. Daraus folgt weder eine historische Küstenlinie noch eine Aussage über Besiedlung oder die Herkunft einer Radarform.

## Vorhersagen prüfen und dabei die Welt abdecken

Für neue Suchaufträge mit freier Wahl nach `next` und erfolgreichem `check` zuerst `python -m tools.visual_priority --predict --count 1` verwenden. Für eine Vorschau zehn Vorschläge anfordern. Den zugeteilten Slot und Ausschlüsse wie unten beibehalten. Offene Arbeiten haben Vorrang. Ein Vorschlag reserviert das Paket nicht.

| Ziel je zehn Pakete | Auswahl |
| --- | --- |
| 5 weltweit | Möglichst wenig bearbeitete der 48 Regionen, dann feste pseudozufällige Reihenfolge. |
| 1 Modellküste und 1 Hochlage | Dieselbe regionale Balance. Für die Küste zählt der vorhandene Küstenindikator, für die Hochlage der trockene Anteil selbst bei 700 m globaler Wasserschicht. |
| 2 Nachbargebiete | Kleinster Großkreisabstand zwischen Paketmitte und Mitte eines aktuell orange, lila oder blau eingestuften Fensters. Höchstens 600 km bei 6.051 km Planetenradius. Mehrere Bewertungen desselben Fensters zählen einmal. |
| 1 Zufallskontrolle | Feste pseudozufällige Reihenfolge der freien Pakete ohne Überschneidung mit historischen Fenstern, unabhängig von Relief und Priorität. |

Der [Zyklus](../../tools/predict_plan.py) setzt beim Stand der erledigten Rasterpakete des eigenen Slots an. Die Gewichtung gilt für die angestrebten Paketzahlen. Fehlt ein geeignetes Paket, wird weltweit aufgefüllt. `target` und `group` zeigen Wunsch und tatsächliche Auswahl. Die Aufnahme der manuellen blauen Punktmatrix in die Nachbarsuche entspricht einer Prüfpriorität. Sie erhöht keinen Messwert. Die historische Auswahl bleibt für Vergleiche verfügbar.

## Bisheriger Weltmodus für Vergleiche

```bash
python -m tools.survey next
python -m tools.survey check
python -m tools.visual_priority --planet --count 1
```

Nur bei freier Wahl und vollständigem vorigem Lauf den ersten Vorschlag und dessen `run` übernehmen. Vorab offene Beiträge und Aufträge prüfen. Der [Suchvertrag](../../AGENTS.md) und die feste Aufteilung der Arbeiter bleiben gültig. Für eine Vorschau `--count 20` setzen. Nach einem Merge neu berechnen. Änderungen der Belegung können die Reihenfolge verschieben.

Das Suchraster mit 8.713 Paketen bleibt unverändert. `planet-priority-v1` ordnet die Paketmitte einem von **48 flächengleichen Sektoren im FMAP-Breitenbereich** zu. Acht Längenzonen zu je 45° ab 180° West kreuzen sechs gleich breite Intervalle im Sinus der Breite von Süd nach Nord. Beide Indizes beginnen bei null. Die Grenzen sind eine Planungshilfe. Die tatsächliche Messfläche kommt ausschließlich aus dem Register. Fehlende Radardaten, die Polgebiete außerhalb des Mosaiks und Doppelzählungen bleiben ausgeschlossen.

1. Der Zyklus unten bestimmt die gewünschte Gruppe (`target`). In dieser Gruppe haben Sektoren mit dem niedrigsten Anteil abgeschlossener Grundpakete Vorrang. `sectorBefore` zählt dafür auch frühere Vorschläge derselben Liste, `sectorJobs` alle Pakete im Sektor. Die Sektorbilanz betrachtet alle Slots. Die Auswahl bleibt auf freie Pakete des eigenen Slots beschränkt.
2. Unter Gleichplatzierten entscheidet die stärkste Geländeausprägung, danach die feste pseudozufällige Reihenfolge aus SHA-256 von `planet-priority-v1/Gruppe/Paketkennung`. Für Kontrollen zählt nach dem Sektor nur diese Reihenfolge. So bleiben auch tiefe Lagen und Höhenlücken im Pool. Fehlt die gewünschte Geländeart, rückt eine Kontrolle nach (`group`).
3. `legacyOverlap` kennzeichnet Pakete mit historischen Überschneidungen. Auch sie bleiben erreichbar, damit freie Nachbarfenster nicht verloren gehen. Das Register klammert überlappende Fenster aus der zusätzlichen Fläche aus. Eine abgeschlossene Paketliste garantiert deshalb keine lückenlose Bildabdeckung.

[Tests](../../tests/test_pyramids_planet_priority.py) prüfen unter anderem das vollständige Raster, Kontrollen, Wiederholbarkeit und die Vergabe ohne Duplikate. Die Empfehlung verändert weder Messmethoden noch Farbregeln. [B219-160](../survey/B219-160-plan.md) wurde vor Einführung des Weltmodus mit dem Reliefplan ausgewählt.

## Reliefplan ohne `--planet`

```bash
python -m tools.visual_priority
python -m tools.visual_priority --count 5 --workers 4 --slot 2
python -m tools.visual_priority --count 5 --workers 4 --slot 2 --exclude B078-224
```

Der Aufruf liest lokale Dateien und gibt JSON aus. Er lädt keine Bilder, reserviert kein Paket und ändert weder Atlas noch Standardreihenfolge. Für dieselben Eingaben, denselben Stand der lokalen Reservierungen und dieselben Optionen ist die Ausgabe reproduzierbar. Die Prüfsummen beider Modelldateien stehen im Ergebnis.

- `resume` gibt einer unterbrochenen Nachprüfung Vorrang. `blocked` bedeutet, dass dafür bereits eine Sperre oder ein Ausschluss vorliegt. In beiden Fällen gibt es keine neuen Vorschläge.
- Bei `recommend` bezeichnet `job` den ersten Vorschlag und `picks` die Auswahl. Eine leere Auswahl belegt keine vollständige Abdeckung. Bei kleinen Slots können passende Vergleichsfälle fehlen.
- Der Vorschlag verwendet die festen Slots von [survey.next_jobs](../../tools/survey.py). Er überspringt vorhandene Paketbelege auch älterer Versionen, aktive lokale Reservierungen, explizite Ausschlüsse und ganze Pakete, die ein älteres registriertes Fenster schneiden.
- Andere Kopien und offene Beiträge sind offline unsichtbar. Bekannte Fremdaufträge einzeln mit `--exclude` ausnehmen. Vor dem Start den aktuellen Stand und offene Beiträge nach [AGENTS.md](../../AGENTS.md) abgleichen. Nur der reguläre Worker reserviert lokal. Für eine vereinbarte Kennung den Befehl `python -m tools.survey work --id JOB --workers 4 --slot 2 --download --jobs 2` mit der tatsächlichen Kennung und Slotaufteilung verwenden.

## Stichprobe je 20 Pakete

| Gruppe | Ziel | Beitrag eines gültigen Prüfpunktes |
| --- | ---: | --- |
| `coast` | 7 · 35 % | Der Mittelpunkt liegt bei mindestens einem der drei Modellpegel trocken und ein Nachbar unter Wasser. Flache Übergänge bekommen durch das Gewicht 200 / (200 + Höhenspanne in Metern) Vorrang. |
| `dry` | 6 · 30 % | Der Mittelpunkt bleibt selbst bei 700 m globaler äquivalenter Wasserschicht trocken. |
| `relief` | 3 · 15 % | Die örtliche Höhenspanne erreicht 500 m. Das ist ein grober Hinweis auf Reliefwechsel. |
| `control` | 4 · 20 % | Eine feste pseudozufällige Auswahl aus allen freien Paketen, einschließlich Modellwasser und Höhenlücken. Im Reliefplan werden diese vorab gezogen. |

Die Werte 100, 310, 500 und 700 m bezeichnen eine gleichmäßig verteilte äquivalente Wasserschicht. Die zugehörigen Höhenpegel liefert [scenarios.json](../water/scenarios.json). Für die Küstengruppe gelten die ersten drei Szenarien. Ein trockener Mittelpunkt liegt auf oder über dem jeweiligen Pegel. Die Schwellen für das Relief und die Gewichtung sind heuristisch.

Pro Fenster werden neun gleichmäßig verteilte Punkte über den [FMAP-Transform](../../atlas/sources.json) auf das [GTDR-Raster](../../atlas/gtdr.png) abgebildet. Je Punkt zählen die Höhe der Zelle und vier Nachbarn in ungefähr 19 km Abstand. Die Ost-West-Schrittweite berücksichtigt die Breite. Fehlt eine der fünf Höhen, trägt der Punkt zu keiner Geländegruppe bei. `valid` ist der Anteil vollständiger Höhenproben. Die drei Gruppenwerte sind Mittel über alle `samples` Punkte. Der Rang folgt dem Mittel mal Punktzahl, damit kleine Randpakete durch einzelne Extremwerte keinen Vorteil erhalten. Flächenanteile oder unabhängige Messungen lassen sich daraus nicht ableiten.

Ohne `--planet` gilt bei Gleichstand und für die Kontrolle folgende Reihenfolge. Das Werkzeug sortiert aufsteigend nach SHA-256 von `visual-priority-v1/Gruppe/Paketkennung`. Nach den Kontrollen wählt es Küste, trockenes Gelände und Relief ohne Mehrfachvergabe. Ein 20er-Zyklus verteilt die Gruppen möglichst gleichmäßig. Seine Startposition ergibt sich aus der Anzahl abgeschlossener Grundpakete im Slot modulo 20. Kleinere Ausgaben zeigen den Anfang der Auswahl. Die Anteile sind Planwerte für Pakete, keine Flächenquoten. Für einen festen Vergleich die Liste vor Sichtung der Bilder festhalten und Fehlversuche sowie fehlende Radardaten mitführen.
