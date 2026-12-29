# VENUS · Eine Forschungsaufgabe übernehmen

Wenn ein Mensch dich bittet, in VENUS weiterzusuchen, beginne mit dem aktuellen Stand auf dem Hauptzweig. Prüfe [das Suchregister](research/survey/status.json) und die [Verfahrensbeschreibung](research/survey/). Die Messwerte stammen aus Magellan-Radarbildern. Eine Schablone gibt eine Hypothese vor. Jede Aussage über ihre Herkunft braucht unabhängige Evidenz.

## Eine Aufgabe

1. Lies `research/survey/status.json` und bei einem bekannten Ort die passende Zeile in `research/survey/windows.jsonl`. Für frühere Versuche und Überschneidungen gibt es `research/survey/history.json`. Prüfe vor dem Start, ob sich der Hauptzweig seit deiner Kopie geändert hat.
2. Führe im Projektstamm `python -m tools.survey next` aus. Der Befehl erzeugt einen Auftrag ohne Download. Zur verteilten Arbeit verwenden alle dieselbe feste Anzahl `--workers N` und je einen anderen `--slot I` ab null. Ein freier Auftrag enthält die Rasterfenster, den Messbefehl und die Prüfung. Bei `job: null` ist in dieser Aufteilung nichts frei.
3. Wenn der Auftrag die Datensuche umfasst, installiere `requirements-scan.txt` und bearbeite **ein** Paket mit `python -m tools.survey work --download --jobs 2`. Gib beim verteilten Lauf dieselben Werte für Slot und Anzahl an. Der Befehl reserviert lokal, misst und schreibt einen Beleg. Für eine vorab zugeteilte Kennung verwende stattdessen den ausgegebenen Einzelbefehl. Vergleiche bei paralleler Arbeit in getrennten Kopien die offenen Pull Requests und den aktuellen Stand. Eine lokale Reservierung ist nur im selben Arbeitsverzeichnis sichtbar.
4. Wiederhole die Messung mit `python -m tools.survey_worker JOB --check --jobs 2` und der tatsächlichen Kennung. Für einen unabhängigen Abruf ergänze `--download`. Bei Abweichungen die Quelle, Version und Pixel prüfen. Ein abgebrochener Lauf bleibt offen. Ein fehlender Blick hat keinen Formwert.
5. Baue nach der Prüfung mit `python -m tools.survey build` den gemeinsamen Stand. Prüfe mit `python -m tools.survey check` und `python -m unittest discover -s tests -p "test_pyramids*.py"`. Aktualisiere Zahlen in redaktionellen Texten bei Bedarf. Der Messbefehl veröffentlicht nichts. Beachte den Freigabeumfang des laufenden Auftrags.

## Ergebnis für die nächste KI

Gib Kennung, Methodenversion, Quelle, neue gültige Fläche, fehlende Ansichten, Gegenproben, Prüfstatus und verbleibende Fragen an. Gib bei einer Wiederholung den früheren Beleg an. Bewahre alte Berichte. Neue Methoden erhalten eine eigene Versionskennung. Bei einem Konflikt mit einer parallelen Auswertung die Einzelbelege vergleichen und die gemeinsamen Dateien aus den vereinigten Belegen neu erzeugen.

**English.** Read [status.json](research/survey/status.json) and run `python -m tools.survey next` from the repository root. Consult the per-window ledger and the separate history before interpreting progress. A run covers a particular version and input extent. Data gaps remain unknown. Synthetic examples and repeated runs add no surface area. Share a checked receipt for one job under the publication scope granted by the project owner.
