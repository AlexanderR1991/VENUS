# Zwei neue Streifen · Festlegung vor dem Datenabruf

Grundlage ist `f1f60755a22be6e685177305183bf55e015c9e65`. Frage: Bleiben Pyramiden- oder Gitterformen in der zweiten Magellan-Ansicht bestehen? Wie viel gewinnt der experimentelle Seitenlichtfilter bei kleinen Formen auf neuen Hintergründen?

| Gruppe | IDs | Start x, y (FMAP, nullbasiert) | Rohfenster B × H | Zentrum des Streifens |
| --- | --- | --- | --- | --- |
| north10 | N10-01 bis N10-16 | 347986, 103113 | 1562 × 768 | 10,5° N · 76° O |
| equator | EQ-01 bis EQ-16 | 7426, 117899 | 1536 × 768 | 0° · 194° O |

Zwei weit getrennte niedrige Breiten als Ergänzung zu Artemis und Tellus. Je 16 benachbarte Fenster nach Osten, im Suchraster je 1536 × 768 Pixel. Keine Überschneidung mit den registrierten 84 Fenstern. Beide FMAP-Ansichten nach [Quellregister](../../../atlas/sources.json), Prüfsumme über jedes unveränderte Rohfenster. Auch leere und einseitig auswertbare Fenster bleiben im Protokoll. Kein Ersatz nach Sichtung.

1. Unveränderte Paarsuche v1, Schwelle 0,65 für Pyramiden und Gitter. Gleicher Ort, gleiche Größe und Orientierung in der Gegenansicht. Alle prüfbaren Pyramidenvorschläge einschließlich der Werte unter der Schwelle zählen. Gitter nur an Treffern und Maxima gegenprüfen. Fehlende Daten separat. Zusätzlich alle 30 internen Fenstergrenzen mit dem bestehenden Überlappungsverfahren prüfen, ohne Flächenzuwachs.
2. Seitenlichtversuch je Ansicht separat. Überlappungen mit v1 wie in `combine` entfernen. Zusatztreffer ab 0,65 mit Nebennaht ≥ 0,75 in derselben diagonalen Ausrichtung im Gegenblick prüfen. Beide Kriterien müssen dort erneut gelten. Kein Nachjustieren oder Mischen der Werte mit v1.
3. Linksblick der Fenster 02, 06, 10, 14 je Streifen. Je zwölf vorgegebene Plätze mit `sidelook_transfer.positions`, Seed 914200 + Fensternummer (+100 am Äquator). Ausfälle nicht nachbesetzen. A, B und zweigeteilte Negativkontrolle mit 40 DN auf Kopien. Einmal 32–104 Pixel Seitenlänge gemäß Generator, einmal zyklisch 20, 21, 22, 23 Pixel auf denselben gültigen Plätzen. Treffer über `benchmark_sidelook.evaluate`. Keine künstliche Form im Atlas.
4. Auffälligkeiten mit Quelle, Maske, Gegenwert und möglichen Bildartefakten dokumentieren. Keine automatische Aufwertung von Farbe oder Befund. Ein Rangmaximum und eine bestandene Formprüfung erlauben für sich keine Aussage über Ursprung oder Höhe.
