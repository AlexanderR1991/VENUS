# Gizeh und die Planeten · Wann passt welches Dreieck?

**Bei 1.246 Paaren von Merkurstellungen hängt das beste Jahr von der Frage ab.** Berücksichtigen wir die Kammern und das Plateau zusammen, bleibt auf dem Plateau ein Abstand von 26,27 m. Suchen wir nur dort nach dem kleinsten Abstand, bleiben 20,97 m. Dafür wächst die Abweichung in den Kammern von 0,83 m auf 2,96 m.

| Auswahl | Modelljahr des Aphels, ungefähr | Kammern | Plateau | Größerer relativer Abstand |
|---|---:|---:|---:|---:|
| Kleinster gemeinsamer Fehler | 2633 v. Chr. | 0,83 m | 26,27 m | 2,81 % |
| Kleinster Abstand auf dem Plateau | 2673 v. Chr. | 2,96 m | 20,97 m | 3,97 % |

Die Jahreszahlen bezeichnen ausgewählte Modellkonstellationen. Aus dem Vergleich folgt weder eine Bauzeit noch eine Absicht der Erbauer. Die Zentimeterstellen dienen der Rechenkontrolle.

## Nachrechnen

Im Repository-Stamm genügt für die [Zeitsuche](../../tools/jelitto_epochs.py) Python 3.11 mit der Standardbibliothek. Die [Tests](../../tests/test_pyramids_epochs.py) prüfen auch die Zeitgrenzen und die beiden verschiedenen Minima. Ist Node.js installiert, führen sie zusätzlich den [Geometrietest](../../tests/test_sun_model.mjs) aus. Den letzten Befehl kann man mit Node.js 22.7 oder neuer auch einzeln ausführen.

```sh
python tools/jelitto_epochs.py --check
python -m unittest discover -s tests -p 'test_pyramids_epochs.py' -v
node tests/test_sun_model.mjs
```

## Welche Termine vergleichen wir?

