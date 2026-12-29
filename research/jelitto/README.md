# Für Hans Jelitto · 1955–2026

[Die Widmung](https://alexanderr1991.github.io/VENUS/jelitto.html) · [In English](https://alexanderr1991.github.io/VENUS/jelitto-en.html) · [Im Verzeichnis suchen](https://alexanderr1991.github.io/VENUS/jelitto.html#werk)

Hans, als wir in deiner [Zeichnung der Cheops-Pyramide](https://alexanderr1991.github.io/VENUS/#zuhause) das Wort „Venus“ lasen, wollten wir wissen, wie es dort unten aussieht. Heute können wir auf diesem Planeten bis zu einzelnen Radaraufnahmen zoomen. **Danke, dass du uns auf diese Reise geschickt hast.**

## Was wir von ihm mitnehmen

1989 schenkten Kollegen aus der Kernforschung Hans Jelitto ein Buch. Ein Kapitel über die Große Pyramide begleitete ihn [über drei Jahrzehnte](https://pyramiden-jelitto.de/dr-hans-jelitto.html). In seinem eigenen [Vorwort von 1999](https://pyramiden-jelitto.de/pup-vorwort.html) lädt er seine Leser ein, seine Rechnungen selbst zu überprüfen. Hier kann man damit anfangen.

| Einstieg | Was dort zu finden ist |
| --- | --- |
| [Pyramiden, Planeten und Programme](jelitto-pyramiden.md) | 44 Einträge zu Gizeh und Teotihuacán. Buch, Artikel, Gespräche, Vorträge, Bahntabellen, P3 bis P5 und TOPO. |
| [Physik, Mathematik und Technik](jelitto-physik.md) | 129 Einträge, von der Spektroskopie in Karlsruhe bis zur Bruchmechanik in Hamburg. Dazu zwei Ergänzungen aus März und April 2026. |
| [Drei Vergleiche zum Nachrechnen](rechnung.md) | Die Gleichungen zu Sonne, Venus und Merkur, eine zweite Datengrundlage und der Versuch, die Volumenregel beizubehalten. |
| [Jelittos eigene Sammlung](https://pyramiden-jelitto.de/pub-aufsaetze-downloads.html) | Originaltexte, sein technisches Paket vom Januar 2026 und weitere persönliche Texte. [Software](https://pyramiden-jelitto.de/downloads.html) und [Videos](https://pyramiden-jelitto.de/videos.html) führt er separat. |

Im [Nachruf bei ABORA TV](https://nuoflix.de/pyramiden-planeten-und-ein-freier-geist-nachruf-auf-dr-hans-jelitto-aboratv) erinnern sich Menschen aus seinem Umfeld an seine Freundlichkeit und Bescheidenheit. Im [Anhang C des BM2-Handbuchs](https://tore.tuhh.de/dspace-cris-server/api/core/bitstreams/8e9cf32e-4e0c-47f8-9975-8fb95816befa/content#page=33) liest man, wie genau er selbst festhielt, was andere geleistet hatten. Wir möchten, dass auch sein Name mit seiner Arbeit verbunden bleibt.

## Von seiner Zeichnung zu unserer Frage

In [P5, Ausgabe 2022, Abb. 23](https://pyramiden-jelitto.de/p5-manual-08-2022.pdf#page=107) legte Jelitto berechnete Bahnen für das Jahr 3088 über den Schnitt der Cheops-Pyramide. [Die Ausgabe von 2025](https://pyramiden-jelitto.de/downloads.html) geht auf weitere Rechenwege ein. Für seine Deutung der Absichten der Erbauer fehlt uns ein unabhängiger archäologischer Nachweis. Die [ägyptische Antikenverwaltung](https://egymonuments.gov.eg/archaeological-sites/giza-plateau/) beschreibt den Befund der königlichen Grabanlagen.

Die Fragen nach [Formen in Magellans Radarbildern](../giza.md), [möglichen Küsten](../water/) und einer Herkunft von der Venus haben **wir** gestellt. Wir schreiben sie Hans Jelitto nicht zu. Die numerische Übereinstimmung bei Erde und Venus liefert keinen Beleg für eine Besiedlung des Planeten.

## Hamburg

[![Der berechnete Abendhimmel über Hamburg mit Venus am Westhorizont](../../site/media/hamburg.svg)](../../site/media/hamburg.svg)

Auf [seiner Trauerkarte](https://pyramiden-jelitto.de/Karte%20vorne.jpg) steht eine Himmelskarte über seinem Namen. Dieser Gedanke hat uns berührt. Wir haben für VENUS eine eigene Karte berechnet. Das Datum übernehmen wir von der Karte und [seiner Website](https://pyramiden-jelitto.de/). Die Uhrzeit haben wir für die Darstellung gewählt. Sie ist keine Angabe zur Todeszeit.

- **19. März 2026, 19:30 MEZ** entspricht 18:30 UTC. Der gewählte Ort in Hamburg liegt bei 53,55° N und 10,00° O. Venus steht rechnerisch 5,0° über dem Westhorizont bei Azimut 272,8°, Jupiter 59,4° hoch bei 176,9°.
- **1.791 Sterne** aus dem Yale Bright Star Catalogue bis zur scheinbaren visuellen Helligkeit 5,7 mag über dem rechnerischen Horizont. PyEphem rechnet die J2000-Koordinaten auf die lokale Himmelskugel um. Eigenbewegung der Sterne, atmosphärische Brechung, Dämmerung, Lichtverschmutzung, Gebäude und Wetter sind ausgeklammert. Die Karte zeigt Positionen. Sie sagt nicht voraus, welche Sterne man mit bloßem Auge sehen konnte.
- **Blick nach oben.** Osten ist links, der Zenit in der Mitte. Der Abstand zur Mitte wächst linear mit dem Winkel zum Zenit. Die beiden inneren Ringe markieren 60° und 30° Höhe. Die Verbindungslinien sind eine eigene Auswahl zur Orientierung.

### Nachrechnen und neu erzeugen

Die Vergleiche und die Katalogprüfung laufen mit der Python-Standardbibliothek im Hauptverzeichnis des Projekts.

```sh
python3 tools/jelitto.py --check
python3 tools/jelitto_index.py --check
```

Der [Index](../../site/media/jelitto.json) entsteht aus den nummerierten Tabellenzeilen beider Leseführer. Nach Korrekturen aktualisiert ihn `python3 tools/jelitto_index.py`. Die Prüfung verlangt alle 173 Nummern genau einmal. Das Skript [check_site.py](../../tools/check_site.py) testet außerdem beide Sprachen, die Suche, die Bereichsauswahl und die angezeigten Abweichungen.

Für die Sternkarte die [Katalogdatei bsc5-short.json](https://raw.githubusercontent.com/brettonw/YaleBrightStarCatalog/abffb3b7223ae37e879b0a3ff5b49ad06aed5576/bsc5-short.json) herunterladen. [Das Skript](../../tools/jelitto_sky.py) prüft ihren SHA-256-Wert. Nur zum Neuberechnen braucht man [PyEphem](https://rhodesmill.org/pyephem/).

```sh
python3 -m pip install ephem==4.2
python3 tools/jelitto_sky.py bsc5-short.json
```

## Umfang und Quellen

Stand 29. Dezember 2026. Die beiden Leseführer und der Suchindex bearbeiten [Hans Jelittos Publikationsliste vom Januar 2026](https://pyramiden-jelitto.de/Publication-list%2BCV-Hans-Jelitto.pdf) mit eigener Gliederung, Kurzbeschreibungen, Links und Nachträgen. Grundlage und Bearbeitung stehen unter [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Die 173 Nummern umfassen auch Gemeinschaftsarbeiten, verschiedene Ausgaben und interne Vorträge. Die externen Besprechungen auf den Seiten 14 bis 16 zählen separat. Die Sammlung kann unveröffentlichte Arbeiten und spätere Änderungen nicht vollständig abbilden.

Die verlinkten Originale liegen bei ihren Anbietern. Manche Einträge sind nur bibliografisch belegt. Wir konnten nicht jeden Volltext einsehen oder jeden Mitschnitt abspielen. Die Rechte der einzelnen Veröffentlichungen bleiben bei den jeweiligen Rechteinhabern. Die bereits auf VENUS gezeigte P5-Abbildung hat einen eigenen [Bildnachweis](../../site/CREDITS.md). Für die Himmelskarte nutzten wir [Bretton Wades JSON-Aufbereitung des Yale Bright Star Catalogue](https://github.com/brettonw/YaleBrightStarCatalog/tree/abffb3b7223ae37e879b0a3ff5b49ad06aed5576) · [MIT-Lizenz](LICENSE-bsc5.txt).
