# Was passiert, wenn zwei helle Seiten nebeneinander liegen?

**Bei mittlerem Kontrast fand die bisherige Suche an 84 neuen Positionen keine der eingesetzten Formen mit zwei benachbarten hellen Seiten. Der zusätzliche Filter fand 81.** Allerdings reagierte er ebenso auf alle 84 einfachen, diagonal zweigeteilten Quadrate. Mit einer strengeren Prüfung blieben 53 der 84 gesuchten Muster und 2 der 84 täuschend ähnlichen Quadrate übrig.

Diese Zahlen beschreiben künstliche Helligkeitsmuster auf sieben bekannten Magellan-Hintergründen. Das Experiment liefert keine neuen Fundorte auf der Venus. Die [bisherige Suche](../layers/), ihre Bewertungen und die Flächenbilanz bleiben unverändert.

[Ergebnisse je Bild](results.json) · [Suchverfahren](../../tools/pyramid_sidelook.py) · [Versuchsaufbau](../../tools/benchmark_sidelook.py) · [Tests](../../tests/test_pyramids_sidelook.py)

## Der Tausch

Der [bisherige Test](../../tools/pyramid_injection.py) legt vier dreieckige Helligkeitsänderungen in ein gedrehtes Quadrat. Die Anregung für den zweiten Fall gab die [JPL-Beschreibung einer Radaraufnahme von Gizeh](https://www.jpl.nasa.gov/images/pia01793-space-radar-image-of-giza-egypt-with-enlargement/). Wir tauschen nur die zweite und dritte Zahl. Die Werte gehen vor der Drehung von rechts über unten und links nach oben.

- **A** wechselt zwischen hell und dunkel mit den Faktoren +1, −0,66, +0,73 und −1.
- **B** hat zwei benachbarte helle Seiten mit den Faktoren +1, +0,73, −0,66 und −1.

Jeder Faktor wird mit 20, 40 oder 80 Graustufen multipliziert und zum Hintergrund addiert. Das Ergebnis wird auf 1 bis 255 begrenzt. Die Modelle teilen sich Position, Winkel und Seitenlänge. Die vier Helligkeiten sind frei gewählt. Radarstreuung, Schatten, perspektivische Verschiebung und Verschüttung werden hier nicht simuliert.

## Wiederfunde

Jede Zelle zeigt **Wiederfunde von 84** und in Klammern **weitere Meldungen ohne Zuordnung**. Bei einem Wiederfund dürfen der Mittelpunkt um höchstens 15 % der Seitenlänge, die Seitenlänge um 20 % und der Winkel um 10° modulo 90° abweichen. Jede Position zählt einmal. Eine weitere Meldung kann auch ein ungenau lokalisierter Einsatz sein.

| Positionen | Muster | Graustufen | v1 | v1 + Zusatzfilter | v1 + strenger Zusatzfilter |
|---|---|---:|---:|---:|---:|
| Neu | A | 20 | 58 (1) | 58 (3) | 58 (1) |
| Neu | A | 40 | 82 (0) | 82 (1) | 82 (0) |
| Neu | A | 80 | 84 (0) | 84 (0) | 84 (0) |
| Neu | B | 20 | 0 (0) | 47 (2) | 8 (0) |
| Neu | B | 40 | 0 (0) | 81 (0) | 53 (0) |
| Neu | B | 80 | 34 (0) | 84 (0) | 81 (0) |
| Pilot | A | 20 | 57 (0) | 57 (1) | 57 (0) |
| Pilot | A | 40 | 81 (0) | 81 (1) | 81 (0) |
| Pilot | A | 80 | 84 (0) | 84 (0) | 84 (0) |
| Pilot | B | 20 | 0 (0) | 54 (1) | 15 (0) |
| Pilot | B | 40 | 0 (0) | 82 (1) | 60 (0) |
| Pilot | B | 80 | 35 (0) | 84 (0) | 84 (0) |

Die Pilotreihe wiederholt exakt die 84 Formen aus dem ersten Versuch, einschließlich der Zufallsstarts 749021 bis 749027. Für die Entwicklung des Zusatzfilters dienten gesonderte Einsätze mit den Starts 81563 bis 81565. Die neue Serie verwendet andere Bildspalten, Winkel und Größen mit den Starts 483019 bis 483025. Ihre 84 Positionen wurden erst nach Festlegung der Regeln geprüft. Die neuen Seitenlängen liegen im Bereich 32 bis 104 Pixel, entsprechend nominal 2,4 bis 7,8 km. Die Wiederholungen mit anderen Kontrasten sind voneinander abhängig. Eine unabhängige Prüfung auf unbekannten Landschaften steht aus.

## Wie leicht lässt sich die Suche täuschen?

Jede Kontrollform wurde bei 40 Graustufen auf dieselben 84 neuen Positionen gesetzt. Hier zählen **Verwechslungen**. In allen vier Reihen gab es keine weiteren Meldungen außerhalb der Zuordnungstoleranz.

| Kontrollform | v1 | v1 + Zusatzfilter | v1 + strenger Zusatzfilter |
|---|---:|---:|---:|
| Gleichmäßig aufgehelltes Quadrat | 0 | 0 | 0 |
| Zweigeteilte Kreisscheibe | 0 | 0 | 0 |
| Zweigeteiltes Rechteck im Verhältnis 2 zu 1 | 0 | 0 | 0 |
| Diagonal geteiltes Quadrat mit nur zwei Helligkeitsstufen | 0 | 84 | 2 |

Auf den sieben unveränderten Bildern meldete kein Filter eine Form. Die Stichprobe erlaubt keine globale Fehlalarmquote. Gerade bei schwachen Kontrasten verliert die strengere Prüfung viele gesuchte Muster. Vor einem großflächigen Einsatz sollten beide Verfahren an neuen, räumlich getrennten Gebieten mit natürlichen Bruchsystemen und an realistischeren Testbildern verglichen werden.

## Wie der Zusatzfilter prüft

1. **Vorschläge.** Auf um Faktor 3, 6 und 12 gemittelten Bildern vergleicht der Filter diagonal geteilte Quadrate mit 7, 9, 11 und 13 Pixeln Seitenlänge in 15°-Schritten. Der Betrag der lokal normierten Korrelation muss mindestens 0,60 erreichen. Diese Auswahl lässt beide Kontrastvorzeichen zu. Ort, Drehung und Größe werden lokal in zwei Stufen verfeinert. Fehlstellen oder Bildränder im Prüfbereich schließen die Lage aus.
2. **Form.** Die Bewertung nutzt ein gedrehtes Raster von 53 × 53 Punkten. Das Quadrat muss besser zum Bild passen als drei geteilte Kreisscheiben. Entscheidend ist das Minimum aus erklärtem Varianzanteil, Unterstützung der schwächsten Außenkante, Unterstützung der schwächsten Hälfte der trennenden Diagonalen, Abstand der hellen und dunklen Gruppen geteilt durch 30 und dem 0,9-Fachen der Quadratkorrelation. Die Schwelle 0,65 ist eine Arbeitsannahme. Die Zahl ist keine Wahrscheinlichkeit.
3. **Zusatzprüfung.** Das Merkmal `four_face` fordert auf jeder Hälfte der zweiten Diagonalen an mindestens 9 von 12 Punkten mehr als vier Graustufen Kontrast mit je einheitlichem Vorzeichen. Auch der natürliche Hintergrund kann solche Unterschiede erzeugen.
4. **Zusammenführen.** Zuerst bleiben alle bisherigen v1-Meldungen erhalten. Eine neue Meldung entfällt, wenn ihr Abstand zu einer bestehenden weniger als 36 % der größeren Seitenlänge beträgt. Die beiden Formwerte werden nicht gegeneinander sortiert. Der strenge Modus filtert anschließend nur die neuen Meldungen.

## Nachrechnen

Im Repository-Stamm mit den [Abhängigkeiten](../../requirements-scan.txt) ausführen. Die Messung selbst arbeitet lokal. Die sieben Originalraster werden anhand ihrer Prüfsummen kontrolliert. Die tatsächlich verwendeten Bibliotheksversionen stehen im [Messprotokoll](results.json).

```sh
python -m unittest discover -s tests -p 'test_pyramids_sidelook.py' -v
python -m tools.benchmark_sidelook --jobs 4 --check
python -m tools.benchmark_sidelook --jobs 4 --out eigener-lauf.json
```

Für ein einzelnes lokal entzerrtes, zweidimensionales NumPy-Raster mit quadratischen Pixeln und Grauwerten von 0 bis 255 fehlende Werte zuerst als NaN kennzeichnen. `--combined` erhält die bisherigen Meldungen, `--strict` aktiviert die zusätzliche Prüfung. Die strenge Einstellung ist die Voreinstellung. Für eine gesonderte Diagnose schaltet `--no-strict` die Zusatzprüfung ab.

```sh
python -m tools.pyramid_sidelook bild.npy --combined --strict
```

## Hält das Ergebnis auf anderen Bildflächen?

Nach der Festlegung der Regeln haben wir acht weitere Aufnahmen geprüft. In den sechs Streifen um Maxwell Montes und Alpha Regio teilt kein Fenster einen Bildpunkt mit den sieben Ausgangsfenstern oder mit einem anderen Streifen. Sie liegen dennoch in der Nähe bekannter Landschaften. Zwei Rechtsblicke auf Adivar und Maat Mons zeigen dieselben Orte wie zwei Ausgangsfenster. Deshalb führen wir diese beiden Bilder getrennt.

Die Bilder stammen aus den früheren [Randprüfungen](../east-west/) und dem [registrierten Atlas](../../atlas/registered.json). Der Versuch ändert die **Flächenbilanz der ursprünglichen Suche** nicht. Auf den acht unveränderten Bildern blieb jede Suche ohne Treffer über der Schwelle. Daraus folgt keine Aussage über Abwesenheit oder Herkunft realer Strukturen.

| Bildmaterial | Form bei Amplitude 40 | Positionen | Bisher | Erweitert | Erweitert und streng |
| --- | --- | ---: | ---: | ---: | ---: |
| Sechs Streifen | A · gegenüber | 50 | 47 | 47 | 47 |
| Sechs Streifen | B · benachbart | 50 | 0 | 45 | 21 |
| Sechs Streifen | Zweifarbiges Quadrat | 50 | 0 | 48 | 2 |
| Zwei Rechtsblicke | A · gegenüber | 23 | 22 | 22 | 22 |
| Zwei Rechtsblicke | B · benachbart | 23 | 0 | 20 | 13 |
| Zwei Rechtsblicke | Zweifarbiges Quadrat | 23 | 0 | 22 | 0 |

In jeder der drei Versuchsreihen mit sechs Streifen gab es beim lockeren Verfahren je eine zusätzliche Meldung außerhalb der Zuordnungstoleranz. Bei den Rechtsblicken gab es keine. Wir verwerfen das zweifarbige Quadrat als Modell für vier unterscheidbare Flächen. In dieser Zeile zählt jede Zuordnung als Verwechslung.

Die Bilddaten werden vor der Auswertung über Maße und SHA-256 der Grauwerte verifiziert. Lage, Drehung und Größe der synthetischen Formen bestimmten wir einmal pro Bild mit den Zufallsstarts 392611 bis 392618. Von 80 geplanten Positionen entfielen sechs in Maxwell West und eine bei Maat Mons. Im Quadrat von 205 × 205 Pixeln um diese Positionen lagen Datenlücken. Sie wurden vor der Auswertung ohne Ersatz ausgeschlossen. Die gültigen Positionen sind für die drei Varianten identisch. Für eine belastbare Aussage zur Übertragbarkeit brauchen wir weitere geologisch unterschiedliche Gebiete.

[Messwerte je Bild](transfer.json) · [Berechnung](../../tools/sidelook_transfer.py) · [Interaktiver Vergleich](https://alexanderr1991.github.io/VENUS/#licht)

```sh
python -m tools.sidelook_transfer --check
python -m tools.sidelook_transfer --out mein-vergleich.json
python tools/sensitivity.py --check
```

Der letzte Befehl überprüft den kleinen Datensatz, aus dem die Website die Balken zeichnet. Nach einer geprüften Änderung beider Berichte erzeugt `python tools/sensitivity.py --write` diesen Auszug erneut.

### English summary

The original detector missed all 84 synthetic patterns with adjacent bright faces at the middle amplitude on seven familiar backgrounds. The extension recovered 81 of them but also matched every two-tone square. Requiring evidence of the second diagonal reduced those figures to 53 and 2. On six neighbouring strips with no shared pixels, the strict method recovered 21 of 50 targets and misclassified 2 of 50 controls. Two reverse looks at familiar locations are reported separately. No unmodified image produced a detection at the working threshold. These intensity patterns are simplified controls. Real radar geometry, weathering and geological confounders remain open questions.
