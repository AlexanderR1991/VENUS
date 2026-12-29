# Blindtest · Erkennst du den Eingriff?

[Selbst ausprobieren](https://alexanderr1991.github.io/VENUS/#blindtest) · [English](https://alexanderr1991.github.io/VENUS/en.html#blindtest)

Sieben Landschaften der Venus, sieben Entscheidungen. In manchen Bildern haben wir die Helligkeit in vier dreieckigen Flächen verändert. Nach deiner Antwort siehst du die Auflösung und die Entscheidungen des bisherigen Filters und der strengen Kombination. Bei einem Eingriff kannst du zum Ausgangsbild wechseln. Die türkisfarbene Linie zeigt, wo wir das Quadrat eingesetzt haben.

Eine Runde zeigt jeden Ort genau einmal. Der Browser wählt für drei oder vier zufällige Orte die veränderte Version und mischt die Reihenfolge. Die Antworten bleiben im Arbeitsspeicher der Seite. Das erneute Spielen verwendet dieselben Ausschnitte.

## Was wird gemessen?

Mensch und beide Filter beantworten dieselbe Ja-Nein-Frage pro Bild. Hat jemand das Testmuster eingesetzt? Die Antwort für den Filter lautet Ja, sobald `pyramid_scan` beziehungsweise `combined_scan(strict=True)` irgendwo im gezeigten Bild mindestens eine Form ab dem Formwert 0,65 meldet. Der Wert ist keine Wahrscheinlichkeit. Für die beiden Varianten an jedem der sieben Orte prüfen wir zusätzlich, ob eine Meldung an der eingesetzten Stelle liegt.

Zu jedem der sieben Bilder gibt es ein unverändertes Bild und zwei Varianten. Von den sieben Mustern mit gegenüberliegenden hellen Seiten erkennen beide Verfahren sechs. Von den sieben mit benachbarten hellen Seiten erkennt die alte Suche keines, die [streng erweiterte Suche](../sidelook/) zwei. Auf den sieben unveränderten Bildern meldet keine Methode eine Form. Pro Runde wechselt bei den Eingriffen der Mustertyp vor dem Mischen ab. Der Ergebnisvergleich gilt nur für die sieben tatsächlich gezeigten Bilder.

Die Übung zeigt, wie Kontrast und Gelände die Erkennbarkeit beeinflussen können. Die vier Flächen sind ein vereinfachtes Helligkeitsmuster. Eine physikalische Simulation der Radarabbildung würde weitere Effekte erfordern. Die sieben Hintergründe sind aus der Entwicklung bekannt. Aus dieser kleinen Übung lassen sich weder die Trefferquote auf der Venus noch die Existenz von Bauwerken ableiten. Die künstlichen Muster gehen nicht in die Karte oder die gescannte Fläche ein.

## Herkunft und Wiederholung

Die Hintergründe stammen aus dem Magellan-Mosaik FMAP Left Look von NASA/JPL und USGS. [Quellen](../../atlas/sources.json) und [registrierte Fenster](../../atlas/registered.json) enthalten die Herkunft und Prüfsummen. Der Generator prüft die Originaldaten, wie beim [ersten Atlaslauf](../../tools/pyramid_atlas.py). Er gleicht die Rasterweite in Ost-West-Richtung an und rundet anschließend auf 8 Bit. Jedes Bild misst 144 × 144 Rasterzellen mit nominell 75 m Abstand, also rund 10,8 km je Seite.

Der [Generator](../../tools/blind_trial.py) wählt die Ausschnitte mit dem festen Startwert 417029. Das quadratische Muster mit vier Dreiecken folgt dem [Einsetzversuch](../../tools/pyramid_injection.py). Die zweite Variante vertauscht die Helligkeitsänderungen von Dreieck 2 und 3. Lage, Drehung, Seitenlänge und Kontraststärke stehen je Ort im [Datensatz](../../site/media/radar/blind.json). Die Position bezieht sich auf das reskalierte Fenster mit Ursprung links oben. Die PNG-Dateien enthalten dieselben Grauwerte, die der [Filter](../../tools/pyramid_layers.py) ausgewertet hat.

Ab dem Stammverzeichnis des Projekts mit Python 3.11 ausführen.

```sh
python -m pip install -r requirements-scan.txt
python -m tools.blind_trial --check
python -m unittest discover -s tests -p 'test_pyramids_blind_trial.py'
```

Der Vergleich prüft alle Bildpunkte und Entscheidungen unabhängig von der PNG-Kompression. Bei einer beabsichtigten Änderung erzeugt `python -m tools.blind_trial --write` die Datei neu.
