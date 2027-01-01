// Each item has a German and English label, then a shared URL or two localised URLs.
const repo = 'https://github.com/AlexanderR1991/VENUS'
const file = path => repo + '/blob/main/' + path
const paper = path => file('research/' + path)
const lab = lang => 'https://alexanderr1991.github.io/Vera/' + lang + '/open-source-forschung/archaeologie/'
const route = (de, en) => (suffix = '') => [de + suffix, en + suffix]
const atlas = route('index.html', 'en.html')
const plateau = route('plateau.html', 'plateau-en.html')
const hans = route('jelitto.html', 'jelitto-en.html')
const vera = route(lab('de'), lab('en'))

export const shelves = [
  {
    de: 'Venus im Radar', en: 'Venus in radar images', items: [
      ['Venusatlas mit allen Ebenen', 'Venus atlas with all layers', ...atlas('#radar')],
      ['3D-Radarlabor', '3D radar lab', 'radar-lab.html?lang=de', 'radar-lab.html?lang=en'],
      ['Gizeh von oben · 30 bis 300 m', 'Giza from above · 30 to 300 m', ...atlas('#massstab')],
      ['Blindtest · sieben Radarbilder', 'Blind test · seven radar images', ...atlas('#blindtest')],
      ['Die vier Seiten · Pyramidenfilter im Vergleich', 'Four faces · comparing pyramid filters', ...atlas('#licht')],
      ['Artemis A10 · bestes Paar', 'Artemis A10 · best pair', ...atlas('?punkt=pyramid%3AA10&pose=joint#radar')],
      ['Versuchsprotokoll · benachbarte helle Flächen', 'Experiment · adjacent bright faces', paper('sidelook/README.md')],
      ['Flächen und Nahtstellen der Suche', 'Search footprints and seams', paper('atlas/README.md')],
      ['Blindtest · Verfahren und Bilddaten', 'Blind test · method and images', paper('blind/README.md')],
      ['Höhenraster von Gizeh · Methode', 'Giza elevation grid · method', paper('earth/README.md')],
      ['Maxwell Montes · das Feld A3', 'Maxwell Montes · field A3', ...atlas('?bild=PIA00149#radar')],
      ['Alpha Regio · zwei Richtungen in B3', 'Alpha Regio · two directions in B3', ...atlas('?punkt=direction%3APIA00147-B3#radar')],
      ['Ovda Regio · der Nordrand', 'Ovda Regio · the northern edge', ...atlas('?bild=PIA00242#radar')],
      ['Beta Regio · der Knick in der hellen Spur', 'Beta Regio · the bend in the bright band', ...atlas('?bild=BETA-N&spur=1#radar')],
      ['Atla Regio · zwei kurze Querlinien', 'Atla Regio · two short crossbars', ...atlas('?kreuz=ATLA-2#kreuzungen')],
      ['Maat Mons · derselbe Ort aus zwei Richtungen', 'Maat Mons · one place from two directions', ...atlas('?kreuz=PIA00106#kreuzungen')],
      ['Tellus · die drei Ansichten von T13', 'Tellus · three views of T13', ...atlas('?punkt=pyramid%3AT13#radar')],
      ['Wie die Farben der Aufnahmen entstehen', 'How Vera rates each image', file('site/media/radar/ratings.json')],
      ['Wie viel der Venus haben wir gescannt?', 'How much of Venus have we scanned?', paper('scan-progress.md')],
      ['3D-Atlas mit eingebetteten Messdaten', '3D atlas with embedded measurements', 'VENUS-01.html']
    ]
  },
  {
    de: 'Hans Jelitto und die Planeten', en: 'Hans Jelitto and the planets', items: [
      ['Wie die Suche begann', 'How the search began', ...atlas('#aufbruch')],
      ['Das Wort „Venus“ im Schnitt der Cheops-Pyramide', 'The word “Venus” inside Khufu’s pyramid', ...atlas('#zuhause')],
      ['Jelittos zwei Sonnenpunkte im Grundriss', 'Jelitto’s two Sun positions in plan view', ...hans('#sonnenmodell')],
      ['1.246 Paare von Merkurstellungen nachrechnen', 'Reproduce the 1,246 pairs of Mercury positions', paper('silizium/README.md')],
      ['Für Hans Jelitto', 'In memory of Hans Jelitto', ...hans()],
      ['Sternkarte über Hamburg am 19. März 2026', 'The sky over Hamburg on 19 March 2026', 'media/hamburg.svg'],
      ['Jelittos Werkverzeichnis durchsuchen', 'Search Jelitto’s catalogue', ...hans('#werk')],
      ['Pyramiden, Planeten und Programme', 'Pyramids, planets and software', paper('jelitto/jelitto-pyramiden.md')],
      ['Physik, Mathematik und Technik', 'Physics, mathematics and engineering', paper('jelitto/jelitto-physik.md')],
      ['Wie nahe kommt Chephren der Venus?', 'How close is Khafre to Venus?', ...hans('#probe')],
      ['Sonne, Venus und Merkur nachrechnen', 'Check the Sun, Venus and Mercury calculations', paper('jelitto/rechnung.md')],
      ['Erde, Venus und Merkur im Volumenvergleich', 'Earth, Venus and Mercury by volume', ...plateau('#planeten')]
    ]
  },
  {
    de: 'Gizeh und der Nil in 3D', en: 'Giza and the Nile in 3D', items: [
      ['Gizeh erkunden · interaktive Karte', 'Explore Giza · interactive map', 'https://alexanderr1991.github.io/GIZA/', 'https://alexanderr1991.github.io/GIZA/en.html'],
      ['Wo wäre die dritte Pyramide?', 'Where would the third pyramid be?', ...atlas('#versuche')],
      ['Die drei Pyramiden auf dem Plateau', 'The three pyramids on the plateau', ...plateau('#gizeh')],
      ['Mykerinos an der Verbindungslinie spiegeln', 'Reflect Menkaure across the line', ...plateau('#gizeh/spiegel')],
      ['Nildelta und historische Wasserwege', 'The Nile Delta and ancient waterways', ...plateau('#nil')],
      ['Zawyet el-Aryan · die Granitwanne öffnen', 'Zawyet el-Aryan · open the granite vat', ...plateau('#zawyet/vessel')],
      ['Cheops · über der Königskammer', 'Khufu · above the King’s Chamber', ...plateau('#cheops/king')],
      ['Was bleibt, wenn die Spitze fehlt?', 'How much remains without the tip?', ...plateau('#form')],
      ['Neigung, Kreiszahl π und Goldener Schnitt', 'Slope, pi and the golden ratio', paper('plateau/form.md')],
      ['Fraktale und wiederkehrende Formen', 'Fractals and recurring shapes', paper('plateau/form.md#wiederholung')],
      ['Gizeh im Höhenraster der Erde', 'Giza in Earth’s elevation grid', ...plateau('#terra')],
      ['Sterne und Schachtwinkel in Gizeh', 'Stars and shaft angles at Giza', ...vera('#sternprobe')],
      ['The Human Computer · Tempel und Mikrochips', 'The Human Computer · temples and microchips', ...atlas('#human-computer')],
      ['Beweislage · Abusir und Gizeh', 'Evidence · Abusir and Giza', 'human-computer.html', 'human-computer-en.html'],
      ['Silizium, Rosette und Voyager', 'Silicon, Rosetta and Voyager', ...atlas('#silizium')],
      ['Nechebus Inschrift und die Opferformel', 'Nekhebu’s inscription and offering formula', ...atlas('#inschrift')],
      ['Maßstäbe, Quellen und Lücken der Modelle', 'Model scales, sources and limitations', paper('plateau/README.md')]
    ]
  },
  {
    de: 'Linien, Abstände und Gegenblicke', en: 'Lines, spacing and opposite views', items: [
      ['Maxwell Montes · die Markierung in A3 prüfen', 'Maxwell Montes · inspect the A3 mark', ...atlas('#ausblick')],
      ['Erster Versuch mit verschobenen Bildern', 'The first test with shifted images', paper('README.md')],
      ['Was zeigen die Nachbarfelder im Westen und Osten?', 'What do the fields to the west and east show?', paper('east-west/README.md')],
      ['Maxwell Montes · drei Ausschnitte im Vergleich', 'Maxwell Montes · three crops compared', paper('maxwell-scale/README.md')],
      ['Die drei Vorlagen in 28 Radarstreifen', 'Three templates across 28 radar strips', paper('motifs/README.md')],
      ['Querlinien bei Alpha Regio und Maxwell Montes', 'Crossbars in Alpha Regio and Maxwell Montes', paper('motifs/linien.md')],
      ['Wie der Detektor gerade Linien erkennt', 'How the detector identifies straight lines', paper('lines/README.md')],
      ['Kreuzungen in 20 Radarfenstern', 'Crossings in 20 radar windows', paper('crossings/README.md')],
      ['Beta Regio · die Vorhersage bei 113°', 'Beta Regio · the 113° prediction', paper('beta/README.md')],
      ['Beta Regio · welche Lücken übersieht das Modell?', 'Beta Regio · which gaps does the model miss?', paper('beta/detector.md')],
      ['Arecibo · fünf Radarkarten von der Erde aus', 'Arecibo · five radar maps made from Earth', paper('arecibo/README.md')]
    ]
  },
  {
    de: 'Pyramidenformen und Gitter', en: 'Pyramid shapes and grids', items: [
      ['Die erste Suche in Radar und Höhenmodell', 'The first radar and elevation search', paper('pyramids.md')],
      ['Niobe Planitia · der schwarze Strich', 'Niobe Planitia · the black streak', paper('pyramids.md#der-schwarze-strich-in-niobe-planitia')],
      ['Wie oft findet der Filter eingesetzte Pyramiden?', 'How often does the filter find injected pyramids?', paper('pyramids.md#wie-empfindlich-ist-die-suche')],
      ['Gizeh 01 · das dritte Quadrat vorhersagen', 'Giza 01 · predict the third square', paper('giza.md')],
      ['Gizeh 02 · wo endet eine Kante?', 'Giza 02 · where does an edge end?', paper('giza-edges/README.md')],
      ['Gizeh 03 · die Nordprobe', 'Giza 03 · the north alignment test', paper('compass/README.md')],
      ['Gizeh 04 · drei Fenster bei Beta Regio', 'Giza 04 · three windows near Beta Regio', paper('beta/giza.md')],
      ['Lada Terra · Konturen, Flächen und Gitter', 'Lada Terra · outlines, faces and grids', paper('layers/README.md')],
      ['Suchregister · Fortschritt und Aufgaben', 'Survey register · progress and jobs', paper('survey/README.md')],
      ['Tellus Nord · Muster und Gegenproben', 'Tellus North · patterns and controls', paper('structure/README.md')],
      ['Tellus und Artemis · die Gegenprobe für T13', 'Tellus and Artemis · checking T13', paper('paired/README.md')]
    ]
  },
  {
    de: 'Wasser, Küsten und Sonne', en: 'Water, coastlines and the Sun', items: [
      ['Eine Venus mit Wasser modellieren', 'Model a Venus with water', ...atlas('#wasser')],
      ['War die Venus einst bewohnbar?', 'Was Venus once habitable?', ...atlas('#hypothese')],
      ['Wo wäre die Küste?', 'Where would the coast be?', ...atlas('#meere')],
      ['Wie sich die Sonne verändert', 'How the Sun changes over time', ...atlas('#sonne')],
      ['Küsten und Inland in 389 Radarfeldern', 'Coast and inland across 389 radar fields', paper('water/README.md')],
      ['Dunkle Streifen und unterbrochene Bögen', 'Dark bands and broken arcs', ...atlas('?punkt=coast%3A3-3-2-2#radar')],
      ['Zwei Vorlagen im Gegenblick prüfen', 'Check two templates in the opposite view', paper('water/recheck.md')],
      ['Messwerte zu drei Wasserständen', 'Measurements at three water levels', paper('water/survey.json')]
    ]
  },
  {
    de: 'Prüfpläne und Messdaten', en: 'Test plans and measurements', items: [
      ['Welche Schlüsse erlaubt ein Radarbild?', 'What can a radar image tell us?', file('docs/pruefung.md')],
      ['Prüfplan für die erste Mustersuche', 'Plan for the first pattern search', file('docs/search-plan.md')],
      ['Prüfplan für unabhängige Nachbarfelder', 'Plan for testing separate nearby fields', file('docs/holdout.md')],
      ['Prüfplan für die Gizeh-Geometrie', 'Plan for the Giza geometry test', file('docs/giza-plan.md')],
      ['Magellan · Kartenquellen und Prüfsummen', 'Magellan · map sources and checksums', file('atlas/sources.json')],
      ['Lage der ersten sieben Radarfenster', 'Locations of the first seven radar windows', file('atlas/registered.json')],
      ['Erste Mustersuche · Messwerte als CSV', 'First pattern search · measurements as CSV', paper('results.csv')],
      ['Gizeh · Messwerte der Dreiergruppen', 'Giza · triplet measurements', paper('giza.json')],
      ['Pyramiden und Gitter · Messwerte des ersten Laufs', 'Pyramids and grids · first survey measurements', paper('layers/run.json')],
      ['Tellus · Messwerte aus beiden Blickrichtungen', 'Tellus · measurements from both directions', paper('paired/tellus-run.json')],
      ['Artemis · Messwerte aus beiden Blickrichtungen', 'Artemis · measurements from both directions', paper('paired/artemis-run.json')],
      ['Scanfortschritt · Flächen und Messprotokolle', 'Scan progress · areas and survey records', file('site/media/radar/scan-progress.json')]
    ]
  },
  {
    de: 'Mitforschen, Code und Quellen', en: 'Contribute, code and sources', items: [
      ['Eine Beobachtung oder Gegenprobe beitragen', 'Contribute an observation or independent check', ...atlas('#ausblick')],
      ['Eigene Radaraufnahmen auswerten', 'Analyse your own radar images', paper('pyramids.md#eigene-szenen')],
      ['VENUS · das vollständige Projekt', 'VENUS · the complete project', repo],
      ['Suchverfahren und Werkzeuge in Python', 'Search methods and Python tools', repo + '/tree/main/tools'],
      ['Scanner für eigene Karten und Höhenraster', 'Scanner for your own maps and elevation grids', file('tools/pyramid_scan.py')],
      ['Tests und Vergleichsdaten', 'Tests and reference data', repo + '/tree/main/tests'],
      ['Prüfläufe und Ergebnisse auf GitHub', 'Test runs and results on GitHub', repo + '/actions'],
      ['GIZA · Rekonstruktion des Plateaus', 'GIZA · reconstructing the plateau', 'https://github.com/AlexanderR1991/GIZA'],
      ['TERRA · der Formtest auf der Erde', 'TERRA · testing shapes on Earth', 'https://github.com/AlexanderR1991/TERRA/blob/main/research/gizeh-01.md'],
      ['Venus als Blender-Modell herunterladen', 'Download the Venus model for Blender', 'https://raw.githubusercontent.com/AlexanderR1991/VENUS/main/models/VENUS-01.blend'],
      ['NASA und JPL · die ersten Bildberichte', 'NASA and JPL · original image reports', file('atlas/locations.json')],
      ['Bildnachweise und Lizenzen', 'Image credits and licences', file('site/CREDITS.md')]
    ]
  }
]
