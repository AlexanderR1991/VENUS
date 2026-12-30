# Was zeigen die Bilder bei zweimal 9/9?

**31 Richtungspaare an 21 Bildpositionen in 14 Fenstern bis B079-008.** In den meisten Ausschnitten ziehen helle, oft gekrümmte Streifen über den Bildrand hinaus. In A11 ist auch im Gegenblick ein schräger Querzug erkennbar. A26 zeigt, wie ein einziges helles Band in drei überlappenden Ausschnitten auffallen kann. Keine der Tafeln zeigt eine eindeutig abgegrenzte Pyramide.

## Auswahl und Grenzen

Die erste Tabelle umfasst alle beidseitigen 9/9-Fälle im [Paket `legacy`](runs/second/legacy-3b7d149fb4637e64.json). Sechs stammen aus dem alten Raster, fünf kamen dort durch die geänderte Auswahl hinzu und 18 durch versetzte Felder. Beide Filter bestehen auch im Gegenblick. Die neun Teilbilder überlappen sich. Zwei Richtungen messen die Wiederholung der Radarhelligkeit im ganzen Feld. Ob sich zwei Geländelinien tatsächlich kreuzen, bleibt eine eigene Frage.

Für jede der 29 Meldungen wurden die [geprüften FMAP-Daten](runs/legacy-3361b4008074b2fa.json) in einer [1:1-Tafel](../../tools/direction_details.py) geöffnet. Sie zeigt den unmarkierten Ausschnitt, eine kontrastverstärkte Kopie und den Gegenblick mit derselben Markierung. Das gelbe Quadrat umfasst 48 × 48 Pixel mit auffälligen lokalen Grauwerten. Es kann weit von einer auffälligen Linie entfernt liegen. Die Auswahl der Tafeln und Markierungen war bekannt. Diese Nachsicht ändert keine Farbe.

## Sichtbefunde

Die Position gibt die linke obere Ecke des 384 × 384 Pixel großen Ausschnitts im korrigierten Raster an, ab null nach rechts und unten. L und R bezeichnen den Ausgangsblick. Je Zeile wurden beide Blicke verglichen. L + R bedeutet, dass beide Suchen an dieser Position ein Paar lieferten.

| Fenster | x, y | Start | Sichtbefund und nächste Gegenprobe |
| --- | --- | --- | --- |
| T16 | 576, 192 | L | Fast senkrechte helle Linien in der Mitte treffen auf ein welliges Band im oberen Drittel. Die schmalen Linien sind im Rechtsblick kräftiger. Die Spuren über den oberen Rand hinaus verfolgen. |
| A09 | 384, 192 | L + R | Ein Fächer gebogener Linien öffnet sich nach rechts oben. Am rechten dunklen Zwischenraum verläuft im Linksblick ein heller Saum. Die beiden Flanken getrennt vergleichen. |
| A11 | 768, 192 | L | Ein dünner Zug von links oben nach rechts unten schneidet mehrere flachere Streifen. Im Rechtsblick reicht er deutlicher bis zum rechten Rand. Die Kreuzungsstellen aus dem Linksblick vorgeben und im Rechtsblick prüfen. |
| A16 | 960, 0 | L + R | Beide Markierungen treffen dasselbe fast waagerechte Doppelband rechts unter der Mitte. Darüber läuft eine schräge Linie auf das Band zu. Prüfen, ob sie unterhalb weitergeht. |
| A19 | 192, 384 | L | Zwei helle Bündel oben rechts laufen schräg zum Rand. Darunter liegt ein flacher Bogen. Den Abstand längs der Bündel in beiden Blicken vergleichen. |
| A19 | 384, 192 | R | Die Streifen verdichten sich nach rechts unten. Eine dünne, fast horizontale Spur quert das obere Drittel. Die Fortsetzung dieser Spur außerhalb des Fächers prüfen. |
| A23 | 1152, 192 | L + R | Beide Markierungen sitzen an verschiedenen Stellen desselben breiten Querbands. Im Rechtsblick tritt eine schräge Linie darüber und darunter hervor. Das Band ausblenden und die Linie separat verfolgen. |
| A24 | 384, 0 | L + R | Beide Blicke markieren den schrägen Fächer unten links. Oben verlaufen flach gewellte Linien, unten rechts bleibt ein kurzer heller Strich. Die beiden Bildhälften getrennt auf Wiederholung prüfen. |
| A25 | 384, 192 | L | Links oben liegen helle Schrägstreifen dicht zusammen. Fast senkrechte Teilstücke kreuzen einige davon. Prüfen, welche Stücke über mehrere Zwischenräume verbunden bleiben. |
| A25 | 192, 0 | R | Der markierte dunklere Zwischenraum liegt am linken Rand. Die langen hellen Schrägstreifen laufen in beiden Blicken über ihn hinweg nach rechts unten. Die Randlage mit dem westlichen Anschluss vergleichen. |
| A25 | 384, 384 | R | Die schrägen Linien bleiben über die Breite sichtbar. Eine gebogene, steilere Linie durchquert die untere Mitte. Die Positionen ihrer Schnitte in beiden Blicken abgleichen. |
| A26 | 768, 0 | L + R | Unter mehreren dünnen Wellen liegt im unteren Viertel ein breites helles Band. Die Markierungen liegen weit auseinander auf demselben Band. Seine Breite an mehreren Stellen messen. |
| A26 | 768, 192 | L + R | Dasselbe Band liegt jetzt im oberen Drittel. Darunter bleibt eine große körnige Fläche mit wenigen kurzen Strichen. Den Richtungstest oberhalb und unterhalb des Bandes vergleichen. |
| A26 | 960, 192 | R | Am linken Rand läuft das breite Band schmaler und mit einem Knick nach rechts weiter. Die Überlappung mit dem vorigen Feld bei der Zählung berücksichtigen. |
| A27 | 384, 0 | L + R | Unten links laufen helle schräge Linien zusammen, im Rechtsblick dominiert eine breite Flanke. Die Verzweigung jenseits der Markierung auf beiden Seiten verfolgen. |
| A27 | 1152, 0 | L + R | Einzelne Schrägzüge ändern ihre Neigung. Die Markierung unten links aus L ist in R schwach, die Markierung rechts oben aus R in L deutlich. Die beiden Stellen getrennt prüfen. |
| A27 | 768, 384 | L + R | Mehrere lange, fast parallele Züge. Links der Mitte fällt in L eine kurze senkrechte Punktfolge auf. Vor einer Deutung die betroffenen Rasterspalten auf Messfehler prüfen. |
| TN03 | 960, 0 | L + R | Links unten liegt ein dunkler, nach rechts schmaler werdender Bereich zwischen gebogenen Linien. Der untere Rand ändert sich im Gegenblick. Den Rand nach Abgleich der umgebenden Linien neu vergleichen. |
| TN06 | 1152, 192 | L | Im unteren rechten Viertel trifft ein heller, fast senkrechter Zug auf kürzere schräge Spuren. Im Rechtsblick ist die markierte Stelle viel schwächer. Die Linie oberhalb und unterhalb der Markierung verfolgen. |

