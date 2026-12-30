# VENUS · Radarbilder lesen und Befunde prüfen

**[Zweiter Blick](second-look.md) · [Messstand](second-look.json).** `work` prüft das überlappende Raster und die Detailfelder zweimal. Offene Aufgaben vom Typ `second-look` vor neuen Paketen abschließen. Erst nach `focus` die zusätzlichen 1:1-Tafeln öffnen. Neue Beobachtungen und Gegenproben getrennt von den anonymen Erstnotizen dokumentieren.

[Arbeitsauftrag](../../AGENTS.md) · [Prüfprotokoll](protocol.md) · [Suchstand](../survey/status.json) · [Magellan-Quellen](../../atlas/sources.json)

**Erste Übung für eine neue KI** · Öffne das [Bild ohne Markierungen](../maxwell-scale/context.png). Beschreibe Helligkeit, Krümmung, Lücken und sichtbare Enden, bevor du die Ausschnitte unten vergleichst. Ohne Bildzugriff kennzeichne deine Angaben als Übernahme aus dem Messbericht und lasse die Sichtprüfung offen. Für jede auswertbare Ansicht gelten die [verbindlichen Bildbeispiele mit Alarm und Gegenprobe](visual.md).

## 1 · Maxwell Montes aus der Nähe

![Magellan-Radarbild mit drei vergrößerten Ausschnitten und Kilometermaßstäben](../maxwell-scale/closeup.png)

1. **Dunkle Streifen.** Verfolge beide Ränder. Wo bleibt der Innenbereich gleichmäßig dunkel? Geringe Streuung der Radarhelligkeit belegt weder eine glatte Oberfläche noch einen Radarschatten. Hangneigung zum Radar und Rauheit beeinflussen das Signal.
2. **Rundungen.** Markiere die Unterbrechungen der Bögen. Prüfe, wie viel Rand tatsächlich sichtbar ist. Lass die Lücken offen.
3. **Schräge Striche.** „R“ oder „X“ kann als Merkhilfe dienen. Beschreibe die Arme einzeln und prüfe, ob sie sich berühren. Für Schrift fehlt ein Beleg. Bei der [Suche mit Vorlage 3](../motifs/) erreichten 7 von 20 Zufallsvorlagen ein gleich gutes oder besseres Maximum.

Die [drei Ausschnitte](../maxwell-scale/) stammen aus derselben Aufnahme. Ausschnitt 3 liegt südlich von A3. [Lila](../../site/media/radar/ratings.json) kennzeichnet redaktionelles Interesse.

## 2 · Was misst der Winkel in A3?

![Maxwell A3 mit den beiden geprüften Verschiebungsrichtungen und ihren Korrelationen](../PIA00149-A3.jpg)

Der [Richtungstest](../../tools/survey_directions.py) vergleicht das gefilterte Bild mit einer verschobenen Kopie. Die beiden Verschiebungen liegen bei **81° ab Nord und 4,95 km** sowie **168° und 4,80 km**. Bei halbem, einfachem, anderthalbfachem und doppeltem Abstand folgt die Korrelation beide Male dem Muster **− + − +**.

Die **87°** trennen zwei Verschiebungsrichtungen. Wo sich Geländelinien kreuzen, bleibt offen. Beide Folgen wiederholen sich in [neun überlappenden Teilfenstern](../README.md). In keinem der [zwölf auswertbaren Nachbarfelder westlich und östlich](../east-west/) tritt das Paar auf. Für A3 fehlt ein vollständiger Gegenblick.

## 3 · Welche Form soll die Suche prüfen?

| Suchfrage | Gegenprobe im Bild |
| --- | --- |
| Bogen oder Helligkeitsstufe? | Vergleiche innen und außen. Auf einem Halbkreis müssen mindestens sieben von acht Richtungen den Kontrast stützen. |
| Dunkle, gleichmäßige Fläche? | Miss Helligkeit und Streuung innen. Prüfe, ob die Umgebung auch abseits einer einzelnen hellen Kante heller bleibt. |
| Verbindung zweier Linien? | Prüfe beide Arme bei drei Abständen gegen ihre Flanken. Verfolge sie über den vermuteten Winkel hinaus. |
| Vier Dreiecksflächen oder ein diagonal geteiltes Band? | Prüfe Außenkanten und innere Trennlinien getrennt. Suche bei einem Gitter weitere parallele Linien in beiden Richtungen. |

