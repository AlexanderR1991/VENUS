# Gizeh 02 · Wo endet eine Kante?

**Keine der sechs untersuchten Radarflächen erfüllt die Gizeh-Geometrie.** Schon die beiden großen Quadrate blieben unter der Schwelle. In den Kontrollbildern zeigte sich dagegen, wie man ein rechtwinkliges Liniennetz von einem einzelnen, teilweise sichtbaren Grundriss unterscheiden kann.

![Vergleich künstlicher Signale auf 36 Venus-Hintergründen. Die Prüfung der Verlängerungen unterdrückt die 35 Meldungen im Liniennetz.](kanten.svg)

[Prüfplan](../../docs/giza-edges-plan.md) · [Erster Versuch](../giza.md) · [Rohdaten der Ost-West-Streifen](../east-west/README.md) · [Nord und Süd](../holdout.json) · [Auswertung](../../tools/edge_trial.py)

## Der Unterschied liegt außerhalb des Quadrats

Bei einem Gitter endet die Linie oft nicht an der Ecke. Sie läuft auf der anderen Seite weiter. In [Alpha Regio](https://science.nasa.gov/photojournal/venus-false-color-image-of-alpha-regio/) bilden sich durch kreuzende Bergrücken, Rinnen und Bruchzonen vieleckige Umrisse. Auch bei [Maxwell Montes](https://ntrs.nasa.gov/api/citations/19940026600/downloads/19940026600.pdf#page=169) sind sich kreuzende Grabensysteme dokumentiert. Das sind regionale Alternativen, keine geologische Zuordnung einzelner Pixel.

Wir legen aus den beiden großen Quadraten A und B nach dem [Gizeh-Messbuch](../giza.md) die Lage des kleinen Quadrats C fest. Dasselbe Quadrat wird am gespiegelten Mittelpunkt geprüft. Die Regeln für A und B bleiben streng. Für C vergleichen wir drei Lesarten.

1. **Vier Kanten.** Jede Seite erreicht mindestens 0,70. Das ist der bisherige Test.
2. **Drei genügen.** Eine Seite darf schwächer sein. Die Lage bleibt fest.
3. **Drei mit Ende.** Mindestens drei der starken Kanten haben auf beiden Verlängerungen einen Wert unter 0,70. Fehlt der Platz für die Messung, ist dieses Ergebnis offen.

Alle Messungen verwenden dieselbe Kontrastformel. In Einheiten der Seitenlänge reicht der mittlere Messabschnitt von −0,28 bis +0,28. Die beiden äußeren Abschnitte reichen von −1,21 bis −0,65 und von +0,65 bis +1,21. Dazwischen werden mögliche Ecken ausgelassen. Wir messen damit eine Abschwächung außerhalb des Quadrats. Eine exakte Endposition lässt sich daraus nicht bestimmen.

## Was passierte auf den Venusbildern?

Sechs räumlich getrennte Streifen des Magellan-Linksblicks, die bisher für andere Fragen verwendet wurden. Der Haupttest nimmt jeden Streifen im Ganzen, damit auch Anordnungen über Feldgrenzen hinweg eine Chance haben. Die Zahlen in den letzten beiden Spalten sind die schwächeren Kantenwertungen des gewählten Paares A/B, keine Wahrscheinlichkeiten. Beide Quadrate müssen mindestens 0,70 erreichen.

| Streifen und Messprotokoll | Vollständige Teilfelder | Paarprüfungen¹ | Ursprünglich | Verfeinert |
| --- | ---: | ---: | ---: | ---: |
| [Maxwell West](PIA00149-A3-W.json) | 4/8 | 22.082 | 0,438 | 0,264 |
| [Maxwell Ost](PIA00149-A3-E.json) | 8/8 | 28.465 | 0,429 | 0,058 |
| [Maxwell Nord](PIA00149-A3-external.json) | 4/4 | 14.963 | 0,483 | 0,356 |
| [Alpha West](PIA00147-B3-W.json) | 8/8 | 27.968 | 0,491 | 0,482 |
| [Alpha Ost](PIA00147-B3-E.json) | 8/8 | 27.130 | 0,483 | 0,429 |
| [Alpha Süd](PIA00147-B3-external.json) | 4/4 | 13.795 | 0,433 | 0,228 |

¹ Insgesamt **132.988 ursprüngliche und 1.415 zusätzliche Paarprüfungen**. Darunter sind viele benachbarte Varianten. Pro Streifen und Verfahren wird erst nach Auswahl des Paares die dritte Position geprüft. Die Verfeinerung sucht nach scharfen Übergängen, die endgültige Wertung nach kohärenten Kanten. Letztere kann dabei auch sinken.

In einer zweiten Auswertung derselben Daten prüfen wir die 36 vollständigen Teilfelder einzeln. Vier weitere Felder enthalten Lücken. In den ganzen Streifen sind nur betroffene Messflächen gesperrt. Der Einzeltest umfasst 191.758 ursprüngliche und 4.226 zusätzliche Paarprüfungen. Auch hier erreichte kein ausgewähltes Paar den Grenzwert. Die Felder enthalten dieselben Pixel wie die Streifen. Große Anordnungen können im Feldtest am Rand fehlen.

## Eine Auffälligkeit, die sich umkehrte

In den 36 kleineren Feldern zeigte sich nachträglich eine auffällige Verteilung. In sieben Fällen trug der vorhergesagte Ort C eine starke Kante, der Spiegelort in keinem. Die verfeinerte Wahl der Mittelpunkte ergab bereits Gleichstand. Deshalb wurde [vor der Gegenprobe](https://github.com/AlexanderR1991/VENUS/blob/44b067012729de2ccb40214dba8a572e08197a00/docs/giza-edges-plan.md) festgelegt, dieselbe einzelne Kante in 56 räumlich getrennten Teilfeldern der sieben ursprünglichen Atlasbilder zu zählen.

| Mindestens eine starke Seite | Nur an C | Nur am Spiegelort | An beiden | An keinem |
| --- | ---: | ---: | ---: | ---: |
| 36 Felder, ursprünglich | 7 | 0 | 0 | 29 |
| 36 Felder, verfeinert | 4 | 4 | 0 | 28 |
| 56 Vergleichsfelder, ursprünglich | 2 | 5 | 1 | 48 |
| 56 Vergleichsfelder, verfeinert | 2 | 5 | 0 | 49 |

**In den 56 Vergleichsfeldern schnitt der Spiegelort häufiger besser ab.** Insgesamt gab es im ursprünglichen Verfahren drei Felder mit mindestens einer starken Kante an C und sechs am Spiegelort. Ein Feld ging auf beiden Seiten ein. Die anfängliche Häufung bestätigt sich nicht.

Diese Zählung berücksichtigt auch schwache A/B-Paare und ist von der Grundrissprüfung getrennt. Keines der 56 Felder bestand schon die Paarprüfung. Die Kontrollflächen waren aus der Entwicklung bekannt. Sie liegen außerhalb der sechs Streifen, stammen aber aus demselben Radarprodukt. Alle 92 vollständigen Teilfelder gemeinsam sind daher keine unabhängige Stichprobe der Venus.

[56 Feldprotokolle](atlas.json) · [Code der Gegenprobe](../../tools/edge_followup.py) · [Durchlauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52390951079)

## Welche Formen täuschen den Filter?

In jeder der 36 vollständigen Flächen wurden zwei große ideale Kontrastquadrate eingesetzt. Die Suche ermittelte das Paar zunächst ohne C. Erst danach wurden unterschiedliche kleine Formen am wahren Zielort eingeblendet. Gemessen wurde stets an der **vom Algorithmus vorhergesagten** Position. Alle 36 verfeinerten Paare und ihre vorausberechneten Zielorte lagen innerhalb der im [Plan](../../docs/giza-edges-plan.md) festgelegten Toleranz.

| Eingesetztes Signal am Ziel | Vier Kanten | Drei genügen | Drei mit Ende |
| --- | ---: | ---: | ---: |
| Vollständiges Quadrat | 34/36 | 35/36 | 33/36 |
| Eine Seite abgeschwächt | 3/36 | 34/36 | 28/36 |
| Zwei benachbarte Seiten abgeschwächt | 0/36 | 4/36 | 2/36 |
| Kein drittes Quadrat | 0/36 | 0/36 | 0/36 |
| Rechtwinkliges Liniennetz | 35/36 | 35/36 | 0/36 |

**Die Verlängerungen helfen, kosten aber Empfindlichkeit.** Von 35 vermeintlichen Quadraten mitten im künstlichen Netz bleibt am Zielort keines übrig. Zugleich gehen bei einer abgeschwächten Seite sechs Meldungen gegenüber der einfachen Dreiseitenregel verloren. Für die strengere Zusatzprüfung gab es im Netz außerdem eine Meldung am Spiegelort, für die einfache Dreiseitenregel drei. In den anderen Varianten blieb der Spiegelort ohne Meldung.

Die Abschwächung verlief linear über 32 % der Seitenlänge. Der Hintergrund trug selbst Kontrast bei. In 32 von 36 Fällen lag am wahren Ort tatsächlich genau die vorgesehene Seite unter 0,70. In diesen 32 Fällen meldeten die drei Verfahren **0, 30 und 25** Formen. Eine vollständige Neusuche mit dem teilweise ausgeblendeten C lieferte in allen 36 Feldern dieselben Entscheidungen wie die vorher festgelegte Messung.

Die künstlichen Grundrisse hatten 85 Graustufen Kontraständerung vor Begrenzung auf 1 bis 255. Die größere A-Seite lag zwischen 48 und 60 Rasterzellen. Die Bildkopien stellen vereinfachte Signale auf echten Hintergründen dar. Sie bilden weder reale Alterungsprozesse noch die Streuung an dreidimensionalen Flanken ab. Die Werte lassen sich nicht als Treffer- oder Fehlalarmraten für den Planeten verwenden.

## Nachrechnen

Die Rechnungen verwenden nur die im Repository vorhandenen Raster. Python 3.11 im Hauptverzeichnis, in einer eigenen Umgebung.

```sh
python -m pip install numpy==1.26.4 Pillow==11.3.0 scipy==1.15.3
python -m unittest discover -s tests -p "test_edge_trial.py" -v
python -m tools.edge_trial --check
python -m tools.edge_followup --check
```

[Automatische Prüfung](../../.github/workflows/edge-trial.yml) · [Erster Durchlauf](https://github.com/AlexanderR1991/VENUS/actions/runs/52390574425) · [Magellan FMAP](https://pds.nasa.gov/ds-view/pds/viewDataset.jsp?dsid=MGN-V-RDRS-5-DIM-V1.0)

Die sechs Streifenprotokolle enthalten unter `whole` das gesamte Bild und unter `fields` die einzelnen Fenster. `centres` listet A, B, C und Spiegelort als Breite und östliche Länge. `edges` enthält die vier Kantenwerte, `beyond` jeweils den höheren der beiden äußeren Werte. `null` bedeutet, dass die Messfläche unvollständig war. Die Entscheidungen werden vor dem Runden getroffen.
