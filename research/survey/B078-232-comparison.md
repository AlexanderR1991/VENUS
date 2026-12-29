# B078-232 · Gleiche Abstände, anderes Muster

**Die Richtungen aus A3 und A4 in V078-237 passen jeweils nur im eigenen Feld.** Der direkte Tausch und der Tausch mit vertauschten Abständen liefern in beiden Richtungen 0 von 9 Ausschnitten. Die im [ersten Bericht](B078-232.md) noch offene Gegenprobe aus [Lektion 028](../review/lessons/028-transfer-237.json) ist damit für den Linksblick beantwortet. Der Rechtsblick fehlt.

![Die Nachbarfelder A3 links und A4 rechts in V078-237](../../site/media/radar/B078-232-237.svg)

Links A3, rechts A4. Jedes Feld ist 28,8 km breit. Die beiden hellen Schrägzüge ändern ihre Richtung. Die gemessenen Abstände geben an, bei welcher Verschiebung sich Radarhelligkeiten wiederholen. Sie reichen allein nicht aus, um ein Gitter zu erkennen.

## Gleiche Abstände, verschiedene Winkel

Die Tabelle ordnet die Richtungen nach der Verschiebung in Kilometern. Beide lokal ausgewählten Paare erreichen 9 von 9 überlappenden Ausschnitten und bestehen beide Ganzfeldfilter. Für die Übertragung bleiben die beiden Winkel fest. Beim zweiten Versuch tauschen nur die beiden Abstände ihre Plätze.

| Quelle → Ziel | Richtung bei 3,900 km | Richtung bei 5,475 km | Kleinerer Zwischenwinkel | Unverändert | Abstände getauscht |
| --- | ---: | ---: | ---: | ---: | ---: |
| A3 → A4 | 153° | 57° | 84° | 0/9 | 0/9 |
| A4 → A3 | 81° | 15° | 66° | 0/9 | 0/9 |

In allen vier Fällen scheitern auch beide Ganzfeldfilter. Die Zusatzfrage lautet, ob eine gemeinsame Drehung beider Richtungen den Unterschied erklären kann. Sie erhält den eingeschlossenen Winkel. Hier unterscheiden sich die Winkel um 18°.

Bei der [Drehprobe](B078-232-rotation.json) addieren wir zu beiden ursprünglichen Richtungen jeweils 0° bis 177° in 3°-Schritten. A3 erreicht in A4 stets 0/9. In Gegenrichtung ergibt sich bei 168° das Maximum von 2/9 trotz beider bestandener Ganzfeldfilter. Die beiden Richtungen werden bei diesem Versuch gemeinsam gedreht. Die 120 Ergebnisse sind abhängig, die beiden Felder nachträglich ausgewählt. Die [zwei Fragen](../review/questions.jsonl) nach einem Gegenblick bleiben offen.

