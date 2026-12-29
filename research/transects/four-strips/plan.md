# Vier weitere Streifen · Prüfplan vor dem Abruf

Fortsetzung von [Äquator und 10,5° Nord](../two-strips/) auf `308a7dd3aef0cd10e4ebe4923f9506a729e9ed9b`. Der Hauptzweig steht bei `24777f6361be0b1a8cdf64e8e7357dba07877260`. Die zusätzlichen Breiten verteilen sich auf beide Halbkugeln. Die Wahl der Längen dient dem räumlichen Abstand. Keine Auswahl nach Radarwert oder Geländetyp.

| Reihe | Mitte | Erstes Rohfenster x, y, Breite, Höhe | Startwert |
| --- | --- | --- | ---: |
| north20 · N20-01 bis N20-16 | 20° N · 158° O | 462868, 89736, 1635, 768 | 914400 |
| south25 · S25-01 bis S25-16 | 25° S · 315° O | 176538, 153102, 1695, 768 | 914500 |
| north50 · N50-01 bis N50-16 | 50° N · 245° O | 72409, 47492, 2390, 768 | 914600 |
| south45 · S45-01 bis S45-16 | 45° S · 55° O | 313535, 181264, 2172, 768 | 914700 |

1. Je 16 benachbarte [Magellan-FMAP-Fenster](../../../atlas/sources.json) ostwärts, je 1.536 × 768 Zellen nach Breitenkorrektur. Beide Blickrichtungen und SHA-256 der Rohwerte sichern. Ränder und ungültige Zellen wie in v1 ausschließen. Alle Fenster und fehlende Messungen protokollieren, keine Ersatzfelder.
2. Schwelle 0,65 für die unveränderte Pyramiden- und Gittersuche. Pyramiden von 1,5 bis 12 km. Gegenansicht an derselben Stelle, Richtung und Größe, auch unterhalb der Schwelle für alle gültigen Pyramidenvorschläge. Gitter an Treffern und Maxima. Je Streifen alle 15 inneren Grenzen separat mit 384 Pixeln Überstand je Seite, ohne Flächenzuwachs.
3. Zusatzfilter für zwei benachbarte helle Flächen getrennt halten. Erfordert Wert ≥ 0,65 und beide Hälften der zweiten Diagonale ≥ 0,75. Identische Teilungsrichtung im Gegenblick. Keine automatische Farbwertung.
4. Übertragbarkeit wie im [ersten Versuch](../two-strips/plan.md) auf den neuen Linksblick-Hintergründen 02, 06, 10, 14 prüfen. Je zwölf feste Plätze, Startwert plus Fensternummer. Formen A, B und diagonal zweigeteilte Kontrolle, jeweils mit 40 DN auf Kopien. Die Seitenlängen 20–23 Pixel gemeinsam auswerten, getrennt von 32–104 Pixeln. Keine Nachbesetzung.
5. Zusätzlich je Streifen das stärkste v1-Paar sowie alle v1-Pyramidentreffer ab 0,65 nachprüfen. Die archivierte Schablone auf beiden Ansichten gemeinsam um −2 bis +2 Zellen in beiden Achsen verschieben. Als lokale Kontrolle dieselbe Schablone an den acht Nachbarorten je 80 und 160 Zellen Achsenversatz prüfen, soweit die Maske reicht. Immer den kleineren Wert beider Blicke verwenden. Getrennt berichten. Weder Nachoptimierung noch neue Fundorte durch diese Diagnose. Die Kontrollstellen sind keine unabhängige Stichprobe.
6. Bei Auffälligkeiten Bildumgebung auf durchgehende Strukturen, Mosaiknähte und mögliche Radarartefakte prüfen. Formwerte sind keine Wahrscheinlichkeiten. Eine Höhenhypothese bleibt ohne geeignete zusätzliche Daten offen.
