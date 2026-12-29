# Optionale Paketwahl nach Relief und Modellpegeln

[visual_priority.py](../../tools/visual_priority.py) empfiehlt freie FMAP-Pakete für einen Vergleich verschiedener Geländearten. Die heutige Topografie und hypothetische Wasserstände bestimmen die Stichprobe. Daraus folgt weder eine historische Küstenlinie noch eine Aussage über Besiedlung oder die Herkunft einer Radarform.

## Aufruf aus dem Projektstamm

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
| `control` | 4 · 20 % | Eine feste pseudozufällige Auswahl aus allen freien Paketen, einschließlich Modellwasser und Höhenlücken, vor jeder Geländeauswahl. |

Die Werte 100, 310, 500 und 700 m bezeichnen eine gleichmäßig verteilte äquivalente Wasserschicht. Die zugehörigen Höhenpegel liefert [scenarios.json](../water/scenarios.json). Für die Küstengruppe gelten die ersten drei Szenarien. Ein trockener Mittelpunkt liegt auf oder über dem jeweiligen Pegel. Die Schwellen für das Relief und die Gewichtung sind heuristisch.

Pro Fenster werden neun gleichmäßig verteilte Punkte über den [FMAP-Transform](../../atlas/sources.json) auf das [GTDR-Raster](../../atlas/gtdr.png) abgebildet. Je Punkt zählen die Höhe der Zelle und vier Nachbarn in ungefähr 19 km Abstand. Die Ost-West-Schrittweite berücksichtigt die Breite. Fehlt eine der fünf Höhen, trägt der Punkt zu keiner Geländegruppe bei. `valid` ist der Anteil vollständiger Höhenproben. Die drei Gruppenwerte sind Mittel über alle `samples` Punkte. Der Rang folgt dem Mittel mal Punktzahl, damit kleine Randpakete durch einzelne Extremwerte keinen Vorteil erhalten. Flächenanteile oder unabhängige Messungen lassen sich daraus nicht ableiten.

Bei Gleichstand und für die Kontrolle sortiert das Werkzeug aufsteigend nach SHA-256 von `visual-priority-v1/Gruppe/Paketkennung`. Nach den Kontrollen wählt es Küste, trockenes Gelände und Relief ohne Mehrfachvergabe. Ein 20er-Zyklus verteilt die Gruppen möglichst gleichmäßig. Seine Startposition ergibt sich aus der Anzahl abgeschlossener Grundpakete im Slot modulo 20. Kleinere Ausgaben zeigen den Anfang der Auswahl. Die Anteile sind Planwerte für Pakete, keine Flächenquoten. Für einen festen Vergleich die Liste vor Sichtung der Bilder festhalten und Fehlversuche sowie fehlende Radardaten mitführen.
