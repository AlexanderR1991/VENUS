# Was sieht das Radar?

[Nach Radarkontext sortieren](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo) · [Messwerte](../../site/media/radar/reading.json) · [Programm](../../tools/radar_reading.py) · [Tests](../../tests/test_pyramids_reading.py)

Stell dir eine Rinne quer zur Blickrichtung vor. Eine Flanke kann ein kräftiges Echo zurückwerfen. Vom anderen Hang erreicht die Sonde wenig Energie. Dreht sich die Blickrichtung um, kann die hellere Seite wechseln. Wenn dagegen dieselbe Seite hell bleibt, lohnt sich ein Blick auf die Rauheit beider Flächen. Auch die Hangneigung, Materialeigenschaften, die Position im Mosaik und die Auflösung beeinflussen das Bild. Aus der Helligkeit allein ergibt sich keine eindeutige Höhe.

## So liest du die Aufnahme

1. **Ohne Linien anfangen.** Beschreibe den dunklen Zwischenraum, die hellen Säume und das benachbarte Gelände. Wo liegt die Stelle, die du erklären willst? Welcher Teil gehört womöglich zu einem wesentlich längeren Rücken?
2. **Vom Detail nach außen gehen.** Passt die Größe der vermuteten Struktur zu der Breite ihrer Umgebung? Die vier Strecken eines Vierecks sind andere Messgrößen als der Abstand wiederholter Radarstreifen. Folge einer vermuteten Seite über beide Ecken hinaus. Ein Knick kann aus zwei sich schneidenden Bruchzügen entstehen.
3. **Eine Vorhersage machen.** Welche Flanke sollte bei umgekehrtem Blick heller werden? Wo müsste eine angenommene Begrenzung aufhören? Erst dann den zweiten Blick an genau dieselbe Stelle legen. Bei einer Lücke bleibt die Frage offen.
4. **Eine natürliche Erklärung prüfen.** Lässt sich die Form als Rand einer Fließzunge, als Kuppe in einer Gruppe, als geneigte Scholle oder als Graben lesen? Passt der Verlauf zu den Nachbarformen? Ein gleichmäßiger Sprung über verschiedene Geländearten kann auch eine Bildnaht sein.
5. **Zeit und Raum unterscheiden.** Zur Prüfung von Vulkanismus braucht man etwa vergleichbare, zeitlich getrennte Aufnahmen mit neu hinzugekommenen Fließflächen. Verschiedene Blickrichtungen können das Bild bereits ohne zeitliche Änderung stark verändern. Ein helles Echo misst keine Temperatur. Diese Messung weist weder heutige Aktivität noch einen künstlichen Ursprung nach.

## Was gemessen wird

Der zusätzliche Durchlauf beginnt **nach** den blinden Sichtungen. Er liest die vorhandenen, kontrastangepassten Magellan-Vorschauen. Die Übersicht ist ein verkleinertes JPEG mit eigener Lückenmaske, die Ausschnittpaare sind JPEGs im ursprünglichen Rasterabstand. Die absoluten Graustufen sind keine kalibrierte Rückstreuung. Die Kartenabstände verwenden rund 75 m je korrigierter Rasterzelle. Ein Pixelabstand ist keine Auflösungsgarantie.

