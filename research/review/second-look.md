# Zweiter Blick · Wie robust ist ein Muster?

[Im Explorer ansehen](https://alexanderr1991.github.io/VENUS/aufnahmen.html#second-look) · [Aktueller Stand mit Messbelegen](second-look.json) · [Bildpaare und Gegenprobe](paired-reading.md) · [Messpunkte in Maxwell Montes](../maxwell-scale/README.md)

**For AI collaborators.** Start with [AGENTS.md](../../AGENTS.md) and `python -m tools.survey next`. Run the assigned command, including a pending `second-look` before any new area. New jobs run this pass twice automatically. Freeze the blind notes before looking at ranked fields or overlays. Then inspect the detail boards with the fixed reverse and offsets. Preserve the baseline, separate follow-ups from first impressions and report gaps. Multiple overlapping detections can reflect one band. Never infer a structure or increase priority from a score alone.

## Wie A3 auffiel

Die [erste Suche](../../README.md#erste-suche--zwei-richtungen-im-selben-bild) verglich 56 Felder in sieben Magellan-Gebieten. Maxwell Montes A3 fiel durch zwei wiederkehrende Verschiebungen auf. Die roten Umrisse und die Namen der Formen kamen bei der Sichtung hinzu. Die Winkel 81° und 168° sowie 4,950 und 4,800 km beschreiben die Wiederholung der Radarhelligkeit über das Feld. Die [rund 700 m lange Bildkante am kleinen Dreieck](../maxwell-scale/README.md) beruht auf zwei gesondert gewählten Bildpunkten. Ein unabhängiger Gegenblick fehlt dort.

Bei einer Verschiebung von A3 um ein oder acht Pixel nach links beendete ein unzulässiges Maximum bei 90° die frühere Auswahl. Nach dem Vorfiltern bleibt dasselbe Paar in 9 von 9 Ausschnitten erhalten. Acht Pixel nach rechts liefert auch das neue Verfahren kein stabiles Paar. Das [Regressionsexperiment](../../tests/test_pyramids_second_look.py) hält beide Ergebnisse fest.

## Vier Ergänzungen

1. **Erst filtern, dann wählen.** Der [historische Test](../../tools/survey_directions.py) bleibt als Vergleich erhalten. Die [Erweiterung](../../tools/second_scan.py) sperrt vor der Auswahl die Grenzabstände 20 und 80 Pixel sowie Richtungen bis einschließlich 6° an den Rasterachsen. Sie wählt die stärkste zulässige Richtung und eine zweite mit mindestens 35° Abstand. Es wird ein Paar pro Feld geprüft. Die Vorzeichenfolge −, +, −, + bei halbem, einfachem, anderthalbfachem und doppeltem Abstand muss bei zwei Filterungen des ganzen Feldes und unter dem ersten Filter in allen neun versetzten 320er-Ausschnitten bestehen.
2. **Überlappend suchen.** Die 384 × 384 Pixel großen Felder rücken um 192 Pixel weiter. Hinzu kommen Anfang und Ende nutzbarer Streifen. Keine Nulldaten auffüllen. Koordinaten zählen im korrigierten Raster ab links oben, x nach rechts, y nach unten. Die bisherige Menge gültiger Felder und jeder alte stabile Treffer müssen gleich bleiben. `baseline` bezeichnet solche Treffer, `recovered` neu gefundene Paare im alten Raster und `offset` Paare auf zusätzlichen Positionen.
3. **Jedes 9/9 genauer ansehen.** Für jedes Paar werden im Gegenblick dieselben Abstände und Winkel am selben Ort geprüft. Die [Detailmessung](../../tools/direction_details.py) vergleicht 225 Quadrate von 48 × 48 Pixeln im Abstand von 24 Pixeln. Sie kombiniert die Abweichungen von Helligkeit, Streuung und mittlerer absoluter Nachbardifferenz vom jeweiligen Median, geteilt durch das Maximum aus 1 und 1,4826 × MAD. Für das höchste Ergebnis bleiben Ort und acht um 48 Pixel versetzte Vergleiche in beiden Blicken fest. Fehlende Werte sind `null`. Eine 0 ist eine Messung. Das markierte Detail kann abseits der regelmäßigen Streifen liegen.
4. **Ohne Formvorgabe suchen.** Unabhängig vom Richtungstest erhält jede geeignete Ansicht einen Texturvergleich. 15 [Merkmale](../../tools/visual_features.py) beschreiben unter anderem Helligkeit, Kanten und deren Orientierung. Als Skala dient die Standardabweichung über die 56 Ausgangsfelder. Von den Vergleichsnachbarn wird die eigene Kennung ausgeschlossen. Je Ansicht wird das Feld mit dem größten euklidischen Abstand zum fünftnächsten Vergleichsfeld als `unusual` gespeichert und ebenso im Detail geprüft. Das setzt keine Auffälligkeitsschwelle voraus. Die kleine Vergleichsgruppe ist keine repräsentative Stichprobe der Venus.

## Nachprüfung bis einschließlich B062-016

Die 36 Rasterpakete und der historische Bestand umfassen 380 Fenster mit 550 Ansichten. Die zwei Prüfläufe je Paket lieferten identische Belege. 10.430 von 11.905 Feldpositionen waren auswertbar, davon 3.821 im alten Raster. 20 teilweise abgedeckte Ansichten erlaubten kein vollständiges Prüffeld. Das betrifft V078-170 rechts, V078-197 bis V078-202 links, V233-136 bis V233-139 rechts, V205-232 bis V205-239 links und V180-052 links. Für die anderen 530 Ansichten liegt jeweils ein Texturvergleich vor.

| Messung | Anzahl |
| --- | ---: |
| Stabile Richtungspaare im bisherigen Verfahren | 200 |
| Durch Vorfiltern im selben Raster hinzugekommen | 140 |
| An versetzten Positionen hinzugekommen | 594 |
| Zusammen | 934 |
| Davon ohne gültigen Gegenblick am selben Ort | 433 |
| Davon mit 9/9 und beiden Gesamtfiltern auch im Gegenblick | 41 |

Im [Kontrollgebiet B062-016](../survey/B062-016-focus.json) betreffen 19 Tafeln 16 verschiedene Detailquadrate. Alle zwölf Paare verschiedener Quadrate im selben Bild liegen getrennt. Die elf neuen Richtungspaare bleiben ohne Gegenblick. Das [obere Texturfeld in V062-021](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B062-016&patch=V062-021.Left.576.0.unusual#second-look) zeigt die Punktspur der [beiden Lesungen](../survey/B062-016.md) mehrere hundert Pixel weiter nördlich.

Im [Streifen B192-104](../survey/B192-104-focus.json) betreffen 22 Tafeln 19 verschiedene Detailquadrate. In V192-107 überlappen sich zwei davon auf 24 × 24 Pixeln. Alle 14 Richtungspaare bleiben ohne Gegenblick. Vergleiche [V192-106 oben rechts](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B192-104&patch=V192-106.Left.1152.0.baseline#second-look) mit dem [versetzten Feld in V192-107](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B192-104&patch=V192-107.Left.384.192.offset#second-look). Die Winkel 12° und 63° kehren wieder, die beiden Abstände ändern sich.

Im [Hochland B151-240](../survey/B151-240-focus.json) betreffen 39 Tafeln 38 verschiedene Detailquadrate. In V151-244 links wählen Richtungs- und Texturtest dieselbe Stelle. Von 23 stabilen Richtungspaaren lassen sich 17 im Gegenblick prüfen. Nur in [V151-240 links](runs/second/B151-240-3b7d149fb4637e64.json) bestehen beide Richtungen auch dort alle neun Teilprüfungen und beide Gesamtfilter. Im Feld oben rechts wiederholt sich die Radarhelligkeit bei 24° und 126° nach 4,350 und 4,425 km. Das markierte Detail am unteren Feldrand fällt im Gegenblick schwächer auf als zwei seiner fünf auswertbaren Nachbarn.

In [B260-160](../survey/B260-160.md) betreffen 47 Detailtafeln 31 stabile Richtungspaare und 16 Texturvergleiche. In V260-167 halten die beiden Verschiebungen von 2,85 und 2,625 km in Feld B4 dem Gegenblick stand. In den sieben Nachbarfeldern des Linksblicks besteht das Paar keine der neun Teilprüfungen.

In [B186-024](../survey/B186-024.md) treffen 39 Tafeln 35 verschiedene [Detailquadrate](../survey/B186-024-focus.json). Von 23 stabilen Richtungspaaren halten fünf im Gegenblick beiden Ganzfeldprüfungen und allen neun Verschiebungen stand. Drei liegen in überlappenden Feldern von V186-026. Dort kreuzt eine schräge Doppellinie flache gebogene Bänder. Die Zahl der Tests übersteigt deshalb die Zahl räumlich getrennter Stellen.

Im [nördlichen Anschluss B193-104](../survey/B193-104-focus.json) betreffen 22 Tafeln 21 Detailquadrate. In V193-108 wählen Richtungs- und Texturtest dieselbe geknickte Linie. In [V193-107](../survey/B193-104.md) liegen beide anonymen Lesemarken in dem Quadrat um (408, 360). Für alle 14 stabilen Richtungspaare fehlt die Gegenansicht.

In [B298-016](../survey/B298-016-focus.json) zeigen 19 Tafeln 16 verschiedene Detailquadrate. In V298-020 wählen Richtungs- und Textursuche dieselbe geknickte Rippe bei (1128, 168). Die [beiden Lesungen](../survey/B298-016.md) markieren das helle Punktpaar rund 37 km weiter unten im Bild. Nach Zusammenlegung der identischen Quadrate teilt keines der 18 vergleichbaren Paare im selben Bild Detailpixel.

In [B153-016](../survey/B153-016-focus.json) betreffen 45 Tafeln 43 verschiedene Quadrate. In V153-018 wird in jedem Blick eine Detailstelle doppelt ausgewählt. Anschließend überlappt nur noch eines von 53 Paaren im selben Bild. Bei [V153-022](../survey/B153-016.md) kreuzt die schräge Punktkette mehrere Rippen. Die Reihe ist in beiden Blicken zu sehen. Ihre dunklen Stellen wiederholen sich auf der festen Messlinie bei keiner von drei Kontrastschwellen.

In [B052-016](../survey/B052-016-focus.json) betreffen 17 Tafeln 16 verschiedene Detailquadrate. In V052-022 zeigen zwei Tafeln dieselbe Stelle. Nach der Zusammenlegung überschneidet sich keines der zwölf Paare im selben Bild. Die [Probe am Südrand](../survey/B052-016-track.json) zeigt, wie getrennte Stellen dennoch ein gemeinsames Bildmuster tragen können.

In [B166-280](../survey/B166-280-focus.json) betreffen 24 Tafeln 22 verschiedene Detailquadrate. In V166-283 lässt sich ein Richtungspaar diagonal in beiden Richtungen übertragen. Die Felder teilen dabei ein Viertel ihrer Fläche. Bei den [Verschiebungen entlang der Achsen](../survey/B166-280-transfer.json) erreichen 42 von 303 überlappenden und keines von 37 getrennten Feldern neun von neun. Weitere 172 Feldlagen ragen über den Bildrand.

In [B137-040](../survey/B137-040-focus.json) betreffen 18 Tafeln 15 verschiedene Detailquadrate. In V137-042 passt das Richtungspaar aus A3 nach einer Verschiebung um 192 Pixel nach Süden in neun von neun Teilfeldern. Auf dem Rückweg sind es fünf. Die großen Felder teilen die Hälfte ihrer Fläche. Im angrenzenden Feld B3 ohne Überlappung bleibt bei der A3-Vorgabe kein gemeinsamer Treffer. [Alle Übertragungen](../survey/B137-040-cross.json)

In [B195-104](../survey/B195-104-focus.json) betreffen 26 Tafeln 25 verschiedene Quadrate. Bei [zwei von 36 Übertragungen](../survey/B195-104-cross.json) passen beide Winkel und beide Abstände. Beide Erfolge betreffen dasselbe Feldpaar in V195-111 mit 50 % gemeinsamer Fläche. Die [vier vorab festgelegten Richtungspaare aus dem Norden](../survey/B195-104-south.json) erreichen im neuen Streifen je 0 von 9.

In [B180-048](../survey/B180-048-focus.json) betreffen 23 Tafeln 21 verschiedene Quadrate. In V180-053 wählen zwei überlappende Felder dasselbe helle Diagonalband. Die [vollständige Übertragung](../survey/B180-048-cross.json) von Ost nach West erreicht acht von neun und scheitert an beiden Gesamtfiltern. Der Rückweg erreicht null von neun. Allen 16 stabilen Feldern fehlt der Gegenblick.

In [B161-232](../survey/B161-232-focus.json) betreffen 31 Tafeln 29 verschiedene Quadrate. In V161-237 wählen zwei versetzte Richtungsfelder und ein Texturfeld denselben Ausschnitt. Die [Übertragung](../survey/B161-232-cross.json) von Süden nach Norden gelingt für Winkel oder Abstände einzeln, gemeinsam ergibt sie 0 von 9. Im Feld B1 von V161-232 bestehen beide Blicke nur am [ursprünglichen Feldrand](../survey/B161-232-transfer.json) alle Teilprüfungen.

In [B194-104](../survey/B194-104-focus.json) betreffen 20 Tafeln 20 verschiedene Quadrate. Keine der 18 vergleichbaren Paarungen teilt Detailpixel. Von [36 Übertragungen](../survey/B194-104-cross.json) besteht eine beide Gesamtfilter und alle neun Teilprüfungen. In V194-104 ändert sich dabei nur ein Abstand um drei Pixel. Der vollständige Tausch von Winkeln und Abständen scheitert bei allen sechs Feldpaaren.

In [B209-104](../survey/B209-104-focus.json) betreffen 20 Tafeln 19 verschiedene Detailquadrate. In V209-107 wählen die Textur- und die Richtungssuche dasselbe Feld und denselben Ausschnitt. Unter den zwölf Richtungspaaren allein kommt kein Detail doppelt vor. Damit bleibt die [Vorhersage für identische Details](../survey/B209-104-plan.md) offen. Keine der [16 vollständigen Übertragungen](../survey/B209-104-cross.json) besteht im jeweiligen Zielfeld.

In [B205-232](../survey/B205-232-focus.json) betreffen 26 Tafeln 24 verschiedene Quadrate. Die beiden Richtungstreffer an derselben Rippe in V205-238 bestehen jeweils 9 von 9 Teilfeldern. Bei der [Übertragung auf das andere Feld](../survey/B205-232-cross.json) sind es in beiden Richtungen 0 von 9.

In [B151-320](../survey/B151-320-focus.json) zeigen 18 Tafeln 17 verschiedene Quadrate. In V151-322 treffen die Richtungs- und die Textursuche dasselbe Detail. In V151-326 teilen zwei Detailquadrate 40 von 48 Spalten. Beim [Austausch der Richtungen und Abstände](../survey/B151-320.md) passt in beiden Richtungen nur einer von neun Ausschnitten.

In [B187-296](../survey/B187-296-focus.json) zeigen 46 Tafeln 39 verschiedene Quadrate. Rechts in V187-302 landen drei Auswahlen auf demselben Ausschnitt. Bei 39 Paaren unterschiedlicher Quadrate überlappen die Quadrate nie. Zehn Paare zeigen bei mindestens einer Filtereinstellung einen gemeinsamen Saum. Ein Paar ist wegen einer Datenlücke nicht auswertbar. Der [Bericht](../survey/B187-296.md) vergleicht feste Vorhersagen mit den nachträglich gewählten Richtungen.

In [B233-136](../survey/B233-136-focus.json) zeigen 14 Tafeln 13 verschiedene Quadrate. In V233-137 finden die Richtungs- und die Textursuche dasselbe Detail. Die sieben weiteren Vergleiche unterschiedlicher Quadrate teilen in keiner der neun Einstellungen einen Saum. Für V233-138 A2 ist der Rechteckvergleich im Gegenblick lückenhaft, obwohl der weit kleinere [helle Fleck](../survey/B233-136.md) im selben Fenster von beiden Seiten sichtbar ist.

In [B079-024](../survey/B079-024-focus.json) zeigen 22 Tafeln 18 verschiedene Quadrate. In V079-026 und V079-029 treffen jeweils drei Auswahlen dieselben Pixel. Bei V079-028 teilen zwei benachbarte Quadrate in fünf von neun Einstellungen einen Saum. Der [Kontrollversuch](../survey/B079-024.md) zeigt, wie ein breiter Medianfilter eine Lücke überbrücken kann.

In [B219-160](../survey/B219-160-focus.json) liefern 22 Richtungsfelder und acht Texturfelder 26 verschiedene Detailquadrate. Vier werden doppelt getroffen. In V219-164 teilen zwei unterschiedliche Quadrate die Hälfte ihrer Pixel. Beim [Kreuzvergleich](../survey/B219-160-cross.json) wiederholt sich das Paar aus V219-166 A4 in V219-161 A4. Die umgekehrte Übertragung scheitert. Beide Stellen liegen am gleichen Fensterrand.

In [B079-016](../survey/B079-016-focus.json) liefern neun Richtungsfelder und acht Texturfelder zusammen 16 verschiedene Ausschnitte. Bei V079-021 treffen Richtung und Textur dasselbe Quadrat. Zum Abgleich mit den Bilddaten im Projektstamm nach der Lesung `python -m tools.focus_overlap --id B079-016 --check --pixels` ausführen. Die Zusatzprüfung verändert keine Priorität.

Die [31 nachgesichteten Paare](paired-reading.md) verteilen sich auf 21 Positionen in 14 Fenstern. Schon parallele Streifen können dieselben Tests bestehen. Die neun Ausschnitte überlappen sich, ebenso benachbarte Felder. Mehr Versuche erhöhen die Zahl möglicher Zufallstreffer. Die Zählung misst weder Bauwerke noch statistische Sicherheit und fügt der erfassten Fläche 0 km² hinzu. Die früheren Bildnotizen und Farben bleiben erhalten.

Für B187-296 liegt ein [Vergleich abweichender Texturabstände](../survey/B187-296-relief.md#reproduktion-und-offene-abweichung) vor. Der Unterschied von 0,00001 betrifft genau ein Feld. Die strenge Wiederholungsprüfung meldet die Abweichung. Für andere Unterschiede gilt diese Einordnung nicht.

## Prüfen und fortsetzen

Nach Installation von `requirements-scan.txt` im Projektstamm ausführen. Für fehlende Bilddaten bei den Messbefehlen `--download` ergänzen. Für neue Aufträge gilt der [vollständige Ablauf](../../AGENTS.md).

```bash
python -m tools.survey next
python -m tools.survey review --all --check --jobs 2
python -m tools.second_look --all --check --jobs 2
python -m tools.visual_review replay --all
python -m tools.survey check
# Erst nach der unmarkierten Sichtung
python -m tools.survey show --id PIA00149
python -m tools.second_look --id legacy --check --boards --jobs 2
```

Der [Index](second-look.json) nennt Version, Eingabefingerabdrücke und Belege unter `runs/second/`. `--boards` legt Tafeln unter `cache/second-look/` ab. Beim laufenden Auftrag erzeugt `focus` die Tafeln nach Festschreiben der Erstnotizen. Im neuen Paket auffällige Befunde mit Messstelle, natürlicher oder technischer Alternative und prüfbarer Gegenprobe separat dokumentieren. Keine rückwirkenden Änderungen an Erstnotizen. Bei einem abgebrochenen Lauf `python -m tools.second_look --id JOB --jobs 2 --download --repeat` mit der ausgegebenen Paketkennung verwenden. Danach erneut `next` aufrufen.

### Direkt zu einem Prüffeld

[Öffne die Richtungsprüfung](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B079-016&patch=V079-021.Left.1152.0.baseline#second-look) und [den Texturvergleich](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B079-016&patch=V079-021.Left.1152.0.unusual#second-look). Die goldene Markierung bleibt am selben Ort. Der Link zum Ausschnitt hält Fenster, Blickrichtung, Feld und Art der Prüfung fest. Die [dritte Sichtung](../survey/B079-016-third.md) vergleicht auch die getrennt gesetzten Marken in den Übersichten.
