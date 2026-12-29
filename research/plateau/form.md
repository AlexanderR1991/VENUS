# Wie viel steckt in einer Neigung?

[Petrie, 1883, §25, S. 43](https://pdfs.petrieproject.com/cu31924012038927.pdf#page=82) rekonstruiert für Cheops eine mittlere Basislinie von **9 068,8 ± 0,5 Zoll** und eine ursprüngliche Höhe von **5 776 ± 7 Zoll**. Mit 0,0254 m je Zoll ergibt das eine Seite von rund 230,35 m und eine Höhe von 146,71 ± 0,18 m. Die Höhe folgt aus Basis und geschätzter Flankenneigung.

## Kreis und Goldener Schnitt

Der Umfang der Grundfläche geteilt durch die doppelte Höhe kommt der Kreiszahl nahe. Die Seitenhöhe vom Mittelpunkt einer Basiskante bis zur Spitze, geteilt durch die halbe Basis, liegt nahe am Goldenen Schnitt. Mit Basislänge $a$, Höhe $h$ und Seitenhöhe $s$ gilt

```math
r=\frac{4a}{2h}=3{,}14017\approx\pi
\qquad
q=\frac{s}{a/2}=\sqrt{1+\left(\frac{4}{r}\right)^2}=1{,}61945\approx\varphi.
```

**Eine einzige Neigung legt beide Werte fest.** Die relativen Abweichungen betragen −0,045 % und +0,087 %. Sie zählen als eine geometrische Beobachtung. Eine bewusste Wahl beider Konstanten lässt sich daraus allein nicht ableiten.

| Höhe bei festem $a$ | $r$ | $q$ |
| --- | ---: | ---: |
| 5 769 Zoll | 3,14398 | 1,61823 |
| 5 776 Zoll | 3,14017 | 1,61945 |
| 5 783 Zoll | 3,13637 | 1,62066 |

Für ein exaktes $\pi$ wären 5 773,38 Zoll nötig, für ein exaktes $\varphi$ rund 5 767,85 Zoll. Das zweite Ziel liegt knapp außerhalb des geprüften Höhenbereichs. Die Tabelle variiert ausschließlich die Höhe. Petries historische Fehlerangaben liefern hierfür kein statistisches Konfidenzintervall.

## Wiederholung

Bilden die drei kleinen Pyramiden östlich von Cheops die Größenfolge der drei Hauptpyramiden im Kleinen ab? Wir halten die Reihenfolge von Norden nach Süden fest und teilen jede Basislänge durch die erste derselben Gruppe.

| Hauptpyramide | Seite | Anteil | Kleine Pyramide | Seite | Anteil |
| --- | ---: | ---: | --- | ---: | ---: |
| Cheops | 230,35 m | 1,0000 | G 1a | 49,5 m | 1,0000 |
| Chephren | 215,26 m | 0,9345 | G 1b | 49 m | 0,9899 |
| Mykerinos | 105,50 m | 0,4580 | G 1c | 46,25 m | 0,9343 |

Ein Zahlenpaar fällt auf. Chephren geteilt durch Cheops liegt sehr nahe an G 1c geteilt durch G 1a. Dabei wechselt die Zuordnung vom zweiten zum dritten Bauwerk. Beim Test der ganzen Reihe müsste G 1c nur **22,67 m** breit sein. Die Größenfolge wiederholt sich also nicht mit einem gemeinsamen Faktor. Eine fraktale Struktur würde zudem eine Regel über weitere Maßstäbe erfordern. Lage und Drehung bleiben hier ungeprüft.

Grundlage sind [Petries Maße in GIZA, §§25, 66–67 und 80–81](https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json) und [Zahi Hawass, *The Treasures of the Pyramids*, Kapitel 11, S. 141–143](https://gizamedia.rc.fas.harvard.edu/documents/hawass_treasures_138-149.pdf). Die vier Nachkommastellen zeigen den Rechenvergleich. Hawass gibt die drei Seiten unterschiedlich fein gerundet an.

## Abtrag

Eine horizontale Schnittebene entfernt eine ähnliche Spitze. Bezeichnet $f$ den **entfernten** Anteil der ursprünglichen Höhe, schrumpft auch die Breite der abgetrennten Spitze um diesen Faktor. Ihre Grundfläche skaliert mit $f^2$.

```math
\frac{V_{\mathrm{Rest}}}{V_0}=1-f^3
\qquad
1-(0{,}2)^3=0{,}992
```

Bei 20 % Höhenverlust bleiben 99,2 % des Volumens. Das Gedankenexperiment isoliert den Verlust an der Spitze. Seitliche Verwitterung, Verkleidungsverlust und Materialentnahme folgen anderen Mustern. Eine Erosionsdauer lässt sich daraus nicht bestimmen.

## Was sieht Magellan?

Das [Magellan-Radarmosaik der USGS](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m) hat rund **75 m pro Pixel**. Bei gleicher Größe entspräche die Cheops-Basis etwa 3,07 Pixelabständen, G 1a nur 0,66. Der Pixelabstand beschreibt das Raster. Die [räumliche Radarauflösung](https://www.lpi.usra.edu/lpi/contribution_docs/LPI-002039.pdf#page=38) liegt im Bildmodus bei etwa 120 bis 300 m. Aus wenigen hellen Pixeln lassen sich diese Proportionen auf der Venus nicht zuverlässig bestimmen.