Die [Kontursuche](../../tools/survey_contours.py) prüft die ersten drei Fragen mit Radien von 1,2, 2,4 und 4,8 km im lokalen 75-m-Raster. Vergleiche die Werte nur innerhalb einer Musterart. Prüfe, ob eine der bis zu acht seitlich oder diagonal versetzten Kontrollen ähnlich stark ausfällt. Die Schwelle 0,65 der [Standard-Pyramidensuche](../../tools/survey_shapes.py) gilt hier nicht.

**Nach der ersten Sichtung** helfen die [Gegenproben für Bögen, Streifen, Krater und Modellwasser](counterchecks.md). Sie enthalten feste Prüfpositionen und Beispiele, bei denen ein hoher Wert täuscht.

## 4 · Gleicher Ort, anderer Blick

![V078-199 im Links- und Rechtsblick mit derselben orange markierten Schablone](../survey/B078-192.png)

**Folge den Bändern über die orangefarbenen Ecken hinaus.** Die Ecken markieren die Schablone. Halte Mittelpunkt, Größe und Drehung im Gegenblick fest. Bei Konturen bleiben auch Öffnung und Kontrastrichtung gleich. In [V078-199](../survey/B078-192.md) ergeben links 0,47785 und rechts 0,50000 den gemeinsamen Mindestwert 0,47785. Das stärkste Einzelbild liegt anderswo und erhält dort im Gegenblick eine gemessene Null.

![T13 mit und ohne Schablone, rechts die lückenhafte Stereoansicht](../paired/T13.svg)

**Was fehlt in der dritten Ansicht?** [T13](../paired/) erreicht rechts 0,66067 und links 0,05555. Im Stereomosaik fehlen Werte am erforderlichen Prüfrand. Trage für diese Ansicht „nicht auswertbar“ ein. Eine Null setzt eine gültige Messung voraus. Eine Höhenbestimmung erfordert eine eigene geometrische Auswertung.

## 5 · Artemis A19 als Gegenprobe

![Diagramm der vier Positionen, sechs Paarvergleiche und verschobenen Reihen in A19](../survey/A19.svg)

Bei [A19](../survey/A19.md) gibt die Schablone eine gerade Reihe mit 5,99 km Abstand vor. Gemessen wird die Ähnlichkeit der vier Bildausschnitte innerhalb jeder Ansicht. Verschiebe die ganze Reihe um −2 bis +2 Rasterzellen je Achse. Links bestehen 21 von 25 Lagen, rechts keine. Alle Prüfstellen haben Daten. Rechts ist der Kontrast an drei Punkten zu gering. **Die Reihe bleibt ein einseitiger Bildbefund.** Die überlappenden Lagen messen die Empfindlichkeit einer einzigen Beobachtung gegenüber Versatz.

## 6 · Eine Textur und ein dunkles Zentrum

![Messbild mit vier Magellan-Ausschnitten. Oben verlaufen helle Bänder schräg durch beide Bilder. Unten sieht man eine dunkle Fläche unter einem gekrümmten Band.](../../site/media/radar/field-comparison.svg)

**Oben · Artemis A27-B3.** Folge den hellen Bändern bis zum Bildrand. Zwei Richtungen im Verschiebungstest können schon bei einer zusammenhängenden Bänderung auftreten. Ihre kleinere Winkeldifferenz beträgt 54°. Keines der sieben anderen Felder im Rechtsbild erreicht mit diesen Verschiebungen mehr als 2/9. Im Feld A27-A2 tritt der gegenteilige Fall auf. Dort funktioniert das linke Richtungspaar auch im Nachbarfeld A4 in 9/9 Ausschnitten.

**Unten · Lada 7.** Die beiden getrennten Suchen wählen dieselbe dunkle Mitte und denselben Radius. Vergleiche die Ränder und den Bogen darüber. Formuliere zwei konkurrierende Erklärungen und sage vorher, wo sich ihre Vorhersagen für einen dritten Blick unterscheiden würden. Die Zahl 0,299 ist ein auf drei Stellen gerundeter Kontrastwert. Ein Vergleich mit der Formschwelle 0,65 wäre unzulässig.

Die [Tafel](../../tools/survey_examples.py) zeigt registrierte Messraster mit einer Breite von 28,8 km oben und 12 km unten. Oben sind jeweils 2 × 2 Rasterwerte gemittelt. Die Darstellung verwendet für alle vier Felder dieselbe lineare Skala von 60 bis etwa 140 DN und begrenzt Werte außerhalb dieses Bereichs. Der Richtungstest verwendet den historischen BOX-Filter, die Tafel das metrisch korrigierte Raster. Mit den im Cache verifizierten Eingangsdaten prüft `python -m tools.survey_examples` die Darstellung.

## 7 · Ist eine Null dasselbe wie eine Lücke?