Wir verwenden [NASA/JPL, Approximate Positions of the Planets, Tabelle 2a](https://ssd.jpl.nasa.gov/planets/approx_pos.html). Die drei Bahnen gehören zu Merkur, Venus und dem Erde-Mond-Schwerpunkt. Die Elemente ändern sich linear mit der Zeit in julianischen Jahrhunderten ab J2000.0. Wir lösen die Kepler-Gleichung und berechnen die heliozentrischen Positionen in der Ekliptik von J2000.

Für jede ganze Umlaufnummer *k* setzen wir Merkurs mittlere Anomalie auf 360° × *k* und auf 360° × (*k* + ½). Den sonnennächsten Punkt vergleichen wir mit den Kammern. Den rund 43,985 Tage später erreichten sonnenfernsten Punkt vergleichen wir mit dem Plateau. Das Modelljahr des zweiten Termins muss im halboffenen Intervall [−2699, −2399) liegen. Wir verwenden julianische Jahre, runden das Modelljahr nach unten ab und zählen Jahr 0 als 1 v. Chr.

JPL nennt für den langen Gültigkeitsbereich von etwa 3000 v. Chr. bis 3000 n. Chr. nominelle Fehler der heliozentrischen Länge von 20 Bogensekunden für Merkur und jeweils 40 für Venus und den Erde-Mond-Schwerpunkt. Das sind Näherungsbahnen. Die Auswahl der beiden Termine je Umlauf und der Bezugspunkte begrenzt die Aussage zusätzlich.

## Wie messen wir den Abstand?

Wir ordnen die drei Punkte jeweils in der Reihenfolge Merkur, Venus, Erde an. Innen stehen dafür die Ostwandmitten der unterirdischen Kammer, der Königinnenkammer und der Königskammer. Außen wählen wir die idealen Volumenschwerpunkte von Mykerinos, Chephren und Cheops. Die Koordinaten stammen aus [Hans Jelitto, P5, März 2025, Tabellen 3 und 4](https://pyramiden-jelitto.de/p5-manual-03-2025.pdf#page=57).

Wir drehen und skalieren jedes Dreieck für sich, bis die beiden äußeren Bezugspunkte übereinstimmen. Um deren Achse bleibt eine Drehung frei. Wir wählen sie so, dass der dritte Punkt möglichst nahe am Ziel liegt. Dazu setzen wir die Länge der Achse auf eins. Für die relativ dazu gemessenen Abstände *l* und *r* des dritten Punktes von den Enden gilt

```text
u = (1 + l² − r²) / 2
v = √(l² − u²)
relativer Abstand = √((u_Bau − u_Himmel)² + (v_Bau − v_Himmel)²)
```

Die jeweiligen Achsenlängen von rund 74,61 m und 936,19 m ergeben aus den relativen Abständen die Meterwerte. Für die gemeinsame Rangfolge zählt pro Paar der größere der beiden relativen Abstände. Hierfür verwenden wir eine eigene Kennzahl. Jelittos Fehlerfunktion F ist anders definiert. Der dritte Punkt fließt schon in die Anpassung ein, sodass eine unabhängige Vorhersage einen weiteren Prüfpunkt brauchen würde.

## Was zeigen die beiden Sonnen?

Das [interaktive Modell](../../site/sun-model.js) verwendet für das Jahr **3088 n. Chr.** ausschließlich die gerundeten Werte aus [P5, §§ 3.4.3, 3.4.11 und 3.4.12, Abb. 23 und 25](https://pyramiden-jelitto.de/p5-manual-03-2025.pdf#page=108). Dieses Jahr liegt außerhalb der JPL-Tabelle. Es gehört zu einer getrennten Modellrechnung.

- **Projektion.** Wechselt man von den Raummitten zu den Ostwandmitten als Bezug, verschiebt sich der berechnete Sonnenpunkt um 2 cm nach Norden, 6 cm nach unten und 11,44 m nach Osten. Im Nord-Süd-Schnitt bleiben rund 6,3 cm sichtbar. Die räumliche Distanz beträgt rund 11,44 m. Jelitto nennt in der Bildunterschrift zu Abb. 23 etwa 20 cm Positionsunsicherheit. Die berechneten Punkte belegen keinen Hohlraum.
- **Bezugspunkt.** Für den 31. Mai 3088 ergibt dieselbe Abstandsrechnung mit den P5-Vektoren zwischen Venus und Chephren rund 0,45 m an den idealen Volumenschwerpunkten, 2,18 m an den Basismitten und 14,40 m an den Spitzen.
- **Orientierung.** Der Winkel zweier gerichteter Achsen ist der Arkuskosinus ihres normierten Skalarprodukts. Der Vektor Merkur → Erde dreht sich vom 17. April zum 31. Mai 3088 um rund 12,1°. Verglichen werden die ungedrehten P5-Vektoren in der Ekliptik des jeweiligen Datums. Die geringe Bewegung dieser Bezugsebene in 44 Tagen bleibt unberücksichtigt. In Gizeh liegen die Achsen unterirdische Kammer → Königskammer und Mykerinos → Cheops bei den Ostwandmitten und Volumenschwerpunkten rund 92,9° auseinander. Beide Bauachsen stehen im selben Koordinatensystem aus Nord, West und Oben. Eine gemeinsame Drehung oder Spiegelung müsste den Winkel erhalten. Die zwei getrennt angepassten Dreiecke erfüllen diese Bedingung nicht.

## English · Methods and sources

The [epoch check](../../tools/jelitto_epochs.py) uses [NASA/JPL Table 2a](https://ssd.jpl.nasa.gov/planets/approx_pos.html) for Mercury, Venus and the Earth–Moon barycentre. Among 1,246 perihelion–aphelion pairs, minimizing the larger normalized gap gives 0.83 m indoors and 26.27 m on the plateau. Optimizing only the plateau gives 20.97 m there. The dates are model selections, with no archaeological dating implied.

The [Sun model](../../site/sun-model.js) uses [Hans Jelitto’s March 2025 P5 manual](https://pyramiden-jelitto.de/p5-manual-03-2025.pdf), tables 3–4, sections 3.4.3 and 3.4.11–12, figures 23 and 25. Its 3088 positions are outside the JPL approximation interval. Two model points project to a 6.3 cm separation in section and are 11.44 m apart in space. One common rotation would preserve the angle between the two directed Mercury-to-Earth axes. The model gives 12.1° in the sky and 92.9° at Giza with east-wall centres and ideal volume centroids.
