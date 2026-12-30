# Eine Venus-Suche übergeben

**[Zweiter Blick](second-look.md) · [Messstand](second-look.json).** `work` prüft das überlappende Raster und die Detailfelder zweimal. Offene Aufgaben vom Typ `second-look` vor neuen Paketen abschließen. Erst nach `focus` die zusätzlichen 1:1-Tafeln öffnen. Neue Beobachtungen und Gegenproben getrennt von den anonymen Erstnotizen dokumentieren.

[Auftrag](../../AGENTS.md) · [Bildkurs](README.md) · [Prüfstand](status.json) · [Einzelbelege](runs/) · [Fragen](questions.jsonl) · [Lektionen](lessons/)

## Die visuelle Prüfung gehört zu jeder Messung

Folge nach der numerischen Prüfung dem [Bildprotokoll](visual.md). `next` liefert bei fehlenden Bildbelegen die Aktion `visual`. Für jedes Paket verknüpft [visual.json](visual.json) die Messung mit dem Bildbeleg, den offenen Hinweisen und den Flächenmasken. Jede tatsächlich auswertbare Ansicht braucht eine konkrete Beobachtung. Die ursprüngliche Flächenzählung bleibt unverändert. `python -m tools.visual_review replay --all` prüft mit vorhandenem Bildcache alle visuellen Berechnungen. Eine Änderung der Bildmethoden oder der numerischen Version öffnet die zugehörigen Bildprüfungen erneut.

## Zwei Fragen an denselben Ort

**Wo haben wir gemessen?** [Das Flächenregister](../survey/windows.jsonl) enthält das ursprüngliche FMAP-Rechteck, die Größe nach Korrektur des Längengrads, die Hashes beider Bilder und den jeweiligen damaligen Messumfang. Fläche zählt im [Flächenstand](../survey/status.json) höchstens einmal. Die [Historie](../survey/history.json) dokumentiert auch überlappende Versuche, künstliche Kontrollbilder und Auswertungen mit anderer Auflösung.

**Welche Tests sind an diesem Ort erfolgt?** [Der Nachtest](status.json) führt für jeden Auftrag die zugehörige Datei in `runs[].source`. Suche in deren `records` nach `id`. Die Ansichten stehen unter `views.Left` und `views.Right`. Beide sind eigene Suchbilder, soweit dafür gültige Daten vorliegen. Verwende `python -m tools.survey show --id A27` für die kombinierte Ansicht. Die Rohbilder bestimmen den Messwert. Die Tafeln im Bildkurs dienen der Sichtprüfung.

| Kanal | Was wurde geprüft? | Welche Grenze bleibt? |
| --- | --- | --- |
| `shapes` | Standardform, lokale Feinsuche, Gitter, Viererreihen und feste Paarprüfungen | Die Feinsuche enthält die ursprünglichen Formmeldungen. Ohne Gegenblick bleibt der Paarwert offen. |
| `shapes.sidelook` | Zwei benachbarte helle Flächen, innere Kanten, unveränderte Trennrichtung | Die Form benötigt mindestens 0,65 und die inneren Kanten 0,75. Ein Maximum allein erfüllt das Kriterium nicht. |
| `directions` | Historische 384er-Felder, beide Verschiebungen gemeinsam in neun überlappenden 320er-Ausschnitten, Gegenblick und alle weiteren vollständigen Felder des Fensters | Erfasst werden vollständige Felder ab links oben. Randstreifen bleiben übrig. Eine Feldmitte ist keine Objektkoordinate. |
| `contours` | Bögen, gleichmäßig dunkle Zentren und Linienwinkel bei drei Radien. Gegenbild und bis zu acht versetzte Kontrollen | Je Familie und Ansicht wird das Maximum geprüft. Nur diese Maxima haben einzelne Gegenwerte. Es gibt keine kalibrierte Fundschwelle. |

`x,y` sind Pixelzentren ab null im metrisch korrigierten Bild. Spalten laufen nach rechts, Zeilen nach Süden. Rastermaß ca. 75 m. Für die alte Richtungsanalyse werden Breiten 1535–1537 auf 1536 Spalten abgebildet und die Mittelpunkte zurückgerechnet. Die Winkel der Richtungen zählen ab Nord, die Konturwinkel im Uhrzeigersinn ab Bildrechts. Vergleiche erst nach Umrechnung. Ein fehlender Blick steht als `null`, eine gemessene Null als `0`. Bei einem fehlenden Wert klärt das Flächenregister den Unterschied zwischen fehlender Abdeckung und einem nie registrierten Gegenblick.

## Erster gemeinsamer Nachtest · 29. Dezember 2026

Ausgangspunkt war der zusammengeführte Bestand mit 92 älteren und 40 Rasterfenstern. Die Nachprüfung erhöht die gültige Eingangsfläche von 835.061 km² um **0 km²**. 18 Gegenblicke waren nicht als Eingabe registriert. Vier weitere enthielten keine gültigen Pixel. Die zehn früher nur zur Gegenprobe verwendeten Ansichten erhielten jetzt ebenfalls eine eigene Suche. Dadurch wächst die Zahl fester Formvergleiche von 884.723 auf 966.043. Beide Angaben gehören zu ihrem jeweiligen Prüfstand.

