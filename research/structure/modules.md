# Folgt auf drei ähnliche Muster ein viertes?

**In 20 unveränderten Magellan-Fenstern bestand keine Reihe alle Prüfungen.** Bei vier Reihen sahen die Stellen auf halbem Weg den gesuchten Mustern zu ähnlich. Das kann etwa bei durchgehenden Bändern passieren. Die Suche prüft eine bestimmte Geometrie im Radarbild. Sie kann weder ein Bauwerk belegen noch andere Formen ausschließen.

[Messwerte je Fenster](modules.json) · [Suchverfahren](../../tools/module_rows.py) · [Tests](../../tests/test_pyramids_modules.py)

## Von der Ecke zur Reihe

An 33.484 markanten Bildpunkten prüfen wir vier Abstände von nominal 32, 48, 64 und 80 Pixeln. Im örtlich entzerrten 75-m-Raster entspricht das etwa 2,4 bis 6,0 km. Die Richtung variiert in Schritten von 15°. Drei ähnliche Bildausschnitte geben die Lage des vierten vor.

| Stufe im Originalbild | Anzahl |
| --- | ---: |
| Prüflagen mit gültigem zweitem und drittem Ort | 2.680.520 |
| Davon mit ähnlichem zweitem Muster | 4.473 |
| Davon mit drei ähnlichen Mustern | 107 |
| Wegen Rändern oder Lücken offen | 30 |
| Vollständig prüfbare Dreiergruppen | 77 |
| Nach allen Kontrollen bestätigte Reihen | 0 |

Jeder Ausschnitt liefert 7 × 7 geglättete Helligkeitswerte. Für alle elf Prüfstellen muss jeweils die gesamte Umgebung von 27 × 27 Pixeln gültig sein. Die vier Muster brauchen genügend Kontrast, Helligkeitsänderungen entlang zweier Achsen und paarweise eine normierte Korrelation von mindestens 0,82.

An **beiden** Enden prüfen wir je zwei seitlich um rund 28 Pixel versetzte Orte. So kann eine umgekehrte Suchrichtung die Kontrolle am anderen Ende nicht umgehen. Die Übereinstimmung muss die seitlichen Vergleiche und die drei Vergleiche auf halber Strecke um mindestens 0,18 übertreffen. Die vier an der letzten Kontrolle gescheiterten Reihen sind nach Nähe zusammengefasst. Die 77 Dreiergruppen zählen einzelne Prüflagen und können sich überlappen. Nur bei Adivar und Maat Mons lag zusätzlich eine zweite Ansicht für eine Nachmessung vor.

## Künstliche Reihen auf echten Hintergründen

Je drei Richtungen in 19 Fenstern ergeben 57 Versuche pro Zeile. Im Fenster PIA00149-A3-W fehlten die Daten für den gewählten Testausschnitt. Die eingesetzten Motive hatten einen Abstand von rund 48 Pixeln und eine Amplitude von 60 Graustufen.

| Einsatz | Am Sollort gemeldet | Meldungen insgesamt |
| --- | ---: | ---: |
| Vier gleichmäßig verteilte Motive | 53/57 | 76 |
| Nur drei Motive | 0/57 | 0 |
| Viertes Motiv seitlich versetzt | 0/57 | 0 |

Für eine Zuordnung dürfen beide Endpunkte höchstens 18 Pixel vom Soll abweichen. Die Reihenfolge spielt keine Rolle. Pro Einsatz zählt höchstens ein Wiederfund. Es gab 23 weitere Meldungen in Bildern mit vier eingesetzten Motiven. Mehrfachmeldungen sind möglich. Die Versuche teilen sich Hintergründe und simulieren keine physikalische Radarstreuung. Aus ihnen folgt keine globale Fehlalarmquote.

## Reproduktion

Im Projektstamm mit den Paketen aus `requirements-scan.txt` und den gespeicherten Radarfenstern ausführen. Der zweite Befehl erzeugt einen neuen Bericht und überschreibt keine vorhandene Datei.

```bash
python -m unittest discover -s tests -p 'test_pyramids_modules.py' -v
python -m tools.module_rows --out module-rows-local.json
```
