# Wie viel der Venus haben wir gescannt?

[Fortschritt am Globus](https://alexanderr1991.github.io/VENUS/suche.html#radar) · [Aktueller Stand mit Messprotokollen](../site/media/radar/scan-progress.json)

Der Balken zeigt, welcher Anteil der gesamten Venusoberfläche in den ausgewerteten Radarfenstern liegt. Wir zählen die gültigen Flächen der kombinierten [Pyramiden- und Gittersuche](layers/) im Magellan-FMAP-Raster. Die 14 Bildbeispiele im Atlas sind eine Auswahl. Die Zahl der Treffer, die Zahl der geprüften Schablonen und die Wasserhöhe spielen für die Fläche keine Rolle.

## Flächenrechnung

- Ein gültiger Bildpunkt nach der Breitenkorrektur entspricht näherungsweise 75 × 75 Metern. Die Bezugsfläche ist die Kugeloberfläche mit dem [FMAP-Radius von 6.051 km](../atlas/sources.json), rund 460 Millionen km².
- Wo [beide Blickrichtungen](paired/) vollständig durchsucht wurden, addieren wir die gültigen Zellen beider Bilder und ziehen die gemeinsamen Zellen einmal ab. Ein gezielter Gegenblick fügt keine Fläche hinzu.
- Ein wiederholter Ausschnitt zählt einmal. Fehlt bei zwei Wiederholungen die gemeinsame Maske, zählt konservativ die größere gültige Fläche. Teilüberlappungen erfordern vor der Veröffentlichung eine gemeinsame Maske.
- Unverortete JPEGs, Datenlücken, künstliche Testbilder, frühere Einzelverfahren und die grobe globale Höhenprüfung zählen nicht mit.

Die Fläche beschreibt die eingespeisten Daten vor dem größenabhängigen Randabzug. An Rändern und Lücken können Formen entgehen. Die Pyramidensuche prüft Seitenlängen von 1,5 bis 12 km. Die Vergrößerung unter „Details“ zeigt die Strecke von null bis ein Prozent der Venusoberfläche.

## Neue Messreihen

Der [Generator](../tools/scan_progress.py) liest die kombinierten Protokolle unter `research/layers/**/run.json` und die gepaarten `research/paired/**/*-run.json` mit zugehörigen Fensterlisten. Nur kompatible Messreihen gehören in diese Reihe. Bei einer geänderten Suchmethode die Auswahl und die Methodenkennung überprüfen und frühere Ergebnisse nur nach passender Neuauswertung übernehmen.

Nach dem Eintragen einer Messreihe `python tools/scan_progress.py --write` ausführen und die erzeugte JSON-Datei mit einchecken. Ohne `--write` prüft der Befehl den Stand. Die Seitenprüfung vergleicht die veröffentlichte Zahl in beiden Sprachen mit den Messreihen. Der Balken zeigt den Stand der letzten Veröffentlichung.