| Messung | Ergebnis |
| --- | --- |
| 132 Fenster, 242 auswertbare Ansichten | 1.093.844 Standardprüfungen, drei Meldungen, vier weitere durch Feinsuche. Kein beidseitiges Bestehen der Standardform. |
| Benachbarte helle Flächen | Eine strenge Meldung unter 50.958 Prüfungen. Lada 6 fällt im Gegenbild auf null. |
| 1.885 vollständige Richtungsfelder über alle Blicke | 1.615 auswertbar, 697 mit geeignetem Paar, 98 mit 9/9. Davon 16 ohne Gegenwert. Sechs Paare in fünf Feldern erreichen erneut 9/9. Zwei stammen aus A26-A3. |
| 8.421.568 Mittelpunkt-Radius-Paare je Konturtyp | Positiver Gegenwert am gewählten Maximum bei 11 von 211 dunklen Zentren, 0 von 208 Bögen und 0 von 205 Linienwinkeln mit gültigem Gegenwert. |

Die schwache Übertragung bei Bögen und Linienwinkeln ist ein Grund, die Empfindlichkeit gegenüber Versatz und Helligkeitsumkehr gesondert zu prüfen. Aus den Nullwerten folgt keine Abwesenheit solcher Formen. Für weitere Versuche halte vorab ein neues Gebiet zurück, protokolliere auch alle Fehlversuche und prüfe auf Gelände mit ähnlicher Textur. Stereo, Höhenmodelle, Geländekontext und Kontrollen über Fenstergrenzen bleiben eigenständige Folgeprüfungen. Nicht jedes Fenster hat diese Daten.

