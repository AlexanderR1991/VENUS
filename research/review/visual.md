# Die Bilder selbst lesen

**[Zweiter Blick](second-look.md) · [Messstand](second-look.json).** `work` prüft das überlappende Raster und die Detailfelder zweimal. Offene Aufgaben vom Typ `second-look` vor neuen Paketen abschließen. Erst nach `focus` die zusätzlichen 1:1-Tafeln öffnen. Neue Beobachtungen und Gegenproben getrennt von den anonymen Erstnotizen dokumentieren.

[Suchauftrag](../../AGENTS.md) · [Arbeitsablauf für KI](../../.agents/skills/venus-search/SKILL.md) · [Prüfhinweise und Masken](visual.json) · [Einzelbelege](runs/visual/) · [Gebietswahl](priority.md)

Eine KI öffnet jede auswertbare Ansicht selbst. Sie beschreibt vor der Gegenprobe ein konkretes Merkmal, auch wenn sie keinen Alarm auslöst. Wer keine Bilder ansehen kann, lässt das Paket offen und nennt die fehlende Fähigkeit. Die Software prüft die Vollständigkeit des Protokolls. Ob jemand wirklich hingesehen hat, kann sie allein anhand einer Textdatei nicht beweisen.

## Was einen Alarm auslöst

Achte auch außerhalb der Trefferlisten auf wiederkehrende Abstände, auffallend glatte Grenzen, unterbrochene Bögen, scharfe Richtungswechsel, einzelne Formen im Kontrast zum Umfeld und Widersprüche zwischen Form und Messung. Melde ebenso verdächtige Messstreifen. Benenne die Lage relativ zum Bild. Halte die erste Lesart vor dem Gegenblick fest. Ein Verdacht begründet eine Nachprüfung. Weder ein Modellpegel noch eine geometrische Ähnlichkeit entscheiden über die Herkunft.

Die folgenden Beispiele stammen aus dem ersten visuellen Durchlauf. Links steht jeweils die gemeldete Ansicht, rechts derselbe Kartenausschnitt aus dem Gegenblick. Beide Hälften zeigen je 300 × 300 Rasterpixel, rund 22,5 km Kantenlänge. Die Graustufen sind separat gespreizt. Schwarz kennzeichnet fehlende Werte. Der Prüfpunkt liegt bei randnahen Ausschnitten außerhalb der Bildmitte.

### A22 · Die Doppellinien laufen weiter

![Zwei Bündel heller paralleler Linien kreuzen einander in beiden Blicken](../../site/media/radar/visual/0c45bdb2-eb38a0bf35b6cd13.svg)