**Gegenprobe über den ganzen Streifen.** Für das [vor Sichtung festgelegte Paar](https://github.com/AlexanderR1991/VENUS/commit/d69e30c7c4ae429e4a2cb9158dc85abf33d732b8) aus V078-227 A2 gelten 120° bei 5,700 km und 159° bei 3,375 km. Die 64 Linksfelder ergeben erneut 60-mal 0/9, dreimal 1/9 und einmal 2/9. In Stereo sind [14 Felder vollständig](B078-232-stereo-fields.json). Alle 14 ergeben 0/9. In 50 weiteren Stereofeldern fehlen Daten. Rechts fehlt die gesamte Abdeckung.

## Zwei Sichtungen derselben acht Aufnahmen

Beide KI-Lesungen begannen mit unmarkierten Bildern. Fünf der acht Aufnahmen wurden in beiden Sichtungen für eine Detailprüfung ausgewählt. Die Bildkennungen stimmen überein, die gewählten Ausschnitte unterscheiden sich. Als erste Sichtung gilt hier der [Atlasstand aus #43](../review/runs/visual/B078-232-eb38a0bf35b6cd13.json). Die [zweite Sichtung](B078-232-second.json) entstand parallel mit eigenen [Erstnotizen](https://github.com/AlexanderR1991/VENUS/commit/739c98d9dc9e0c2cd3b29d6fb23d5a5001ddeba5). Sie lässt sich in der Galerie unter **Zweitsicht** aufklappen. Die Farbe gehört zum ursprünglichen Prüfpunkt.

| Bild | Mitte im Atlas (x, y) | Zweite Mitte (x, y) | Rasterabstand | Merkmal der Zweitsicht |
| --- | ---: | ---: | ---: | --- |
| [232](../../site/media/radar/B078-232-detail-232.svg) | 632, 510 | 625, 506 | 0,60 km | Heller Kern im offenen Saum |
| [234](../../site/media/radar/B078-232-detail-234.svg) | 1.093, 260 | 1.041, 252 | 3,95 km | Knick am linken Ende der beiden Linien |
| [235](../../site/media/radar/B078-232-detail-235.svg) | 347, 164 | 388, 344 | 13,85 km | Nach unten schwächer werdende Linie abseits der Kreuzung |
| [238](../../site/media/radar/B078-232-detail-238.svg) | 1.108, 572 | 1.099, 574 | 0,69 km | Kurzer Bogen vor steilen Bändern |
| [239](../../site/media/radar/B078-232-detail-239.svg) | 135, 614 | 778, 684 | 48,51 km | Verzweigung am dunklen Feld, weit östlich der Sichel |

Der Abstand ist die Länge der Verbindung im Raster von 1.536 × 768 quadratischen Bildpunkten zu 75 m. Für 235 und 239 zeigt die rechte schwarze Bildhälfte den fehlenden Rechtsblick. Für die anderen drei Bilder ist rechts das separate Stereomosaik dargestellt. Die zweite Markierung in 239 und die Sichel sind verschiedene Orte. Beide Bewertungen als Urteil über dieselbe Stelle zu lesen wäre irreführend.

## Warum der Prüfpunkt zählt

![V078-234 am Knick, links der Linksblick und rechts das separate Stereomosaik](../../site/media/radar/B078-232-detail-234.svg)

**V078-234 · 41,278850° N, 160,151391° O.** Jede Hälfte zeigt 22,5 km Breite. Am linken Ende zweier flacher Linien biegt eine schmale Kante nach unten ab. Weiter nach Südwesten setzt sich eine Spur fort. Hier können zwei Rücken und eine einmündende Bruchlinie zusammentreffen. Für die Gegenprobe müsste man am rechten Ende prüfen, ob beide Linien zusammenlaufen oder sich getrennt fortsetzen.

An beiden Prüfmitten ergeben sich jeweils genau dieselben [Umgebungsblöcke](B078-232-offsets.json) wie in der [zweiten Rechnung](B078-232-context.json). Der 300 × 300 Pixel große Ausschnitt einschließlich Such- und Filterrand bleibt bei der Schätzung ausgespart. Positive x-Werte weisen nach rechts, positive y-Werte nach unten. Die Korrelation wird auf 65 × 65 Pixeln berechnet.

| Bild | Passende Blöcke | Versatz in Pixeln | Am versetzten Atlaspunkt | Zweite Mitte ohne Versatz | Zweite Mitte mit Versatz | Größter Betrag der acht Kontrollen an der zweiten Mitte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 234 | 12/12 | −43, +12 | +0,16146 | −0,06653 | +0,47675 | 0,07665 |
| 238 | 26/31 | −32, +13 | +0,34078 | +0,04707 | +0,38168 | 0,24273 |

An der Atlasmarke ist die Korrelation für 238 höher, an der zweiten Mitte für 234. **Die Rangfolge wechselt allein durch die Wahl des Ausschnitts.** Der vorher festgelegte [Randtest](B078-232-arcs.json) bleibt davon unberührt. Er gelingt in 234 und scheitert in 238, wo eine Spitze dunkler als das Innenfeld bleibt. Die beiden Lesungen verwenden dieselben Radaraufnahmen. Die zweite Versatzprüfung war nachträglich und liefert keine unabhängige Bestätigung für Bewegung, Form oder Entstehung.

In 232 steht nur einer der mindestens sechs benötigten Blöcke zur Verfügung. In 235 fehlt ein vollständiges Stereobild an der zweiten Prüfmitte, in 239 im ganzen Ausschnitt. Keine der fünf Zweitmarkierungen überschneidet sich bei 16 km zusätzlichem Suchradius mit dem LPI-Kraterkatalog. Unkartierte Ränder bleiben möglich.

## Bilanz und Wiederholung

Die [Grundmessung](runs/B078-232-8ebeed49bc341d49.json), die [numerische Nachprüfung](../review/runs/B078-232-3361b4008074b2fa.json), die [Nahtkontrollen](B078-232-controls.json), die Einträge im Fragenregister und alle acht Vorschauen waren in beiden Läufen bytegleich. Die acht Fenster tragen zusammen einmal 53.084 km² zur Gesamtfläche bei. Die ergänzenden Prüfungen erhöhen die Fläche um **0 km²**. Es bleibt bei 164 Fenstern, 274 Ansichten und 1.047.002 km². Der beste Formwert nach Feinsuche in diesem Streifen liegt bei 0,52913, unter der Schwelle 0,65.

[Lektion 031 · Tausch und Drehung](../review/lessons/031-rotation-237.json) · [032 · Stereoabdeckung](../review/lessons/032-stereo-fields-237.json) · [033 · Wahl des Prüfpunkts](../review/lessons/033-centre-234.json)

Im Projektstamm mit den gepinnten Abhängigkeiten ausführen. Die Zusatzprüfungen lesen die unveränderten Aufnahmen und vergleichen die Ergebnisse mit den gespeicherten Belegen.

```bash
python -m tools.survey_worker B078-232 --check --download --jobs 2
python -m tools.survey_stereo B078-232 --download
PYTHONPATH=. python research/survey/B078-232-rotation.py
PYTHONPATH=. python research/survey/B078-232-stereo-fields.py
PYTHONPATH=. python research/survey/B078-232-context.py
python -m tools.atlas_priority --pending
python -m tools.survey check
```

**Hinweis für B078-240.** V078-247 umfasst 2.801 statt 2.041 Quellspalten. Vor der Übernahme von Zusatzprüfungen mit gleich breiten Teilfeldern muss die Geometrie des letzten Fensters gesondert geprüft werden.