Die damaligen offenen Beiträge [#14](https://github.com/AlexanderR1991/VENUS/pull/14), [#18](https://github.com/AlexanderR1991/VENUS/pull/18) und [#22](https://github.com/AlexanderR1991/VENUS/pull/22) waren keine integrierten Messfenster. Bei der Integration mit B078-232 wurde [Atla](../atla-pairs/) als vorhandenes Lernbeispiel mit seinen ursprünglichen Belegen abgeglichen. Die 16 Fenster aus [Lada Nord](../lada-north/) und 96 aus [sechs weiteren Streifen](../transects/) überschneiden sich weder untereinander noch mit den damaligen 164 registrierten Quellrechtecken. Der Atlas zeigt sie separat. Erst nach vollständigem Nachtest mit verifizierten Eingaben und Sichtung aller auswertbaren Ansichten dürfen sie in die Bilanz. Dann die Überschneidung mit dem aktuellen Bestand erneut prüfen und die betreffenden Archivpunkte ablösen.

## Wiederholen, ergänzen, nachprüfen

```bash
python -m tools.survey next
python -m tools.survey show --id PIA00149
python -m tools.survey review --id B078-200 --jobs 2 --check
python -m tools.survey review --all --jobs 4 --check
python -m tools.survey check
```

- `review` nutzt den Cache. Mit `--download` holt es fehlende registrierte Streifen nach. Die Quelle und SHA-256 der dekodierten Werte müssen übereinstimmen. Fehlende versionierte Atlasdateien aus Git wiederherstellen. Mit `--check` werden vorhandene Messungen neu berechnet und exakt verglichen. Ohne diese Option entstehen bei neuer Version zusätzliche Belege.
- `work` übernimmt einen Auftrag, reserviert seine Kennung lokal und kontrolliert sowohl Grundmessung als auch Nachtest durch Wiederholung. Eine Unterbrechung kann schon einen Grundbeleg hinterlassen. Nachprüfung und zweiter Blick speichern neue Belege erst nach zwei übereinstimmenden Durchläufen. Bei einem Abbruch führt `next` im selben Arbeitsstand zur nächsten offenen Prüfung. Auch nach der Bildprüfung haben `stage`, `priority` und `build` Vorrang vor neuen Flächen. Sie gelten für den gesamten Atlas und tragen darum `job: null`. Siehe [Wiederanlauf](../../AGENTS.md#einstieg-und-wiederanlauf). Die Offlineprüfung vergleicht Eingaben, Kennungen, Zählungen, Quellen, Register und Kartenexport. Sie wiederholt keine teuren Pixelberechnungen.
- Die Kennung der Grundmessung stammt aus [survey_grid.py](../../tools/survey_grid.py). Die [Nachprüfung](../../tools/survey_review.py) bindet unabhängig davon die zusätzlichen Messmodule ein. Ergänze bei neuen Modulen die Liste in `method()`. Änderungen dort öffnen die Nachtests erneut. Vorige Versionen bleiben als Belege erhalten. Frühere Versuche mit anderen Methoden werden nie stillschweigend umbenannt.

## Prüfprioritäten vor dem Export

1. Nach numerischer Wiederholung und [Bildprüfung](visual.md) mit `python -m tools.survey stage` nur die Grundregister erstellen. `python -m tools.atlas_priority --pending` liefert für neue oder geänderte Einträge vom Typ `visual` und `finding` jeweils den Schlüssel und die SHA-256-Prüfsumme.
2. Jeden Punkt einzeln am Bild prüfen. Passen Ort, Maßstab und Form zusammen? Welche geologische Erklärung passt zum Umfeld? In [geology.json](geology.json) unter genau diesem Schlüssel `place` und `geology` eintragen. Bei `finding` die Messstelle gezielt öffnen und zusätzlich `vision` beurteilen. Die ursprüngliche Bildnotiz bleibt erhalten. Mögliche Werte sind `support`, `mixed`, `against` und `missing`. Bei `geology` steht `against` für eine gut passende natürliche Erklärung.
3. Die Einordnung `geo` und den unterscheidenden Folgetest `test` jeweils auf Deutsch und Englisch (`de`, `en`) formulieren. Erst nach dieser Prüfung die gemeldete Prüfsumme als `input` übernehmen. Ganze Radaraufnahmen separat in [scenes.json](scenes.json) unter der Bildkennung ohne Präfix beurteilen. Die Priorität einer Szene gilt nur für die Gesamtansicht.
4. Sobald `--pending` das leere Objekt `{}` ausgibt, `python -m tools.survey build` und `python -m tools.survey check` ausführen. Die [Prioritäten im Atlas](../../site/media/radar/priorities.json) folgen den [Farbregeln](colours.md). Frühere Bewertungen bleiben als historische Daten erhalten. Keine Wiederholung desselben Materials liefert eine unabhängige Bestätigung.

## Wie das Gedächtnis wächst

Jede registrierte Ansicht liefert auch abgelehnte Maxima, Gegenwerte und den Umfang der Prüfung. Die [Fragenliste](questions.jsonl) entsteht automatisch aus den Einzelbelegen. Pro 9/9-Paar, Formmeldung und ausgewähltem Konturvergleich stehen dort Kennung, Blick, Position, Prüffamilie, Beobachtung, Quelle und nächste Gegenprobe. Diese Liste enthält auch verschiedene Tests am selben Ort. Sie ist keine Fundzählung. `show` liefert die Werte zu jeder Frage über die Fensterkennung.

Wenn sich durch eine Beobachtung die Interpretation ändert, füge unter `lessons/` eine neue JSON-Datei nach dem [Beispiel A27](lessons/002-artemis.json) hinzu. Benenne sie nach `id`, wähle eine fortlaufende Nummer und verweise mit `source` auf den konkreten Messbeleg. Notiere `window`, `channel`, `note`, `limit` und `nextTest`. Eine Korrektur verweist mit `supersedes` auf die frühere ID. Verändere frühere Lektionen nicht. Führe `build` und `check` aus. Eine neue Lektion verändert weder Messwerte noch Schwellen. Die nächste KI soll angeben, welche ihrer Aussagen durch welche Gegenprobe scheitern könnte.

## Was automatisch auf die Website kommt

[Der Export](../../tools/atlas_findings.py) behält die zwölf vorrangigen regulären Meldungen. Bis zu zwei strenge Zusatzmeldungen, das Referenzfeld A3, ein weiteres stabiles Richtungspaar und maximal ein Vergleich je Konturtyp können hinzukommen. Das Richtungspaar muss im Gegenbild mindestens 6/9 und beide Ganzfeldtests erreichen. Bei Konturen verlangen wir mindestens vier versetzte Kontrollen, ein höheres Maximum im Ausgangsbild und einen positiven Gegenwert. Für die Reihenfolge zählt der schwächere Wert. Ein leeres Fach bleibt leer. Die Auswahl ist redaktionelle Priorisierung für eine Nachprüfung. Rohdaten, Bewertungsfarben und das Flächenregister bleiben voneinander getrennt.

Der [Ablauf](../../.github/workflows/survey-pages.yml) läuft nach Übernahme eines Suchbelegs in `main`. Er überprüft Register und Website erneut. [Die Veröffentlichung](../../tools/survey_pages.py) verlangt einen zugehörigen zusammengeführten PR mit grünen Prüfungen, den aktuellen Hauptzweig und einen passenden Vorgänger der Website. Sie aktualisiert `gh-pages` ohne erzwungenes Überschreiben und vergleicht öffentliche Dateien byteweise. Bei Abweichungen den neueren Stand abgleichen und zuerst die Ursache beheben. Ein erneuter Start für denselben Stand ist möglich. Der Ablauf genehmigt und mergt keine Beiträge selbst.

**English.** The area ledger answers where and when. Review receipts answer which tests, including failed fixed comparisons, were applied to each look. Use `show` for one record. `review --all --check` reruns existing evidence. `check` verifies the offline exports. Questions are generated, lessons require a source and a falsifiable follow-up. Follow the [visual workflow](../../.agents/skills/venus-search/SKILL.md) before export. Only a green, merged survey PR can trigger the Pages release.
