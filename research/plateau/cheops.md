# Cheops im Schnitt

Wie kommt man vom Maß einer einzelnen Fuge zur Lage einer Kammer im Bauwerk? In [VENUS](../../site/cheops.js) lässt sich zwischen beiden Maßstäben wechseln. Die Ansicht zeigt einen Ausschnitt aus dem [Messbuch von GIZA](https://github.com/AlexanderR1991/GIZA/tree/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4). Helle Linien verbinden Messpunkte. Ihre Dicke ist frei gewählt. Wo das Modell offen bleibt, fehlt Geometrie.

## Bauwerk

Der Ursprung liegt in der Mitte des ursprünglichen Pflasters. Für die Umrechnung aus [Petries Messwerten](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/khufu-frames.v1.json) gilt

```math
(x,y,z)_\mathrm{VENUS}=0{,}0254\,(X_\mathrm{Ost},Z_\mathrm{oben},-Y_\mathrm{Nord})_\mathrm{Zoll}.
```

Der Rahmen gibt die frühere Idealform mit 9 068,8 Zoll Seitenlänge und 5 776 Zoll Höhe wieder. Das entspricht rund 230,35 × 146,71 m im Mittelschnitt. Die waagerechten Hilfslinien liegen alle 10 m, das Bodenraster alle 20 m. Der Rahmen folgt [Petrie 1883, §25](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=82). Unter den [Stationen aus §64](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=134) erscheinen nur die 13 mit allen drei Koordinaten. Dazu gehören die Nordostecke und ein Dachpunkt der Königinnenkammer.

## Nordkorridor

[Procureur et al. 2023, Tabelle 1](https://doi.org/10.1038/s41467-023-36351-0) geben zwei Modelle für denselben Raum an. Nagoya ermittelt 9,06 ± 0,07 m Länge, CEA 9,23 ± 0,48 m. VENUS zeigt beide als horizontale Rahmen. Ihre Lage am Bauwerk folgt einem groben Bezugspunkt aus Abb. 7g bei 7,3 m Ost, 91 m Nord und 19 m Höhe. Für eine gemeinsame Vermessung fehlen Passpunkte. [Herleitung und Grenzen](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/bauwerk.md#nordbereich)

## Abstieg

Auf den ersten Metern stehen 82 Marken. [Smyth, Band II, S. 13](https://watchtowerdocuments.org/wp-content/documents/1867_Life_and_Work_at_the_Great_Pyramid_02_Smyth_bw.pdf#page=37) liefert 21 Bodenfugen je Seite. [Petrie, §§35–39](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=94) liefert je 20 Marken für Boden und Wandfuß im Westen. Sein Bodenwert 9 bleibt leer. Die ersten acht westlichen Bodenfugen liefern als Median eine Verschiebung von 124,21 Zoll zwischen den Nullpunkten. Die zwölf weiteren Vergleiche weichen um 6,9 bis 27,4 mm von dieser Verschiebung ab.

Am kupferfarbenen Feld fällt Fuge 21 auf. Entlang der Schräge ergeben Smyths Endmaße (1 033,6 − 1 049,3) × 2,54 = −39,878 cm. Die Gerade zwischen den Enden dient dem Vergleich. Petries westliche Abschnittslänge zwischen Fuge 20 und 21 weicht um 2,29 mm von Smyths Maß ab. Die Gegenprobe für den Osten fehlt.

Die Achse zum Abzweig folgt der Höhe von 172,9 Zoll aus §39. In §64 stehen 179,9 Zoll. Beide Punkte bleiben erhalten. Die aufsteigende Sohle beginnt in der Rechnung 59,8 Zoll hinter dem Schnittpunkt, die Kupfermarkierung zeigt den Bereich der Granitpfropfen nach den historischen Angaben. [Rechnung, Lesarten und Rohdaten](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/gang.md)

## Galerie

Von der oberen Station des aufsteigenden Gangs bis zum rechnerischen Ende der Galeriesohle ergeben sich aus §64 rund 42,89 m horizontal und 21,24 m Höhengewinn. Die Verbindung hat damit rund 26,35° Neigung. Das ist eine Rechnung zwischen zwei Punkten. Der Querschnitt der Galerie bleibt offen.

Für die Vorkammer übernehmen wir Petries mittlere Länge, Breite und Höhe von 116,30 × 65,00 × 149,35 Zoll. Die Querposition bei 284,4 Zoll östlich der Mitte übernimmt die Gangachse als Annahme. Smyths getrennte Nutintervalle erscheinen auf den zwei Seiten als flache Felder. [Maße und Bezugspunkte](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json)

## Kammer

[Petrie, §§52–59](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=120) liefert die Mittelposition des Königskammerbodens bei rund 2,507 m Ost, 11,019 m Süd und 42,991 m Höhe über dem Pflaster. Die neun Deckenfelder verbinden die sichtbaren Endbreiten in seiner Tabelle. Die Truhe folgt vereinfacht der historischen Standfläche vor dem Anheben.

Für die unteren Wandpartien zeigt das Modell 42 ausgewählte Sichtflächen. Die Breiten und Höhen nach B. Maier et al., [Scientific Reports 16, 19035 (2026)](https://doi.org/10.1038/s41598-026-54151-6), Abb. 4 und 8–15, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), wurden neu angeordnet, beschnitten und über die Bodenmitte ausgerichtet. Die türkisfarbene Fläche markiert den Sturz. Tiefen, Fehlstellen und Rückseiten bleiben offen. [Flächen und Ausschnitte](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/stones.v1.json)

### Über der Decke

Die beiden Stirnprofile je Raum sind getrennte Ablesungen aus [Monnier, Laroze und Ciavatti, Abb. 8, S. 104](https://dspace.cuni.cz/handle/20.500.11956/216626). Ein Bildpunkt entspricht ungefähr 3 cm. Die seitliche Platzierung setzt die halben Längen nach [Vyse, Band II, Anhang S. 112](https://watchtowerdocuments.org/wp-content/documents/1840_Operations_Carried_Out_at_the_Pyramids_of_Gizeh_vol_02_Howa.pdf#page=164) symmetrisch an. Zwischen den Stirnseiten verlaufen nur Hilfslinien.

| Raum | Ungefähre Deckenhöhe über dem Königskammerboden |
| --- | ---: |
| Davison | 8,7 m |
| Wellington | 11,3 m |
| Nelson | 14,1 m |
| Lady Arbuthnot | 17,0 m |
| Campbell, innerer First | 21,0 m |

Die Firsthöhe ergibt sich aus (954 − 253) × 5 ÷ 167 m. Vyse gibt 69 Fuß 3 Zoll an, rund 21,11 m. Sein genauer Zielpunkt bleibt offen. [Profile und Empfindlichkeitsprobe](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/docs/oben.md)

## Felskammer

Der Dachpunkt aus §64 liegt 1 056 Zoll unter dem Pflaster, also 26,8224 m. Die tiefen Gangabschnitte sind beiderseits der Kammer getrennt eingetragen. Aus dem einzelnen Deckenpunkt lässt sich kein Raumvolumen bestimmen.

## Nachvollziehen

Die Zahlenblöcke in [cheops.js](../../site/cheops.js) stammen aus [GIZA, Stand ecc25fe](https://github.com/AlexanderR1991/GIZA/tree/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/giza). Für eine Gegenrechnung liefern `passage.evaluate` die Gangmarken, `upper.evaluate` die Profile und `north.evaluate` die zwei Korridorrahmen. `stones.chamber` gibt die Sichtflächen relativ zur Nordwestecke aus. Vor der Achsenumrechnung wird deren Bodenmitte (5,235, −2,6175, 0) m abgezogen. Die Koordinaten werden im Webmodul für die Anzeige auf fünf Dezimalstellen in Metern gerundet. Die Messgenauigkeit hängt von der jeweiligen Quelle ab.