- **Ort.** Erste Sichtmarke, beim Viereck der Mittelwert der vier gewählten Ecken, bei einer eingezeichneten Diagonale deren Mittelpunkt, bei der Punktmatrix der Schwerpunkt der neun Punkte und in Maxwell die Mitte der etwa 700 m langen Dreieckskante. Bei einer unmarkierten Aufnahme dient die Bildmitte als Vergleich. Für ein verschobenes Detail wird kein Urteil der ursprünglichen Stelle übernommen. Ältere lokale Vergleichsbilder ohne gemeinsam gezählte Fläche werden nur bei belegter Deckung der ursprünglichen Marke verwendet.
- **Richtung.** Nach einer Gauß-Glättung (5 × 5, σ 0,95 Vorschaupixel) liegen quer zu 18 möglichen Linienrichtungen jeweils zwei Messstreifen im Abstand 0,6, 1,2 oder 2,4 km. Pro Richtung gibt es 17 Paare über 3,6 km. Der höchste Betrag des Medians der vorzeichenbehafteten Differenz wählt Richtung und Querabstand im ersten Blick. Der Mittelpunkt bleibt fest. Auch die acht um je 7,2 km nach Norden, Süden, Osten, Westen oder kombiniert versetzten Kontrollen erhalten dieselbe freie Auswahl. Mindestens eine Lücke in der Auswahl schließt den jeweiligen Testort aus.
- **Vorhersage.** An mindestens 12 von 17 Positionen muss dieselbe Seite um mindestens 12 Graustufen heller sein. In zwei anschließenden Abschnitten von je 3,6 km wird dieselbe Richtung geprüft. Die 225 m zwischen den Randproben entsprechen einem Abtastschritt. Ein negatives Ergebnis kann auch eine Krümmung oder zu geringen Kontrast bedeuten. Im anderen Blick sowie im 1:1-Paar bleiben Ort, Richtung und Breite fest. Im 1:1-Paar werden sehr dunkle Werte unter 8 vorsichtig ausgespart. Ein fehlender Abschnitt ist kein negatives Ergebnis.
- **Querschnitt A–B.** Die Kurve zeigt für jede der 17 Querpositionen im Abstand von 300 m den Median entlang der orangen Messlinie. Die Richtungsprüfung benutzt paarweise Differenzen. Der Abstand der Kreise ist die gewählte Testbreite. Ein Flankenwechsel ist ein Hinweis auf Blickabhängigkeit. Reliefverschiebung und ungenaue Registrierung bleiben Alternativen. Es gibt keine nachträgliche Ausrichtung auf den besten Treffer.
- **Lage im Feld.** Das 28,8-km-Quadrat der [Richtungsprüfung](second-look.md) muss den Punkt im selben Blick enthalten. Das 3,6-km-Detail darin ist der Bereich mit besonderer Textur. Das stärkste Gegenblickergebnis überlappender Felder gehört zum ganzen Feld. Überlappungen zählen nicht als unabhängige Bestätigungen.
- **Umfeld in 45 × 45 km.** Das Magellan-Originalraster [GTDR v2](https://astrogeology.usgs.gov/search/map/venus_magellan_global_topography_4641m) hat rund 4,64 km Zeilenabstand. Um die tatsächliche Prüfstelle liegen neun gleich große Felder von je 15 × 15 km. Die Mitte entspricht dem gewählten Ort, Norden ist oben. Gezählt wird nach Zellzentrum, mit Längenkorrektur am Breitengrad der Marke und Umbruch am Kartenrand. Pro Feld erscheint der Median gültiger Höhen in ganzen Metern, bei weniger als der Hälfte gültiger Zellen ein Strich. Die hellste Zelle ist die höchste im jeweiligen Ausschnitt. Die breite Messfläche der Radaraltimetrie begrenzt die unabhängige räumliche Auflösung. Der Vergleich eignet sich für größere Hänge. Für einzelne Kanten ist er zu grob. Die Stichprobe darf über den Rand des Radarbilds hinausreichen. [Erste 550 Umfelder](runs/reading/near-1-B062-016.json) mit [Quelle der Datenblöcke](https://github.com/AlexanderR1991/VENUS/tree/4c43f371e12cc34e9a254d6a4273d15b19a64706/site/media/gtdr-v2). Bei vorhandenem Originalraster berechnet der Export die Werte neu. Ohne die Blöcke greift er nur bei identischem Bild und identischer Position auf diese Stichprobe zurück.
- **Gesamtfenster.** Das regionale [GTDR-Raster](../../atlas/gtdr.png) hat 2.048 × 1.024 Zellen. Die Anzeige nutzt alle gültigen Zellzentren im Gesamtfenster, auch außerhalb einzelner Radardatenstreifen. Sie meldet die Spannweite relativ zum Bezugsradius von 6.051 km und von West nach Ost den Median jeder Spalte. Die Abstände sind rund 18,6 km in Nord-Süd-Richtung und 18,6 km mal Kosinus der Breite in Ost-West-Richtung. Es gibt keine interpolierten Höhen an den Kanten.

## Reihenfolge

Zuerst stehen lokal auffällige Kontraste, die sämtliche acht Vergleichsstellen übertreffen und auch im 1:1-Ausschnitt dasselbe Vorzeichen tragen. Die anschließenden Abschnitte müssen messbar sein und dürfen das gleiche Muster nicht weitertragen. Ganz vorn stünden davon die Fälle mit beständigem Gegenblick in beiden Maßstäben, passender Sichtprüfung und ohne Fortsetzung im Gegenblick. Eine plausible Geländezuordnung, eine abweichende Lage, ein Flankenwechsel oder ein längerer Verlauf führt vorher in den Geländevergleich. Offene Fälle folgen den lokalen Hinweisen.

Die Kategorien für mögliche Fließformen, vulkanische Formen und Bildnähte beruhen auf einer **manuellen Auswahl** dokumentierter Vergleichsfälle. Die Bildkennungen stehen in `FLOWS` und `SEAMS`. Beide Blicke auf T03 zeigen dieselbe Gruppe von Scheiben. Eine Kuppe in dieser Gruppe ist ein Vergleich für gewölbtes Gelände. Die Zuordnung überträgt weder einen Messwert noch eine Aktivitätsbehauptung auf den Nachbarpunkt. Bei neuen Aufnahmen sind diese Kategorien gezielt zu prüfen. Das Viereck, die Diagonale, die Punktmatrix und die kleine Maxwell-Kante bleiben gesonderte Referenzen. Innerhalb jeder Gruppe bleibt die zeitliche Reihenfolge erhalten. Die bisherigen Farben, Blindnotizen und Flächen bleiben erhalten.

Die Grenzwerte sind Arbeitshypothesen. Acht nahe Kontrollen können räumlich abhängig sein. Der Rang liefert keine Wahrscheinlichkeit für eine Zivilisation. Die Tests enthalten synthetische Stufen, Blickwechsel, verdeckte Daten, eine offene Kontur, eine schräge Kontrollfläche sowie feste Vergleiche außerhalb der drei blauen Markierungen. Eine prospektive Validierung auf neuem Gelände steht aus.

## Den Blick wechseln · V153-018

[Beide Blicke auf dieselbe Stelle öffnen](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo&image=d69b1071141008e5)

Im Linksblick umschließt ein heller Bogen eine dunkle Fläche. Von seiner Innenseite ziehen schmale, hellere Linien fächerförmig ins Feld. Stell dir vor, du könntest auf der anderen Seite der Landschaft stehen. Welche der beiden Flanken würde dann am meisten vom ausgesandten Signal zurückwerfen?

| Median im Bildprofil | Kreis zu A | Kreis zu B |
| --- | ---: | ---: |
| Linksblick | 235 | 120 |
| Rechtsblick | 80 | 146 |

Die beiden Kreise liegen 1,2 km auseinander. Die Zahlen sind Graustufen im jeweiligen Vorschaubild. Vergleiche innerhalb jeder Zeile, welche Seite heller ist. Die Reihenfolge dreht sich um. Der 1:1-Ausschnitt zeigt den Wechsel ebenfalls. Das passt zu einer geneigten Flanke und einem Wechsel der Blickrichtung. Das Echo kann sich außerdem durch Verschiebung des abgebildeten Reliefs ändern. Wie hoch der Rand ist und ob er zu einem Rücken oder zu einer Senke gehört, bleibt offen. [JPL zeigt einen vergleichbaren Wechsel an einem Graben in Lavinia](https://www.jpl.nasa.gov/images/pia00247-venus-left-and-right-looking-images-of-lavinia-region/).

## V192-110 im Detail

[Die vier Seiten öffnen](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo&image=7c262083c1af71c7) · [Eckpunkte und Orientierung](colours.md)

Die separate Prüfung fragt, ob entlang jeder geraden Strecke ein heller Steg zwischen zwei dunkleren Flanken liegt. Die mittlere Probe muss beide 600 m entfernten Nachbarproben um mindestens 12 Graustufen übertreffen. Die Proben liegen etwa 225 m auseinander. Die letzten 225 m an beiden Ecken werden ausgelassen. Zwei zusätzliche Abschnitte reichen jeweils 2,4 km über die gewählte Ecke hinaus. Die Prozentzahlen sind Anteile der Proben, keine Wahrscheinlichkeit und kein Maß dafür, wie vollständig eine Wand erhalten wäre.

| Seite | Abstand | Heller Steg | Vor dem Start | Nach dem Ende | Übertroffene Versatzproben |
| --- | ---: | ---: | ---: | ---: | ---: |
| Oben | 11,9 km | 32 % | 27 % | 9 % | 8/8 |
| Rechts | 4,0 km | 17 % | 36 % | 36 % | 4/8 |
| Unten | 11,4 km | 55 % | 0 % | 45 % | 8/8 |
| Links | 4,8 km | 33 % | 36 % | 9 % | 7/8 |

Die Medianhöhen im 45-km-Umfeld sinken in allen drei Reihen nach Osten und in allen drei Spalten nach Süden. Vom nordwestlichen zum südöstlichen Vergleichsfeld sind es 2.041 m zu 1.513 m. Das beschreibt ein regionales Gefälle von rund 530 m zwischen weit auseinanderliegenden Flächen. Ob die dunkle Fläche zwischen den Stegen tatsächlich tiefer liegt, bleibt offen.

Die Reihenfolge beginnt oben links und folgt dem Uhrzeigersinn. Der untere Steg hebt sich noch jenseits der unscharfen linken Ecke ab. Die rechte Seite schneidet schwächer ab als ihre beiden Verlängerungen. Die beiden langen Stege verdienen Aufmerksamkeit. Ein geschlossener Umriss wird durch diesen Test nicht gestützt. Ein gebogener oder einseitig angestrahlter Rand kann bei diesem beidseitigen Test schwach ausfallen. Ein Gegenblick fehlt.

## Erste Anwendung auf 550 Blickrichtungen

Der erste Lauf dokumentiert den Stand vor der manuellen Markierung der Diagonale in V260-161. [Das aktuelle Profil](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo&image=bcbb4743750d10fc) folgt deren Mittelpunkt und bleibt von der rund 19,6 km entfernten Erstmarke getrennt.

[Messprotokoll](runs/reading/echo-1-B062-016.json) · [Unveränderte Erstnotizen](visual.md)

Von 216 ursprünglichen Sichtmarken teilen 162 ihre Aufnahme mit mindestens einem stabilen Richtungspaar. 42 liegen im zugehörigen 28,8-km-Feld, neun in einem 3,6-km-Detail darin. Keine Marke liegt in einem Feld mit neun von neun Wiederholungen im Gegenblick. Eine fehlende Aufnahme bleibt offen.

An 550 Messorten einschließlich der Bildmitten stehen 289 auswertbare Profilpaare zur Verfügung. 32 zeigen einen Wechsel der helleren Seite, 39 behalten die Seite bei und 218 bleiben in mindestens einem Blick schwach. Bei 240 Profilen fehlt ein passender Gegenblick. 21 weitere Orte sind bereits im ersten Blick unvollständig. Diese Zahlen sind keine unabhängigen Objekte. Ein Punkt kann in beiden Blickrichtungen vorkommen.

| Lokale Nachprüfung | Was am Ort auffällt | Entscheidende Gegenprobe |
| --- | --- | --- |
| [V260-164](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo&image=4efc2b9c4516c5da) | Ein dunkler Keil trennt zwei Bündel heller Rippen. | Im Gegenblick ist die feste Stufe schwach. Die Rippen jenseits der Öffnung verfolgen. |
| [V195-105](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo&image=63fb1bbd61520c77) | Die kleine helle Sichel liegt auch im Detailfeld der Texturprüfung. | Die dunkle Hälfte kann zu einer Erhebung oder Senke gehören. Der zweite Blick fehlt. |
| [V187-297](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo&image=791b908efb67c3d6) | Ein dunkler Ausläufer zwischen hellen Inseln fällt im Rechtsblick auf. | Die hellen Einschlüsse verändern sich. Im Linksblick ist die gemessene Stufe schwach. |
| [V078-231](https://alexanderr1991.github.io/VENUS/aufnahmen.html?sort=echo&image=69ec752bf54e5c14) | Eine offene Rundung berührt eine dünne Linie. | Die Hangbänder auf beiden Seiten vergleichen. Ein Gegenblick fehlt. |

Diese vier blieben Weiß. Keiner erfüllt die strengere Prüfung in beiden Ansichten. Der erste Lauf fand zunächst noch eine Scheibe in T03. Beim Vergleich beider Ansichten ist sie Teil einer Gruppe gewölbter Formen. Beide Lesungen wurden anschließend manuell als mögliche Fließ- oder Vulkanformen zusammengeführt. Dieser Fall ist daher keine unabhängige Validierung. Die neue Einordnung ist eine Arbeitsliste. Ein Großteil der Aufnahmen dient als Vergleich ohne eigene Sichtmarke.

**English.** [Sort by radar context](https://alexanderr1991.github.io/VENUS/images.html?sort=echo). A local test selects a 3.6 km segment and a flank separation of 0.6, 1.2 or 2.4 km. The same geometry is compared in the other look, in native-scale browse crops and in two neighbouring segments. Each of eight displaced controls gets the same search freedom. A change of bright side can be compatible with relief. Texture, viewing geometry and gaps matter. Elevations describe the full window, with a north–south sample interval of about 18.6 km. These comparisons cannot resolve object depths, measure heat or establish origin. The original colours and first notes remain separate.

## Wiederholen

Mit den Paketen aus `requirements-scan.txt` nach dem Atlasbau `python -m tools.radar_reading --write` und `python -m unittest discover -s tests -p 'test_pyramids_reading.py'` ausführen. Der Bericht ist eine zusätzliche Sortierung für vorhandene Bilder. Es kommt keine Suchfläche hinzu.

[USGS · Magellan-Radar und Gelände](https://pubs.usgs.gov/of/1994/0438/report.pdf) · [JPL · dieselben Gräben von beiden Seiten](https://www.jpl.nasa.gov/images/pia00247-venus-left-and-right-looking-images-of-lavinia-region/) · [JPL · zeitlicher Nachweis veränderter Lavaflächen](https://www.jpl.nasa.gov/news/ongoing-venus-volcanic-activity-discovered-with-nasas-magellan-data/)