## Zwei weitere Paare im weltweiten Raster

Auch diese beiden Tafeln wurden mit festem Gegenblick nachgesichtet. Beide Paare stammen aus versetzten Feldern und bestehen beide Ganzfeldfilter auch im Gegenblick.

| Fenster | x, y | Start | Sichtbefund und nächste Gegenprobe |
| --- | --- | --- | --- |
| [V078-175](runs/second/B078-168-3b7d149fb4637e64.json) | 332, 192 | L | Oben links beginnen Streifen, die nach rechts unten auseinanderlaufen. Am rechten Rand treten helle, geschwungene Linien im Gegenblick deutlicher hervor. Oben links ist dort eine dünne dunkle Reihe zu sehen. Diese Reihe und den Rand getrennt vom Fächer prüfen. |
| [V078-189](runs/second/B078-184-3b7d149fb4637e64.json) | 960, 192 | R | Dicht benachbarte schräge Rippen krümmen sich im unteren Abschnitt leicht. Die Stelle links unten wechselt im Gegenblick nur schwach die Helligkeit. Entlang der Krümmung prüfen, ob der Abstand zwischen den Rippen gleich bleibt. |

## Können parallele Streifen dasselbe Ergebnis liefern?

**Ja, bei allen 31 Paaren.** Für jedes gemessene Paar wurde eine einzelne Sinuswelle mit parallelen Streifen so gewählt, dass sie sich bei beiden Verschiebungen wiederholt. Jedes dieser künstlichen Bilder bestand den festen Test in neun Teilbildern und mit beiden Ganzfeldfiltern. Das ist ein Gegenbeispiel zur Deutung als Gitter. Es bestimmt weder die tatsächliche Ursache noch die Fehlalarmrate auf der Venus.

Die [Streifenprobe](counterchecks.md#streifen) lässt sich mit dem neuen Messbeleg aus dem Projektstamm wiederholen.

```python
from tools.stripe_control import diagnose
from tools.survey_grid import ROOT, read

jobs = ('legacy', 'B078-168', 'B078-184')
runs = [read(ROOT / f'research/review/runs/second/{j}-3b7d149fb4637e64.json') for j in jobs]
hits = [h for data in runs for r in data['records'] for v in r['views'].values() for h in v['items']
        if (h.get('opposite') or {}).get('joint') == 9]
print(len(hits), sum(bool(diagnose(h).get('passed')) for h in hits))
```