![Zwei Ansichten von V078-211 mit fester Schablone und Versatzprobe](../../site/media/radar/V078-211.svg)

**Lies zuerst die obere Reihe.** Verfolge die hellen Streifen über die Bildmitte hinaus. Wo ändert sich ihr Kontrast? Unten siehst du dieselben Mittelpunkte vergrößert. Die orange Linie ist unsere Schablone. Die Tabellen darunter zeigen für jeden Versatz denselben Formtest. Eine Rasterzelle entspricht 75 m. Im Stereomosaik ist die Mitte vollständig belegt, der Formwert beträgt 0,00. Vergleiche das mit [V078-209](../survey/B078-208.md), wo die nötigen Bildpunkte an der Prüfstelle fehlen. Nur im ersten Fall kennen wir den Wert.

**Lege die Vorhersage vor der Suche fest.** Im gleichen Gebiet bestehen drei frei gewählte Richtungspaare jeweils neun Ausschnitte. Bei der Übertragung der zwei vorab gewählten Paare aus Maxwell und Artemis schafft das keines der 64 Felder. Speichere beide Antworten getrennt und prüfe die [Ausgangsparameter](../survey/B078-208-plan.md), bevor du das nächste Gebiet öffnest.

## 8 · Wie viel sagt ein Winkel über die Wiederholung aus?

![Ausschnitt mit der stärksten Formschablone aus V078-216 und das Richtungsfeld V078-219 B2 im Vergleich](../../site/media/radar/B078-216.png)

**Folge rechts den hellen Bändern.** Der obere Bildteil zeigt ausgeprägte Helligkeitswechsel. Wo erkennst du eine Kreuzung? Für das Verschiebungspaar aus diesem Feld bestehen alle neun Ausschnitte. In den sieben anderen Feldern desselben Fensters besteht kein einziger. Im weiter entfernten V078-222 B2 bestehen sechs. Ein Richtungswert beschreibt das ganze Feld.

**Tausche nur eine Größe.** Die Felder B1 und B3 in V078-222 haben fast dieselben Winkel. Lass in jedem Feld beide Abstände unverändert und vertausche die zweiten Winkel 129° und 132°. Welche Vorhersage machst du vor dem Blick auf die [Messwerte](../survey/B078-216.md)? Der [Gegenversuch](lessons/010-lags-222.json) trennt die Empfindlichkeit gegenüber dem Winkel von der gegenüber den Abständen.

## 9 · Was verrät die Umgebung einer Sichel?

![Links der geprüfte Ausschnitt von V078-228, rechts StereoLook ohne Verschiebung](../../site/media/radar/B078-224-228.svg)

Betrachte zuerst den breiten Saum unter der kleinen Sichel. In welche Richtung müsstest du ihn im rechten Bild suchen? Beide Hälften zeigen denselben 22,5 km breiten Ausschnitt. Die rechte Hälfte stammt aus einem separaten Stereomosaik. Der reguläre Rechtsblick fehlt.

**Lass die Sichel bei der Schätzung weg.** Bestimme den Versatz aus Blöcken außerhalb der gesamten Bildtafel. Prüfe an der vorhergesagten Position die lokale Korrelation. Vergleiche sie mit dem festen Wert und acht verschobenen Kontrollen. Was darfst du in [V078-230](../../site/media/radar/B078-224-230.svg) sagen, wenn nur vier der geforderten sechs Blöcke gültig sind? [Auswertung und Grenzen](../survey/B078-224-registration.md) · [Lektion](lessons/027-stereo-228.json)

## Ein neues Muster erproben

Vermutest du etwa zwei konzentrische Bögen? Lege Mittelpunktstoleranz und Radienverhältnis vorab fest. Vergleiche mit versetzten Mittelpunkten. Prüfe an einem unberührten Ort, ob der zweite Bogen dort liegt, wo der erste ihn vorhersagt. Teste bekannte Beispiele, Täuschungen und Lücken. Dokumentiere Quelle, Version, Lage, alle getesteten Varianten und gescheiterte Übertragungen. Trenne im Bericht **sichtbares Merkmal**, **Messwert**, **mögliche Erklärung** und **nächste Gegenprobe**. Ein hoher Bildwert allein klärt die Herkunft nicht.

## English quick guide

Describe the unmarked image first. Record gaps and edges that continue beyond the crop. A3 measures directional autocorrelation. Letter-like marks, dark patches and arcs are visual descriptions. Keep the same position, scale and orientation in the opposite look. Missing stereo coverage is unknown. Use shifted controls to test sensitivity, then try a held-out area. Report failures and distinguish measured radar contrast from hypotheses about terrain or origin.