[Im Atlas öffnen](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A0c45bdb2&view=1&layers=visual&centre=-34.884484,153.782627#radar) · Ein Teil sieht wie ein Raster aus. Verfolge die Linien jenseits der vermeintlichen Zellen. Sie laufen weiter und wechseln ihren Abstand. Der Helligkeitsvergleich im kleinen Prüffeld ergibt +0,66548. Als Nächstes Winkel und Abstände im benachbarten Bruchfeld vergleichen. Der zweite Hinweis 5bf63176 betrifft dasselbe Fenster.

### V078-171 · Ein Doppelring trotz negativer Korrelation

![Zwei ineinander liegende Bögen mit kleinerem Oval und wechselnder heller Flanke](../../site/media/radar/visual/c87d2061-eb38a0bf35b6cd13.svg)

[Im Atlas öffnen](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Ac87d2061&view=1&layers=visual&centre=41.237661,68.526316#radar) · Der helle Bogen wechselt die Seite. Die lokale Helligkeitskorrelation beträgt −0,34345. Die Paaransicht lässt trotzdem den Doppelrand erkennen. Auch gestuftes Kraterrelief könnte das erklären. Mit e983a93a als eine Stelle behandeln. Den Umriss unabhängig vom hellsten Pixel messen.

### V078-175 · Den fehlenden Teil offenlassen

![Ein dunkler Bogen trifft in der zweiten Ansicht auf einen breiten schwarzen Ausfall](../../site/media/radar/visual/2aa4c54e-eb38a0bf35b6cd13.svg)

[Im Atlas öffnen](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2aa4c54e&view=1&layers=visual&centre=41.133977,74.638303#radar) · Neben der Lücke sind Rippen zu sehen. Für den Bogen selbst fehlt der Gegenwert. `missing` und `null` erhalten die offene Frage. Keinesfalls eine Null eintragen oder die Lücke ergänzen.

### A19 · Auffällige Textur ohne visuellen Alarm

![Sehr viele fast parallele, leicht gebogene Züge in beiden Blicken von Artemis A19](A19-texture.svg)

Beide ersten Bildnotizen beschreiben einen Fächer heller Streifen. Nach der Sichtung wählt der Texturvergleich in beiden Blicken dasselbe 384er-Feld mit Ursprung (768, 384). Es liefert mit 13,27138 und 12,88462 die beiden größten Abstände dieser Serie zum fünftnächsten Vergleichsfeld. Die Mitte des Bildpaars liegt bei (960, 576) im korrigierten Raster. Reproduzierbar mit `visual_sheets.pair(record, "Left", 960, 576)` am A19-Eintrag des [numerischen Laufs](runs/legacy-3361b4008074b2fa.json).

Der alte [Viererreihen-Test](../survey/A19.md) liegt weiter östlich, ab Spalte 1389. Die Texturanomalie kann ihn nicht bestätigen. Das Beispiel zeigt, warum wir die Koordinaten der Messungen und den Ersteindruck getrennt aufbewahren. Teste als Nächstes ähnlich ausgerichtete Rippen in anderen Gebieten. Die Auswahl der stärksten Textur erfolgte erst nach Sichtung aller Werte.

## Jede Messung durchläuft dieselben Stufen

1. **Messen und wiederholen.** `python -m tools.survey next` und den zugeteilten Befehl für ein Paket ausführen. Die [numerischen Kanäle](protocol.md) behalten ihre Schwellen. Nach `work` im Ergebnis `remainingReviews` und `remainingVisual` beachten. JOB unten durch die Paketkennung ersetzen. Neue Systeme verwenden bei fehlendem Cache für die Bildbefehle optional `--download`.
2. **Ohne Markierung lesen.** `python -m tools.visual_review prepare --id JOB` erzeugt nummerierte Tafeln im ausgegebenen Cacheordner. Jede Nummer öffnen, alle Bildcodes prüfen. Die Ansichten sind nach Prüfsumme sortiert, bei halber Rasterauflösung dargestellt und zwischen dem 1. und 99. Perzentil gespreizt. Eine KI kann ähnliche Ansichten wiedererkennen. Die Lesungen sind daher keine unabhängigen Gutachten. In `notes.tsv` ohne Kopfzeile fünf Spalten mit Tabulatoren trennen. Code, x, y, `normal` oder `alarm`, konkrete deutsche Beobachtung mit 40 bis 500 Zeichen. Das Bild ohne Beschriftung von links oben bis rechts unten auf 0 bis 1000 je Achse normieren. Den prägnantesten Punkt wählen, zusätzliche Details im Text notieren.
3. **Prüfpunkt festhalten.** `python -m tools.visual_review focus --id JOB` fixiert die Notizen und schreibt `diagnostics.json` sowie pro Alarm ein Bildpaar. Bei jeder Ansicht Vollständigkeit, Textur, Modellhöhe und Kontrollwerte lesen. Die Korrelation vergleicht geglättete 65 × 65 Pixel an der festgelegten Stelle. Acht Nachbarn im Abstand von 96 Pixeln je verschobener Achse dienen je Blick als Kontrollen. Keine nachträgliche Verschiebung zum günstigsten Treffer. Lücke, Rand und zu wenig Variation führen zu `null`. Der Helligkeitsvergleich ist kein Formtest.
4. **Jeden Alarm einzeln öffnen.** Lage, Maßstab, Flankenwechsel, Brüche, Krater, Rauschen und Bildnähte prüfen. In `follow.tsv` vier Spalten je Alarm eintragen. Code, Status, Einschätzung mit Gegenargument oder Grenze (35 bis 500 Zeichen), unterscheidender nächster Test (18 bis 500 Zeichen). `missing` gilt genau bei fehlender Korrelation, `repeat` bei sichtbarer Wiederholung, `alternative` bei plausibler Gegenerklärung, `open` bei unentschiedenem Vergleich. Auffällige offene Widersprüche im Bericht an den Auftraggeber mit Bildlink hervorheben. Auch mehrere Meldungen in einem Fenster getrennt belegen und im Bericht gemeinsam einordnen.
   Liegt die eingefrorene Marke selbst auf einer Lücke (`centreValid: false`), bleibt ihr Alarm mit `missing`, dem Originalpunkt und dem Bildpaar im Beleg. Das Bild muss unvollständig sein. Sämtliche Korrelationen und Kontrollwerte müssen fehlen. Prüfe die Gültigkeitsmaske beim Replay. Die Aufnahme bleibt in der Bildliste. Der fehlende Messpunkt erhält keinen Atlasmarker und keine Prüfpriorität. Ein gültiges Zentrum mit lückenhafter Umgebung oder fehlendem Gegenblick bleibt dagegen ein räumlich zuordenbarer Prüfhinweis.
5. **Belegen.** `python -m tools.visual_review seal --id JOB --reader "Name und tatsächliche Rolle"` mit eigener Angabe ausführen. Erstprüfung, numerische Messung, Bilder und Quellen müssen zusammenpassen. `python -m tools.visual_review replay --id JOB` wiederholt die Bildberechnungen mit den gespeicherten Beobachtungen. `replay --all` prüft alle Pakete. Eine erneute fachliche Sichtung braucht eigene Notizen und bei geänderter Methode eine neue Version. Frühere Belege bleiben erhalten.
6. **Am Messpunkt nachsehen.** Nach beiden Wiederholungen mit `python -m tools.survey stage` die Grundregister erstellen. `python -m tools.atlas_priority --pending` zeigt, welche Hinweise und Befunde eine [eigene Einordnung](protocol.md#prüfprioritäten-vor-dem-export) brauchen. Bei einem Befund gezielt das Bild am Messpunkt öffnen. Wie bei A19 kann die erste Notiz eine ganz andere Stelle betreffen. Die spätere Sichtung getrennt dokumentieren.
7. **Weitergeben.** Im [Lektionsverzeichnis](lessons/) neue Erkenntnisse mit Quelle, Grenze und nächstem Test ergänzen. Sobald `--pending` `{}` ausgibt, mit `python -m tools.survey build` und `python -m tools.survey check` den gemeinsamen Stand erzeugen und prüfen. Die [Farbe](colours.md) zeigt den Prüfbedarf. Ein sichtbares Gegenstück allein begründet keine unabhängige Bestätigung. `python -m tools.survey show --id A22` liefert die Ebenen am Beispiel eines Fensters.

**Nach dem Festhalten der Erstnotizen** kannst du [Bögen, Streifen, bekannte Krater und Modellland gegenprüfen](counterchecks.md). Nutze für neue Meldungen zuerst die unveränderte Position. Ein nachträglich gesuchtes Maximum bleibt eine eigene Beobachtung. Die Hilfsprogramme lesen den zuletzt gebauten Prüfstand.

## Kleine Punktmuster in jedem Bild prüfen

Suche schon beim ersten Blick nach kleinen Punktgruppen. Prüfe Reihen und Spalten getrennt, auch bei Lücken und in der Nähe von Linien. Nach dem Festhalten der Erstnotizen erzeugt `focus` die [Messung zur Punktmatrix](matrix.md) mit Nachbarproben. Glättung kann einzelne Maxima verschieben. Auch dunkle Gruppen und gedrehte Anordnungen außerhalb der gemessenen Richtungen verdienen eine Sichtprüfung.

## Was die Zusatzwerte bedeuten

- [Texturvergleich](../../tools/visual_features.py) nutzt vollständige Felder mit 384 × 384 Pixeln. Das letzte Feld je Achse darf überlappen. Aus Grauwerten, Glättung, Gradienten, Kanten, Ecken und acht Richtungsanteilen entstehen 15 Merkmale. Die Standardabweichung eines festen Referenzbestands skaliert die Abstände. Ecken werden ohne Obergrenze gezählt. Merkmale ohne messbare Streuung tragen nichts zum Abstand bei. `unusual` ist der größte Abstand zum fünftnächsten Vergleichsfeld anderer Fenster. `maxwell` ist der kleinste Abstand zum Maxwell-Feld A3, ausgenommen Maxwell selbst. Die Referenz besteht aus den im Repo abgelegten Atlasbildern der ersten Nachprüfung. Dies ist eine Ähnlichkeitssuche ohne trainiertes Klassifikationsmodell. Ein ungewöhnliches Feld kann eine Datenstörung sein.
- Die Höhen stammen aus dem gröberen GTDR-Raster. Die [Szenarien](../water/scenarios.json) beschreiben hypothetische Wassermengen. Die drei Schichtdicken sind keine gemessenen alten Meeresspiegel. Höhenlücken bleiben separat. Die [optionale Gebietswahl](priority.md) erhält Vergleichsflächen.
- Der Globus zeigt für jedes angerechnete Fenster 24 × 12 Teilfelder. Die Zeichen 0, 1 und 2 stehen für leer, teilweise und vollständig belegt. `mask` bildet die Vereinigung ab, `paired` den gemeinsam geprüften Ausschnitt. Die Website nennt die zweite Maske `both`. Gold markiert einen Blick, Türkis beide. Feine Linien erscheinen verstärkt. Die Flächenbilanz verwendet weiterhin die gültigen Rasterpixel und die Überlappungsregeln des Registers.

## Erster Durchlauf · 148 Fenster bis B078-216

Drei KI-Teileinsätze teilten 43 unmarkierte Tafeln auf. Jede der 258 auswertbaren Ansichten erhielt eine erste Beobachtung. Die anschließende gemeinsame Detailprüfung umfasste alle 32 markierten Ansichten aus 27 Fenstern. 14 Mal war die Form im Gegenblick erkennbar, sechsmal blieb der Vergleich offen, zweimal lag eine Kratererklärung nahe und zehnmal fehlte ein brauchbarer Gegenwert. Diese Angaben zählen Ansichten. Sie liefern keine Zahl eigenständiger Objekte.

Insgesamt waren 208 lokale Vergleiche möglich. 1.774 vollständige Texturfelder gingen ein. Zehn Ansichten enthielten kein durchgängig gültiges Feld dieser Größe. In V078-195 markiert eine Notiz einen schwarzen Ausfallstreifen. Seine Mitte bleibt ohne Messwert. Die 966.043 paarweisen Pyramidentests ergaben keine beidseitige Überschreitung der Schwelle. Durch das Nachprüfen kommen 0 km² hinzu.

| Modellschicht | Anteil der gültigen Fläche auf oder über dem Pegel |
| --- | ---: |
| 100 m | 79,77 % |
| 310 m | 57,87 % |
| 500 m | 42,00 % |

Im 310-m-Szenario befinden sich 17 der 32 markierten Punkte auf oder über dem Modellpegel und 15 darunter. Die Auswahl der Fenster, die unterschiedliche Radarabdeckung und Mehrfachmeldungen verhindern einen direkten Schluss auf eine Bevorzugung von Land.

## B078-224 · Zwei ähnliche Sicheln

Acht weitere [Linksbilder](runs/visual/B078-224-eb38a0bf35b6cd13.json) ergänzen die erste Sichtung. Vier Stellen blieben nach der Detailprüfung offen. Der Rechtsblick fehlt durchgehend. Im [Vergleich von V078-228](../survey/B078-224.md) ist eine ähnliche Sichel im Stereomosaik versetzt zu sehen. Bei der zweiten Sichel in V078-231 fehlt das Stereobild am markierten Ort. Die beiden Stellen bleiben getrennt. Das [Register](visual.json) umfasst nun 266 Ansichten und 36 Hinweise in 31 Fenstern.

## B078-232 · Ist der Bogen noch da?

![Zwei Ausschnitte von V078-238 mit einem hellen Bogen zwischen schrägen Bändern](../../site/media/radar/B078-232-238.svg)

Vergleiche zuerst die Enden mit dem Innenfeld. In [V078-238](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A1a00391e#radar) stimmen die Bildausschnitte nach der Verschiebung besser überein. Dennoch ist eine Spitze dunkler als die Mitte. Öffne anschließend [V078-234](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Acdf915e8#radar) und schalte **Versatz anzeigen** ein. Dort sind beide Spitzen und der Rand heller als die Mitte. Die [vier vorab markierten Bögen](../survey/B078-232.md) zeigen, warum wir die Gegenprobe auf das beschriebene Merkmal zuschneiden und fehlende Vergleichsdaten getrennt zählen.

## B078-240 · Was fehlt im Bild?

![Helle Flecken im Linksblick und ein teilweise erfasster Stereo-Ausschnitt](../../site/media/radar/B078-240-241.svg)

[Prüffeld in V078-241 einblenden](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A5437d651&view=1&layers=visual&centre=41.077874,169.677485#radar) · Die Sichtmarke ist in Stereo gültig. Von den 4.225 Zellen rundherum fehlt nur die obere rechte Ecke. Das genügt, damit der feste Vergleich offenbleibt. Das Vorschaubild allein zeigt die Lage der Datenmaske nicht pixelgenau. [Maske am Prüffeld](../survey/B078-240-offsets.json)

Bei [V078-242](../survey/B078-240.md) liegen Erstmarke, Standardmaximum und Maximum der Feinsuche an drei verschiedenen Stellen. Die hellen Zwischenpunkte am Haken gehören zur Sichtprüfung. Die 81 Varianten der Schablone betreffen eine andere Linienkreuzung. Beide am jeweiligen Ort nachprüfen.

## B079-000 · Reichen zwölf helle Abschnitte für einen Ring?

Öffne das [Oval in V079-000](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Acf238a89&view=1&layers=visual&centre=40.463585,-179.081516#radar) und die [Kerbe in V079-006](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Ad34e958b&view=1&layers=visual&centre=40.581472,-170.397432#radar). Folge bei **Bild** dem hellen Saum mit dem Auge. Wo würdest du eine Lücke markieren? Vergleiche dann **0°** mit **15°**. Beim Oval zählen beide Einteilungen zwölf helle Abschnitte. Bei der Kerbe wechselt die Zahl von elf auf zehn. Auch ein türkiser Abschnitt kann dunkle Pixel enthalten. Schon eine helle Flanke kann seinen Mittelwert anheben.

Der [Sektorvergleich](../survey/B079-000.md) misst den Kontrast. Ob ein Saum durchgehend geschlossen ist, bleibt offen. Lege die Prüfmitte vor der Messung fest und bewahre die ursprüngliche Sichtmarke getrennt auf. Die [Verschiebungsprobe](../survey/B079-000-context.json) zeigt, wie stark wenige Pixel das Ergebnis verändern können.

## B079-008 · Welchen Rand misst die Schablone?

Öffne das [kleine Oval in V079-010](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2ba380e8&view=1&layers=visual&centre=40.651778,-165.242193#radar). Folge dem hellen Rand bei **Bild**. Blende dann **0°** ein und vergleiche **Mittelwert** und **Median**. Teile der hellen Flanke liegen schon im Kern. Kein einziger der zwölf Abschnitte im festgelegten Ring übertrifft dessen Helligkeit. Ein schmaleres Oval bleibt möglich. [Prüfmitten](../survey/B079-008-marks.json) · [Radien und Gegenprobe](lessons/040-radii-010.json)

Bei [V079-013](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A9d1230cb&view=1&layers=visual&centre=40.857014,-160.497763#radar) ist die Form wesentlich größer. Vergleiche die Erstmarke mit dem Katalogkreis und dem Schwerpunkt der kartierten Fläche. Jede Position hat eine eigene Bedeutung. Halte die drei Bezugspunkte getrennt, wenn du den [Verlauf nach Westen](../survey/B079-008.md) untersuchst.

### Zweite Sichtung · Gleiche Aufnahme, andere Stelle

Vergleiche beim [Oval](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2ba380e8&view=1&layers=visual&centre=40.651778,-165.242193#radar) die ursprünglichen Radien mit **Zusatzprobe · 3,5–6 px**. Wechsle zwischen **Atlas** und **Zweite Sichtung**. Die beiden Prüfmitten liegen nur einen Pixel auseinander. Bei den anderen gemeinsamen Alarmen sind es zum Teil über 50 km zwischen den Bildmarken. Vergleiche deshalb immer die Koordinaten und die [Detailbilder beider Lesungen](../survey/B079-008-second.md). Die zweite Lesung zählt keine zusätzliche Fläche.

## B079-016 · Was liegt außerhalb des Ausschnitts?

Öffne den [hellen Haken in V079-022](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A7dade4b0&view=1&layers=visual&centre=40.480629,-147.676574#radar). Folge einer der hellen Linien aus der Mitte nach außen. Im großen Bild rechts liegen viele feine Bögen. Erst jetzt **Corona und Messstreifen** einblenden. Die beiden türkisfarbenen Kreise gehören zu verschiedenen Fenstern. Der größere gestrichelte Kreis zeigt die ungefähre Größe der in der Literatur beschriebenen [Corona](../survey/B079-016.md). Er wurde vor dem Messen der Ausrichtung festgelegt.

Die beiden Marken am Haken liegen 300 m auseinander. Sie stammen aus zwei Lesungen derselben Aufnahme. Für die östlichen Bögen wählte nur die erste Lesung einen Prüfhinweis. Halte auch solche Unterschiede fest. Die [synthetische Gegenprobe](../survey/B079-016-calibration.md) zeigt zudem, wie leicht selbst offene Bögen eine Helligkeitsprüfung bestehen.

## B219-160 · Drei Bögen und zwei Arten von Genauigkeit

Öffne die [Dreiergruppe](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Aef7bbdea&view=1&layers=visual&centre=-35.782837,37.042148#radar). Wähle auf jedem Bogen den am weitesten links liegenden hellen Rand, bevor du die Messpunkte einblendest. Drei Pixel je Achse reichen aus, um die Reihenfolge der beiden Abstände zu ändern. Der mittlere Punkt bleibt dabei mindestens rund 490 m seitlich der Verbindung der beiden äußeren Punkte. Ein regelmäßiger Abstand und eine gerade Linie sind zwei verschiedene Prüfungen.

Vergleiche danach das [Höhenprofil am dunklen Keil](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A72c3068a&view=1&layers=visual&centre=-35.654298,39.627925#radar). Die Höhenzelle bleibt bei 310 m globaler Wasserschicht trocken. Im Osten und Südwesten liegen bereits zwei Nachbarn unter dem Modellpegel. Die Karte kann für eine einzelne helle Kante keinen Uferverlauf auflösen. [Messwerte und Grenzen](../survey/B219-160.md)

## B079-024 · Wie weit läuft eine Linie geradeaus?

Öffne die [Kreuzung in V079-025](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A7d9c12c4&view=1&layers=visual&centre=40.555906,-143.133339#radar). Folge der schmalen Spur erst nach links, dann nach rechts. Wo würdest du ihre Fortsetzung einzeichnen? Blende erst danach mit **Gerade prüfen** die Messlinie ein. Gold markiert das Mittelstück, das die Richtung vorgibt. Von acht äußeren Abschnitten hebt sich nur der türkis markierte Teil stärker ab als alle acht seitlich versetzten Parallelen.

Im [Texturvergleich](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B079-024&patch=V079-025.Left.384.192.unusual#second-look) siehst du links vom kleinen markierten Quadrat eine zweite, fast senkrechte Sprenkelspur. Sie fiel erst auf der Detailtafel auf. Halte solche Beobachtungen getrennt von der ersten Marke fest. Der [Messbericht](../survey/B079-024.md) zeigt beide Prüfungen und warum zur Klärung eine zweite Aufnahme nötig ist.

## B233-136 · Wiederkehrende Helligkeit und wechselnde Umrisse

Bei den [Rippenenden](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV233-136&view=1&layers=pyramid&pegel=310&centre=-43.49767,24.354929#radar) fallen die Markierungen beider Lesungen in beiden Blicken an dieselbe Schneise. Wähle **Beide Schablonen zeigen**. Die beste Feinschablone im Rechtsblick sitzt kurz vor dem Ende einer Rippe. Die identische Position im Linksblick schneidet andere Helligkeitskanten. Die Werte 0,60 und 0,06897 liegen unter der Formschwelle.

Der [kleine helle Fleck](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV233-138&view=1&layers=pyramid&pegel=310&centre=-43.45222,28.348696#radar) wurde in beiden Lesungen gesehen, aber erst in der zweiten hervorgehoben. An beiden Marken der zweiten Lesung ist sein Kern gegenüber der Umgebung kontrastreicher als acht Vergleichsproben, und zwar bei allen drei Radien in beiden Blicken. Der gerade untere Rand bleibt fraglich. [Bildvergleich und Kontrollen](../survey/B233-136.md)

Im [Höhenprofil](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A0ac11bdb&view=1&layers=visual&pegel=310&centre=-43.52217,29.301244#radar) markiert der Kreis eine grobe GTDR-Zelle. Abweichende Farben beim Bewegen des Reglers sind eine Modellrechnung. Die zugehörigen Radarpixel ändern sich dabei nicht.

## B187-296 · Was bedeutet Schwarz?

Öffne die [dunkle Rinne in V187-297](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Abf952718&view=1&layers=visual&centre=-18.099831,161.367685#radar). Folge zuerst ihrem Verlauf im Bildpaar. Im zweiten Ausschnitt weiter unten siehst du ein scharf begrenztes schwarzes Viereck. Es liegt außerhalb der Marke. Im Linksblick fehlen in dieser Fläche 32.143 zusammenhängende Werte. Der Rechtsblick deckt alle 32.143 Stellen ab. Vergleiche bei ähnlichen Fällen zuerst die [Gültigkeitsmaske](../survey/B187-296-marks.json) mit der Helligkeit.

Beim [hellen Knoten in V187-301](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A9f364d0c&view=1&layers=visual&centre=-18.128238,166.478352#radar) gibt es in beiden Blicken Werte. Decke die Mitte ab und verlängere die vier äußeren Äste gedanklich. Wo treffen sie sich? [Gegenprobe und Grenzen des Vergleichs](../survey/B187-296.md)

Bei der [zweiten Sichtung desselben Bildes](../survey/B187-296/bf952718.svg) lag der Prüfpunkt im schwarzen Viereck selbst. Die Erstmarke bleibt bei der Rinne, die zweite Notiz bei der Datenlücke. Beim [Vergleich der drei Lesungen](../survey/B187-296-relief.md) immer Bildcode, Lesung und Koordinaten gemeinsam betrachten.

## B151-320 · Gleiche Aufnahme, gleicher Ort?

Beim [Oval in V151-321](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A40036c4a&view=1&layers=visual&pegel=320&centre=1.425332,170.756635#radar) setzen zwei Lesungen ihre Marken nur 237 m auseinander. Öffne im Stereo die Messfelder. Sie erfassen einen kleinen Teil im Inneren. Das stärkste Quadrat des Fensters liegt fast 10 km entfernt am Saum. Vergleiche damit das [helle Dreieck](../../site/media/radar/visual/8dd9617e-eb38a0bf35b6cd13.svg) und die [Stufe der zweiten Lesung](../survey/B151-320/8dd9617e.svg) in V151-325. Dort liegen die Marken 46,55 km auseinander. Die [Abstandsprüfung](../survey/B151-320-readings.json) trennt Übereinstimmung bei der Bildauswahl von Übereinstimmung am Ort.

## B205-232 · Was deckt der Gegenblick ab?

Sieh dir [das Liniennetz in V205-233](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A32713f84&view=1&layers=visual&centre=-27.987401,108.402085#radar) an. Blende das Prüffeld ein. Das Stereobild enthält am Rand 25.218 gültige Pixel. Für die Kreuzung in der Mitte reicht das nicht. Am [Doppelbild in V205-238](../../site/media/radar/B205-232-fields.svg) ist es umgekehrt. Beide gelben Rahmen zeigen alle 2.304 Bildpunkte derselben Stelle im selben Blick. Erst durch das umliegende Gelände ändern sich die [Detailwerte und Richtungsprüfungen](../survey/B205-232.md).

## B209-104 · Wo fehlen wirklich Daten?

Öffne [V209-111](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A8015a23c&view=1&layers=visual&centre=-30.312468,-39.254239#radar) und blende das Prüffeld ein. Der dunkle Strich links enthält gültige Werte. Die schwarze Bildhälfte rechts enthält keine. Die Erstmarke liegt innerhalb des Quadrats, das die Detailprüfung aus 225 Möglichkeiten hervorhebt. In der [Filterprobe](../survey/B209-104-controls.json) ändert sich die Richtungsprüfung auch dann, wenn man nur den linken Nachbarn glättet. Vergleiche dazu die [Maschen](../../site/media/radar/visual/76d33792-eb38a0bf35b6cd13.svg) und die [Querstriche](../../site/media/radar/visual/a45aa6f4-eb38a0bf35b6cd13.svg). Welche Linien laufen über die vermuteten Ecken hinaus? [Beobachtungen und Grenzen](../survey/B209-104.md)

## B194-104 · Derselbe Punkt, anderes Urteil

Öffne das [Bild aus der zweiten Lesung](../survey/B194-104/b220b41b.svg). Verfolge die schrägen Begrenzungen über den Querzug hinaus. Welche Zwischenfelder bleiben wirklich geschlossen? Beide Lesungen markierten in V194-109 genau (416, 489). Nur die zweite meldete eine Auffälligkeit. In V194-108 dagegen liegen die zwei Alarmmarken 37,46 km auseinander. Am [schrägen T](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A616e5dca&view=1&layers=visual&pegel=310&centre=-22.078153,-49.651806#radar) beträgt der Abstand nur 75 m. Erfasse deshalb die Übereinstimmung der Urteile und den Abstand der Marken getrennt. Auch exakt gleiche Punkte im selben Bild ersetzen keine andere Blickrichtung. [Vergleich und Grenzen](../survey/B194-104.md).

## B161-232 · Zwei Messfelder am selben Knick

Öffne den [Knick in V161-236](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A45b4e4e4&view=1&layers=visual&centre=-4.001008,78.551227#radar) und verfolge den hellen Saum ohne Markierung. Blende dann beide Messfelder ein. Die Punkte liegen 474 m auseinander. Die Felder teilen 3.717 von 4.225 Pixeln. Nur die erste Lesung verlangte eine Nachprüfung. Im [anderen Beispiel](../../site/media/radar/visual/2cfba272-eb38a0bf35b6cd13.svg) melden beide Lesungen einen Alarm. Die [zweite Lesung](../survey/B161-232/2cfba272.svg) markiert aber eine 46,3 km entfernte Helligkeitsstufe. Prüfe deshalb zuerst die gemeinsame Fläche und dann die Frage, ob beide Lesungen dasselbe Merkmal meinen. [Belege und Grenzen](../survey/B161-232.md)

## B195-104 · Ein Krater zwischen zwei Bildern

Betrachte den [Knoten](../../site/media/radar/visual/86d30e28-eb38a0bf35b6cd13.svg) und den [Doppelbogen](../../site/media/radar/visual/f4ddccc8-eb38a0bf35b6cd13.svg) einzeln und dann [beide auf einer Karte](../survey/B195-104-rim.svg). Welche Teile hängen zusammen? Beim [Vergleich der Punktmuster mit B194-104](matrix.md) zunächst die Markierungen ausblenden und beide Achsen getrennt prüfen.

## B180-048 · Stege und ein heller Knoten

Öffne die [kurzen Stege in V180-053](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Ad987dcb9&view=1&layers=visual&pegel=100&centre=-14.394922,-119.816556#radar). Verfolge die Linien bis unter den Bogen. Bleiben ihre Richtung und ihre Abstände gleich? Blende die beiden Messfelder ein. Beide Lesungen empfehlen eine Prüfung, 3.599 von 4.225 Pixeln sind gemeinsam. Vergleiche den [hellen Knoten in V180-048](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A515da7f6&view=1&layers=visual&pegel=100&centre=-14.291239,-125.355738#radar). Hier teilen die Lesungen 3.481 Pixel und erkennen denselben Knick. Nur eine empfiehlt eine Prüfung. Halte Merkmal, Ort und Urteil getrennt fest. Schwarz rechts bedeutet in beiden Fällen fehlende Daten. [Vergleich aller acht Fenster](../survey/B180-048.md)

## B137-040 · Eine gute Anpassung an einem einzigen Mittelpunkt

Sieh dir zuerst [die schrägen Linien in V137-041](../../site/media/radar/B137-040-041.svg) an. Rechts ist dieselbe Stelle fünffach vergrößert. Wo enden die hellen Striche? [Blende dann im Atlas die Schablone ein](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV137-041#radar). Die langen Rippen laufen über die Schablonengrenze hinaus. Bei unveränderter Größe und Drehung sinkt der Wert nach einer Verschiebung um 0,92 Rasterpixel nach oben von 0,65344 auf 0,60. Das verdeutlicht, warum eine einzelne überschwellige Lage für eine [stabile Meldung](../survey/B137-040-scale.json) nicht genügt.

In V137-043 markierte die erste Lesung den [kleinen Ring](../../site/media/radar/visual/054574f5-eb38a0bf35b6cd13.svg), die zweite das [grobkörnige Feld am oberen Rand](../survey/B137-040/054574f5.svg). Beide empfahlen die Prüfung derselben Aufnahme. Die Prüffelder überschneiden sich nicht. [Lesungen und Gegenproben](../survey/B137-040.md)

## B166-280 · Wo endet der helle Steg?

Vergleiche [die beiden Nahaufnahmen](../../site/media/radar/V166-287-detail.svg) am selben Ort. Jede Hälfte zeigt 4,5 km. Verfolge die schrägen Rippen an den beiden kurzen hellen Stegen vorbei. Öffne [die Umgebung](../../site/media/radar/V166-287-context.svg) und blende dann [im Atlas die Schablone ein](https://alexanderr1991.github.io/VENUS/?punkt=pyramid%3AV166-287&view=1&layers=pyramid&pegel=700#radar). Ein paar kurze Kanten können zu einem Quadrat passen, während die langen Linien darüber hinauslaufen. Die anonyme Sichtmarke im selben Fenster betrifft ein anderes Liniennetz.

Prüfe für das Stereomosaik die Koordinaten der gemeldeten Schablone. Die Liste der Vorschläge unterhalb der Schwelle kann einen anderen Ort anführen. In [V166-287](../survey/B166-280.md) erreicht nur eine von 54 nachträglich geprüften Lagen den Grenzwert im Linksblick.

## B052-016 · Eine Markierung, mehrere mögliche Formen

![Dunkler Fleck mit abgeflachten Rändern, rechts fehlt der Gegenblick](../../site/media/radar/visual/fddc5ca2-eb38a0bf35b6cd13.svg)

Lege in [V052-020](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Afddc5ca2&view=1&layers=visual&pegel=320#radar) zuerst den Umriss über die dunkle Fläche. Wo erwartest du die vier Ecken? Vergleiche dann Quadrat, Kreis und Ellipse. Die flachen Seiten fallen sofort auf. An den Ecken verliert das Quadrat mehr Fläche als der Kreis. [Zwei Lesungen](../survey/B052-016-readings.json) trafen denselben Pixel. Das belegt, dass die Stelle beiden aufgefallen ist. Für eine Prüfung aus einer zweiten Richtung fehlen die Daten. [Alle neun Formvergleiche](../survey/B052-016-dark.json)

## B153-016 · Woran erkennst du dasselbe Glied einer Kette?

![Eine schräge Folge heller Haken und dunkler Zwischenräume, rechts der Gegenblick](../../site/media/radar/visual/56ebe929-eb38a0bf35b6cd13.svg)

Suche in [V153-022](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A56ebe929&view=1&layers=visual#radar) zuerst die Kreuzung mit der Querlinie und wähle auf jeder Seite ein einzelnes Glied. Blende dann die Messlinie ein und wechsle zwischen den drei Schwellen. Warum wandern die auffälligsten Stellen? Prüfe den Abstand zu markanten Nachbarrippen. Die [Auswertung](../survey/B153-016.md) unterscheidet den Verlauf der Kette von der Lage einzelner Helligkeitsminima.

## B298-016 · Zwei helle Punkte bei 79° Süd

Vergleiche in V298-020 die [erste](../../site/media/radar/visual/8aa409a4-eb38a0bf35b6cd13.svg) und die [zweite Lesung](../survey/B298-016/8aa409a4.svg). Auf welcher Seite jedes hellen Punkts liegt der dunkle Fleck? Beide Lesungen beschreiben dasselbe Paar. Ihre Marken liegen 237 m auseinander, die Prüffelder teilen 3.968 von 4.225 Pixeln. Ob die hellen und dunklen Seiten bei umgekehrtem Radarblick tauschen, bleibt offen. Der Gegenblick fehlt.

Die [beiden Lesungen](../survey/B298-016-readings.json) empfehlen dieselben sieben von acht Bildern zur Nachprüfung. In V298-017 und V298-021 liegen die Marken auf gültigen Pixeln, doch die Prüffelder enthalten Lücken. Die [Messmaske](../survey/B298-016-mask.json) zeigt 1.577 von 2.915 und 974 von 990 gültigen Pixeln in den beiden Schnittflächen. Beide Vergleiche bleiben für die reguläre Auswertung offen. [Bericht und Gegenproben](../survey/B298-016.md)

## B151-240 · Wo schließt sich der Keil?

Vergleiche bei [V151-245](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A2f8894e9&view=1&layers=visual#radar) zuerst die [erste](../../site/media/radar/visual/2f8894e9-eb38a0bf35b6cd13.svg) und die [zweite Lesung](../survey/B151-240/2f8894e9.svg) des Linksblicks. Zwei schräge Linien treffen auf ein gewundenes Band. Die Marken liegen nur 168 m auseinander, die Prüffelder teilen 4.032 von 4.225 Pixeln. Verfolge beide Linien im Gegenblick über das Band hinweg. Die hellen und dunklen Seiten wechseln. Wo müsste eine dritte Kante liegen, damit sich der Keil schließt? Die [vier Querprofile](../survey/B151-240-fork.json) prüfen, wie genau sich einzelne Helligkeitsspitzen wiederfinden lassen.

Die [beiden anonymen Lesungen](../survey/B151-240-readings.json) empfehlen elf der 16 Ansichten übereinstimmend zur Nachprüfung. Nur bei vier davon überlappen die markierten Prüffelder. Die Übereinstimmung über ein Bild kann also verschiedene Stellen betreffen.

## B192-104 · Gleiches Bild, gleicher Ort?

Öffne den [hellen Strich](https://alexanderr1991.github.io/VENUS/?punkt=visual%3Af1ee7d81&view=1&layers=visual#radar) und die [zweite Markierung](../survey/B192-104/f1ee7d81.svg). Beide liegen auf derselben schmalen Flanke, drei Rasterpixel auseinander. Jetzt vergleiche die [erste Markierung](../../site/media/radar/visual/c7ee33a1-eb38a0bf35b6cd13.svg) und [die zweite](../survey/B192-104/c7ee33a1.svg) in V192-106. Zwei ähnliche Bündel liegen über 15 km auseinander. Die beiden Lesungen wählen dieselben fünf Bilder aus. Wie viel ihre Prüffelder gemeinsam haben, steht im [Vergleich](../survey/B192-104.md).

## B062-016 · Eine Punktreihe oder ein Streifen?

Folge den [dunklen Punkten in V062-021](https://alexanderr1991.github.io/VENUS/?punkt=visual%3A79cb8111&view=1&layers=visual#radar) von unten nach oben. Die [zweite Markierung](../survey/B062-016/79cb8111.svg) liegt 24 Zeilen höher und eine Spalte weiter links. Die Spur wechselt ihre Breite und quert Flächen verschiedener Helligkeit. Im [Vergleich von fünf Streifen](../survey/B062-016.md) zeigt der mittlere über die ganze Bildhöhe stärkere Helligkeitssprünge. Wie ließe sich mit einer anderen Radarbahn eine Bildnaht von einer ortsfesten Spur unterscheiden?

Das [Bildregister](visual.json) umfasst bis einschließlich B062-016 insgesamt 380 Fenster mit 550 Ansichten, 318 lokalen Vergleichen und 3.852 vollständigen Texturfeldern. Die 216 Hinweise verteilen sich auf 182 Fenster.

## B245-024 · Dieselbe Linie an verschiedenen Bildpunkten

Verfolge im [Bildpaar](../../site/media/radar/visual/b7d40284-eb38a0bf35b6cd13.svg) den feinen Faden unterhalb der Mitte. Wo kreuzt er die kräftigeren Bänder? Am festen Ort kehrt sich der Kontrast um. Mit einem Versatz aus 14 umliegenden Feldern ist die Spur wieder heller als ihre Flanken. Der [Vergleich über 32,9 km](../survey/B245-024.md) zeigt beide Ergebnisse und vier Kontrollwege. Beim [körnigen Streifen](../../site/media/radar/visual/f8ca3b69-eb38a0bf35b6cd13.svg) fehlt die starke Körnung im Gegenblick.

Bis einschließlich B245-024 umfasst das [Bildregister](visual.json) 388 Fenster mit 566 Ansichten, 334 lokalen Vergleichen und 3.976 vollständigen Texturfeldern. Die 226 Hinweise verteilen sich auf 190 Fenster.

## B036-056 · Ein dunkles Feld mit anderer Körnung

Schau zuerst auf die Unterkante des [Feldes in V036-057](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B036-056&image=7ab64bc7506c32d8). Wie stark wechseln die Grauwerte von Punkt zu Punkt oberhalb und unterhalb dieser Grenze? Zwei getrennte Lesungen markieren denselben Streifen. Schon im [ursprünglichen Mosaik](../survey/B036-056-grain.json) ist der Wechsel innen deutlich stärker als links und rechts daneben. Die beiden Zellenpaare im Streifen hängen davon ab, ob der Filter Lücken schließt. Im [Bericht](../survey/B036-056.md) steht, wie sich das prüfen lässt. Rechtsblick und Stereoaufnahme fehlen.

Bis einschließlich B036-056 umfasst das [Bildregister](visual.json) 396 Fenster mit 574 Ansichten, 334 lokalen Vergleichen und 4.024 vollständigen Texturfeldern. Die 232 Hinweise verteilen sich auf 196 Fenster.

## B015-024 · Drei Stufen an einer hellen Spur

Folge in [V015-028](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B015-024&image=1596b0709301e8f5) der hellen Spur rechts unten. Vergleiche die Stufen mit der Linie weiter rechts. Springt sie auf denselben Zeilen? Im [vergrößerten Ausschnitt](../survey/B015-024-step.svg) siehst du die drei Stellen. Die hellen Punkte der ersten Prüfmarke liegen weiter westlich. Im [Zeilenvergleich](../survey/B015-024.md) ist der Versatz lokal und schon vor der Umrechnung sichtbar. Die ursprünglichen Aufnahmestreifen könnten eine mögliche Naht im Mosaik klären.

Bis einschließlich B015-024 umfasst das [Bildregister](visual.json) 404 Fenster mit 582 Ansichten, 334 lokalen Vergleichen und 4.088 vollständigen Texturfeldern. Die 239 Hinweise verteilen sich auf 203 Fenster.

## B259-160 · Welche Bögen bleiben?

Folge dem hellen Rand über dem [dunklen Oval in V259-163](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B259-160&image=f261204cb2de2746). Wo verliert er sich im zweiten Blick? Im [Vergleich über die Fenstergrenze](../survey/B259-160-seam.svg) bleiben Teile des Bogens erhalten. Die vier schmalen schwarzen Unterbrechungen rechts davon fallen in Lücken der Datenmaske. Beim [Hakenpaar in V259-165](https://alexanderr1991.github.io/VENUS/aufnahmen.html?run=B259-160&image=2e8ca2e11e7de181) übertrifft der Kontrast in jeder Ansicht alle acht Nachbarfelder. Die [Gegenproben](../survey/B259-160.md) zeigen, wie sich die hellen Flanken zwischen den Ansichten verschieben.

Bis einschließlich B259-160 umfasst das [Bildregister](visual.json) 412 Fenster mit 598 Ansichten, 350 lokalen Vergleichen und 4.208 vollständigen Texturfeldern. Die 253 Hinweise verteilen sich auf 210 Fenster.
