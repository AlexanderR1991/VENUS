/* Measurements and review notes. Only the focused record creates DOM nodes. */
function researchRecords(data, lang, images, hydro, gallery) {
  "use strict";
  const t = (de, en) => lang === "de" ? de : en;
  const fmt = new Intl.NumberFormat(lang, {maximumFractionDigits: 5}).format;
  const repo = "https://github.com/AlexanderR1991/VENUS/blob/main/research/";
  const regions = new Map((images || []).map(r => [r.id, r["name_" + lang]]));
  const result = [];

  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function stats(...items) {
    const box = node("div", "", "stats");
    for (const [value, label] of items) {
      const col = node("div");
      col.append(node("strong", value), label);
      box.append(col);
    }
    return box;
  }
  function links(...items) {
    const box = node("div", "", "radar-links");
    for (const [path, title] of items) {
      const a = node("a", title + " ↗");
      a.href = repo + path;
      box.append(a);
    }
    return box;
  }
  function add(kind, {id, lat, lon}, name, keywords, draw) {
    result.push({kind, id, lat, lon, name, keywords, render(container, gel) {
      container.replaceChildren();
      draw(container, Number(gel));
    }});
  }

  const comparisons = {
    sidelook:t("Helle Nachbarflächen", "Adjacent bright faces"),
    direction:t("Richtungspaar", "Direction pair"),
    arc:t("Bogen", "Arc"),
    dark:t("Dunkles Zentrum", "Dark centre"),
    junction:t("Linienwinkel", "Line junction")
  };
  const contrast = new Intl.NumberFormat(lang, {maximumFractionDigits: 6}).format;
  function describeComparison(box, row) {
    const left = row.look === "Left";
    const source = left ? t("Linksblick", "left look") : t("Rechtsblick", "right look");
    if (row.family === "direction") {
      const shift = row.angles.map((a, i) => fmt(row.km[i])+" km "+t("bei ", "at ")+fmt(a)+"°").join(t(" und ", " and "));
      box.append(node("p", t("Im "+source+" wiederholt sich das Helligkeitsmuster bei zwei Verschiebungen von "+shift+". Die Winkel zählen ab Nord.",
        "In the "+source+", the brightness pattern repeats after shifts of "+shift+". Angles run from north.")));
      box.append(node("p", t("Die Zahlen zeigen, in wie vielen der neun überlappenden Ausschnitte beide Richtungen passen. ",
        "The counts show how many of nine overlapping crops match both directions. ")+
        (row.opposite == null ? t("Für dieses Feld fehlt ein auswertbarer Gegenblick.", "No usable opposite look is available for this field.") :
          t("Der Gegenblick prüft dieselben Verschiebungen.", "The opposite look tests the same shifts."))));
      box.append(node("p", t("Markiert ist die Feldmitte. Aus dem Muster lässt sich kein einzelnes Objekt lokalisieren.",
        "The pin marks the field centre. The pattern cannot locate an individual object."), "quiet"));
      if (row.neighbours) {
        box.append(node("p", t("In "+row.neighbours+" weiteren Feldern dieses Bildes passen dieselben Verschiebungen in höchstens "+row.neighbourMax+" von 9 Ausschnitten.",
          "Across "+row.neighbours+" other fields in this image, the same shifts match at most "+row.neighbourMax+" of 9 crops.")));
      }
    } else if (row.family === "sidelook") {
      box.append(node("p", t("Im "+source+" prüft eine "+fmt(row.side)+" km breite quadratische Schablone zwei benachbarte helle Flächen. Der Test verlangt mindestens 0,65 für die Form und 0,75 für die inneren Kanten. Deren Wert liegt bei "+fmt(row.seams)+".",
        "A "+fmt(row.side)+" km square template tests two adjacent bright faces in the "+source+". The test requires at least 0.65 for shape and 0.75 for internal edges. The edge score is "+fmt(row.seams)+".")));
      box.append(node("p", t("Die Markierung zeigt die Schablonenmitte. Die Helligkeitsverteilung belegt keine räumliche Form.",
        "The pin marks the template centre. Brightness alone cannot establish a three-dimensional shape."), "quiet"));
    } else {
      const size = fmt(row.radius)+" km";
      box.append(node("p", t("Suchradius "+size+". Im "+source+" lag der höchste Wert an "+row.controls+
        " versetzten Kontrollpunkten bei "+contrast(row.controlMax)+". Der Gegenblick prüft die ursprüngliche Position mit derselben Schablone.",
        "Search radius "+size+". In the "+source+", the highest score across "+row.controls+
        " shifted controls was "+contrast(row.controlMax)+". The opposite look tests the same template at the original position.")));
      box.append(node("p", t("Für die Auswahl zählt der niedrigere der beiden Werte. Er ist hier für dieses Muster am höchsten. Der Punkt markiert die Mitte des Tests. Das Maximum belegt kein Objekt.",
        "We ranked pairs by the lower of their two scores. This pair ranks first for this pattern. The pin marks the test centre. A maximum does not establish an object."), "quiet"));
    }
  }
  for (const row of data.finding || []) {
    const {window:id, family, look, primary, opposite, status, followUp} = row;
    const test = comparisons[family] || (family === "row" ? t("Viererreihe", "Row of four") :
      family === "grid" ? t("Gitter", "Grid") : t("Pyramidenform", "Pyramid shape"));
    const area = id === "PIA00147-B3-external" ? "Alpha Regio" :
      id === "PIA00149" ? "Maxwell Montes" :
      /^A\d/.test(id) ? "Artemis "+id : /^TN?\d/.test(id) ? "Tellus "+id : id;
    const place = row.field ? area+" · "+row.field : area;
    const verdict = status === "reference" ? t("Referenzfeld", "Reference field") :
      status === "comparison" ? t("Vergleich der Richtungspaare", "Direction pair comparison") :
      status === "exploratory" ? t("Explorativer Vergleich", "Exploratory comparison") :
      status === "both" ? t("Beide Blicke bestehen den Test", "Both looks pass the test") :
      status === "missing" ? t("Gegenblick fehlt", "Opposite look unavailable") :
      t("Gegenprobe nicht bestanden", "Opposite look fails the test");
    add("finding", row, place+" · "+test, id+" "+verdict+highlandTerms(id), box => {
      const score = family === "direction" ? n => fmt(n)+" / 9" : contrast;
      const values = [score(primary), opposite == null ? "—" : score(opposite)];
      if (look === "Right") values.reverse();
      box.append(stats([values[0], t("Linksblick", "Left look")], [values[1], t("Rechtsblick", "Right look")]));
      const refs = [[row.source.slice("research/".length), t("Messwerte", "Measurements")+" · "+id]];
      if (comparisons[family]) {
        describeComparison(box, row);
        box.append(links(...refs, ["review/README.md", t("Messverfahren", "Methods")]));
        if (row.source.endsWith("legacy-3361b4008074b2fa.json") &&
            ["A27-direction-B3", "LADA-7-dark"].includes(row.id)) {
          const image = node("img"), link = node("a");
          image.src = link.href = "media/radar/field-comparison.svg";
          image.alt = t("Beide Blicke auf A27 oben und Lada 7 unten. Zum Vergrößern öffnen.",
            "Both looks at A27 above and Lada 7 below. Open to enlarge. Labels in German.");
          image.style.width = "100%";
          link.append(image);
          box.append(link);
        }
        if (isHighland153(id)) highlandProfile(box, id);
        if (isPolar298(id)) polarProfile(box, id);
        if (isRidge151(id)) ridgeProfile(box, id);
        return;
      }
      const scale = fmt(row.side)+" km";
      const limit = fmt(row.threshold);
      if (family === "row") {
        box.append(node("p", t("Die Markierung zeigt den ersten von vier Bildausschnitten. Der Abstand von "+scale+
          " ist vorgegeben. Gezeigt wird die niedrigste der sechs Korrelationen. Der Test verlangt mindestens "+limit+" und prüft auch Kontrast und Zwischenräume.",
          "The marker shows the first of four patches at a preset spacing of "+scale+
          ". The values are the lowest of six correlations. The test requires at least "+limit+" and checks contrast and gaps.")));
      } else {
        const method = row.refined ? t("Feinsuche", "Refined search") : t("Standardsuche", "Standard search");
        box.append(node("p", method+t(" mit einer "+scale+" breiten Schablone. Die Schwelle liegt bei "+limit+
          ". Für die Gegenprobe bleiben Lage und Ausrichtung fest.",
          " with a "+scale+" template. The threshold is "+limit+
          ". The opposite test keeps position and orientation fixed.")));
      }
      const note = {
        no_data:t("Auch im Stereobild fehlen hier Radardaten.", "Stereo data are missing here too."),
        stereo_below_threshold:t("Das zusätzliche Stereobild bleibt unter der Schwelle.", "The additional stereo look falls below threshold.")
      }[followUp?.result];
      if (note) box.append(node("p", note));
      box.append(node("p", t("Die Werte messen Bildähnlichkeit. Sie belegen kein Bauwerk.",
        "The scores measure visual similarity. They do not establish a built structure."), "quiet"));
      if (followUp) refs.push([followUp.evidence.slice("research/".length), t("Nachprüfung", "Follow-up")]);
      refs.push(["survey/README.md", t("Auswahlregeln", "Selection rules")]);
      box.append(links(...refs));
      if (isNorthernStrip(id)) northernProfile(box, id);
      if (isHighland153(id)) highlandProfile(box, id);
      if (isPolar298(id)) polarProfile(box, id);
      if (isRidge151(id)) ridgeProfile(box, id);
      if (row.id === "V166-287-pyramid") {
        dryTemplate(box);
        dryProfile(box,id);
      }
      if (row.id === "V161-235-pyramid" || row.id === "V161-237-pyramid") {
        if (id === "V161-235") {
          highlandPair(box, "235-Right-refine0", [59.82,100.5,30.525,40.437],
            t("Wo treffen sich die Rippen?", "Where do the ridges meet?"),
            t("Oben links kreuzen sich zwei Rippenscharen. Fünf von 81 feinen Varianten erreichen rechts die Schwelle. Am selben Ort erreicht der Linksblick 0,04177, das Stereomosaik 0,18411.",
              "Two ridge sets cross near the upper left. Five of 81 local trials reach the threshold in the right look. The fixed left score is 0.04177 and stereo scores 0.18411."));
        } else {
          highlandPair(box, "237-Right-standard0", [150.5,260.5,20,28.255],
            t("Am Kartenpunkt", "At the pin"),
            t("Nahe dem unteren Rand trifft eine helle Linie auf eine schräge Flanke. Der Formwert fällt im Gegenblick von 0,70 auf 0,10.",
              "A bright line meets an oblique slope near the bottom edge. The score drops from 0.70 to 0.10 in the opposite look."));
          highlandPair(box, "237-Right-refine0", [150.42,234.5,21.275,35.283],
            t("Zweiter Treffer im selben Fenster", "Second hit in the same window"),
            t("Rund 23 km weiter östlich erreicht die Feinsuche 0,65517. Dort ergibt der Gegenblick ebenfalls 0,10. Die Karte zeigt pro Fenster nur die stärkste Meldung dieser Art.",
              "About 23 km farther east the refined search scores 0.65517. The opposite score there is also 0.10. The map shows only the strongest result of this type per window."));
        }
        box.append(links(["survey/B161-232-controls.json", t("Alle Messstellen", "All locations")],
          ["survey/B161-232/fixed-stereo.json", t("Stereotest an fünf Stellen", "Stereo checks at five locations")],
          ["survey/B161-232.md", t("Bericht zum Hochland", "Highland report (German)")]));
      }
    });
    const finding = result[result.length-1];
    finding.headline = place;
    finding.verdict = verdict;
    finding.numberedLabel = n => t("Befund ", "Finding ")+n+" / "+data.finding.length+" · "+test;
  }

  function addTemplate(row, kind) {
    const {id, look, score, opposite, side, source} = row;
    const north = id.startsWith("LN");
    const tellusNorth = id.startsWith("TN");
    const survey = /^V\d{3}-\d{3}/.test(id);
    const archived = kind === "archive";
    const band = /^(N20|S25|N50|S45)-/.exec(id)?.[1];
    const area = band ? band.slice(1) + "° " + (band[0] === "N" ? t("Nord","North") : t("Süd","South")) :
      id.startsWith("N10-") ? t("10,5° Nord", "10.5° North") :
      id.startsWith("EQ-") ? t("Äquator", "Equator") :
      survey ? t("Suchraster", "Survey grid") : tellusNorth ? t("Tellus Nord", "Tellus North") :
      north ? t("Lada Nord", "Lada North") :
      id.startsWith("LADA-") ? "Lada Terra" :
      /^T\d/.test(id) ? "Tellus" : /^A\d/.test(id) ? "Artemis" :
      regions.get(id) || regions.get(id.split("-")[0]) || "FMAP";
    const method = north ? "lada-north" : band ? "transects/four-strips" : archived ? "transects/two-strips" :
      survey ? "survey" : tellusNorth ? "structure" : source.startsWith("research/paired/") ? "paired" : "layers";
    const hit = score >= 0.65;
    const record = {
      kind, id, name:area+" · "+id, lat:row.lat, lon:row.lon,
      keywords:t("Pyramidensuche Schablone ", "Pyramid search template ") + (hit ? t("Schwelle", "threshold") : "") +
        highlandTerms(id),
      mode:"single",
      setMode(mode) {
        this.mode = mode==="joint" && row.pair ? "joint" : "single";
        const selected = this.mode==="joint" ? row.pair : row;
        this.lat=selected.lat; this.lon=selected.lon;
      },
      render(box) {
        box.replaceChildren();
        if (archived) box.append(node("p", t(
          "Frühere Messreihe. Die heutige Sichtprüfung steht aus. Diese Werte zählen separat, ohne Farbwertung oder Flächenzuwachs.",
          "Earlier survey awaiting visual review under the current rules. These records have no priority colour and add no area."), "quiet"));
        const joint = this.mode==="joint", pair=row.pair;
        const left = t("Linksblick", "Left look"), right = t("Rechtsblick", "Right look");
        const values = [fmt(score), opposite == null ? "—" : fmt(opposite)];
        if (look === "Right") values.reverse();
        if (pair) {
          const menu=node("div","","pair-select");
          for (const [mode,title] of [["single",t("Einzelbild","Single look")],["joint",t("Bestes Paar","Best pair")]]) {
            const button=node("button",title);
            button.type="button"; button.dataset.pose=mode;
            button.setAttribute("aria-pressed",String(mode===this.mode));
            button.onclick=()=>this.switchPose(mode);
            menu.append(button);
          }
          box.append(menu);
          if (joint) values.splice(0,2,fmt(pair.left),fmt(pair.right));
        }
        if (kind === "pyramid" && id === "PIA00149") {
          box.append(node("strong", t("B3 · Messstelle der Pyramidensuche", "B3 · Pyramid search location")),
            node("p", t("Das kleine dunkle Dreieck liegt in A3. Der folgende Formwert gehört zu einer anderen Stelle weiter südlich in B3.",
              "The small dark triangle is in A3. The shape score below belongs to another location farther south in B3.")));
          const link = node("a"), image = node("img");
          image.src = link.href = "media/maxwell-montes.png";
          image.alt = t("Maxwell Montes im Linksblick, Norden oben", "Maxwell Montes in the left look, north up");
          image.style.aspectRatio = "2 / 1";
          link.append(image);
          box.append(link);
          // research/layers/run.json · pixel centres start at 0. SVG uses pixel edges.
          const k = 600 / 1536;
          sampleOverlay(box, link, t("A3 und B3 vergleichen", "Compare A3 and B3"), [
            [960*k, 192*k, 384*k, 0, true], [883*k, 695*k, side/.075*k, row.deg]
          ]);
          box.append(node("p", t("Weiß gestrichelt ist das Feld A3. Das kleine türkise Quadrat zeigt die Schablone in B3.",
            "The white dashed outline marks field A3. The small teal square shows the template in B3."), "quiet"));
        }
        box.append(stats([values[0], left], [values[1], right]));
        if (pair) box.append(positionChart(row,pair,joint,lang));
        if (joint) {
          box.append(node("p",t("Hier ist der schwächere der beiden Werte im ganzen Fenster am höchsten. ",
            "Here the lower of the two scores is the highest in this window. ")+
            fmt(pair.score)+(pair.score<.65?t(" liegt unter 0,65."," is below 0.65."):t(" erreicht die Schwelle."," meets the threshold."))));
          box.append(node("p",t("Gleicher Ort, gleiche Schablone in beiden Blicken · ","Same position and template in both looks · ")+
            fmt(pair.side)+" km · "+fmt(pair.deg)+t("° ab Bildwaagerechter. Formwerte sind keine Wahrscheinlichkeiten.",
            "° from image horizontal. Shape scores are not probabilities."),"quiet"));
        } else {
        box.append(node("p", t("Die quadratische Schablone hat eine Seitenlänge von ", "The square template has a side length of ") + fmt(side) + " km. " +
          (hit ? t("Der Formwert erreicht die Schwelle von 0,65.", "The shape score reaches the 0.65 threshold.") :
            t("Der höchste Formwert der Standardsuche bleibt unter 0,65.", "The highest standard search score is below 0.65."))));
        if (opposite == null) {
          box.append(node("p", t("Für den Gegenblick liegt hier kein Messwert vor.", "No score is available for the opposite look here."), "quiet"));
        } else if (hit && opposite < 0.65) {
          const note = id === "T13" ? t("Im Stereomosaik fehlen Daten am Rand der Schablone.",
            "The stereo mosaic has gaps at the template edge.") :
            id.startsWith("LN04-") ? t("Auch an 25 leicht versetzten Positionen erreicht der Gegenblick die Schwelle kein einziges Mal.",
              "The opposite look also misses the threshold at all 25 nearby test positions.") : "";
          box.append(node("p", t("Der Gegenblick bestätigt die Form nicht. ",
            "The opposite look does not confirm the shape. ") + note, "quiet"));
        }
        if (id === "TN02") {
          box.append(node("p", t("Die dritte Ansicht im Stereomosaik erreicht hier 0,10345. Alle 25 getesteten Positionen bleiben unter der Schwelle.",
            "The stereo mosaic scores 0.10345 here. All 25 tested positions remain below the threshold."), "quiet"));
        }
        if (row.stereo) {
          const s = row.stereo;
          const here = s.central == null
            ? t("Im Stereomosaik fehlen hier Daten.", "Stereo mosaic data are incomplete here.")
            : t("Das Stereomosaik ergibt an derselben Stelle ", "At the same position the stereo mosaic scores ") + fmt(s.central) + ".";
          const nearby = s.tested ? t(" Höchster Wert in ", " Highest score across ") + s.tested +
            t(" Lagen einschließlich der Mitte bei bis zu 150 m Versatz je Achse · ",
              " positions up to 150 m along each axis, including the centre when available · ") + fmt(s.maximum) + "." : "";
          box.append(node("p", here + nearby, "quiet"));
          if (id === "V078-211") {
            const a = node("a"), image = node("img");
            a.href = image.src = "media/radar/V078-211.svg";
            image.alt = t("Links und Stereo in zwei Maßstäben. Orange markiert die Schablone. Keine der 25 Lagen je Bild erreicht 0,65. Zum Vergrößern öffnen.",
              "Left and stereo views at two scales. The orange square is the template. None of the 25 positions in either view reaches 0.65. Open to enlarge (German labels).");
            image.width = 1000;
            image.height = 1344;
            a.append(image);
            box.append(a, links(["survey/B078-208.md", t("Bericht zu den acht Fenstern", "Survey report (German)")]));
          }
          if (id === "V078-216" || id === "V078-219") {
            const a = node("a"), image = node("img");
            a.href = image.src = "media/radar/B078-216.png";
            image.alt = t("Zwei Orte im Linksblick. Links die Schablone in V078-216, rechts die hellen Bänder im Feld V078-219 B2. Zum Vergrößern öffnen.",
              "Two left-look locations. Template in V078-216 on the left, bright bands in V078-219 B2 on the right. Open to enlarge (German labels).");
            image.width = 1416;
            image.height = 810;
            a.append(image);
            box.append(node("p", t("Die Bildtafel vergleicht zwei Orte. Links siehst du die Formprüfung in V078-216, rechts den Richtungstest in V078-219 B2.",
              "The panel compares two sites. The shape test in V078-216 is on the left and the directional test in V078-219 B2 on the right.")), a);
          }
          if (id === "V078-222") {
            box.append(node("p", t("In einem eigenen Richtungstest änderten wir den zweiten Winkel um 3°. Feld B1 blieb bei 9 von 9 Ausschnitten, B3 fiel auf 0 von 9. Die Ausschnitte überlappen sich.",
              "In a separate direction test we changed the second angle by 3°. B1 stayed at 9 of 9 crops, B3 fell to 0 of 9. The crops overlap.")));
          }
          if (["V078-216", "V078-219", "V078-222"].includes(id)) {
            box.append(links(["survey/B078-216.md", t("Bericht zu den acht Fenstern", "Survey report (German)")],
              ["survey/B078-216-transfer.json", t("Richtungsvergleiche", "Direction comparisons")]));
          }
          box.append(links([s.source, t("Stereomessung", "Stereo measurements")]));
        }
        if (id.startsWith("LN04-")) {
          const a = node("a"), image = node("img");
          a.href = image.src = "media/radar/LN04.png";
          image.alt = t("Lada Nord · Die drei Radarvergleiche L, R1 und R2 von oben nach unten. Mitte mit Schablone.",
            "Lada North · L, R1 and R2 from top to bottom. Centre column with template.");
          a.append(image);
          box.append(a);
        }
        if (id === "T13") {
          const a = node("a"), image = node("img");
          a.href = image.src = "media/radar/T13.svg";
          image.alt = t("T13 · Drei Radaransichten mit und ohne Schablone. Zum Vergrößern öffnen.",
            "T13 · Three radar views with and without the template. Open to enlarge (German labels).");
          image.width = 1180;
          image.height = 1016;
          a.append(image);
          box.append(a);
        }
        }
        if (id === "N20-03" || (id === "S45-09" && joint)) {
          const note = id === "N20-03"
            ? t("Nur eine von 25 Positionen erreicht im Linksblick 0,65. Im Stereomosaik fehlen für alle 25 vollständige Daten. Die Form bleibt unbestätigt.",
                "Only one of 25 positions reaches 0.65 in the left look. All 25 lack complete stereo coverage. The shape remains unconfirmed.")
            : t("An 25 leicht versetzten Positionen erreicht das Paar höchstens 0,40. An 16 Vergleichsstellen im Umfeld liegt das Maximum bei 0,10.",
                "Across 25 nearby positions the pair scores at most 0.40. The maximum at 16 surrounding control positions is 0.10.");
          box.append(node("p", note, "quiet"));
          const a = node("a"), image = node("img");
          a.href = image.src = "media/radar/N20-03-S45-09.png";
          image.alt = t("Oben N20-03 zweimal im Linksblick, unten S45-09 von links und rechts. Zum Vergrößern öffnen.",
            "Top row shows the same left look at N20-03 twice. Below are both views of S45-09. Open to enlarge (German labels).");
          image.width = 1140;
          image.height = 1150;
          a.append(image);
          box.append(a);
        }
        if (isNorthernStrip(id)) northernProfile(box, id);
        if (isHighland153(id)) highlandProfile(box, id);
        if (isPolar298(id)) polarProfile(box, id);
        if (isRidge151(id)) ridgeProfile(box, id);
        if (/^V166-28[0-7]$/.test(id)) {
          if (id === "V166-287") dryTemplate(box);
          dryProfile(box,id);
        }
        if (id === "V137-041") {
          const panel = node("div", "", "control-template");
          const link = southernImage("041", 600, 300, t(
            "Links ein 22,5 km breites Radarbild mit schrägen Rippen. Rechts die 4,5 km breite Mitte derselben Aufnahme.",
            "A 22.5 km radar view of oblique ridges on the left. The right panel enlarges 4.5 km of the same image."), "B137-040");
          panel.append(node("strong", t("Wie stabil ist das Quadrat?", "How stable is the square?")),
            node("p", t("Nur eine von 81 Varianten erreicht 0,65. Für eine Meldung braucht die Feinsuche drei Varianten an mindestens zwei Mittelpunkten. Der höchste Wert liegt bei 0,65344.",
              "Only one of 81 trials reaches 0.65. The refined search requires three trials at two or more centres. The highest score is 0.65344.")), link);
          sampleOverlay(panel, link, t("Schablone zeigen", "Show template"),
            [[150.08,150.92,23,16.682],[450.4,149.6,115,16.682]]);
          panel.append(node("p", t("Rechts siehst du dieselbe Stelle fünffach vergrößert. Die Schablone hat 1,725 km Seitenlänge. Die hellen Rippen laufen weiter. Gegenblick und Stereodaten fehlen.",
            "The right panel shows the same spot at 5× magnification. The template is 1.725 km wide. Bright ridges continue beyond it. Opposite and stereo coverage are missing."), "quiet"),
            links(["survey/B137-040-scale.json", t("Alle 81 Varianten", "All 81 trials")],
              ["survey/B137-040.md", t("Bericht zur Formprüfung", "Shape report (German)")]));
          box.append(panel);
        }
        if (id === "V161-232" && joint) {
          highlandPair(box, "232-Right-joint", [24.5,202.5,23,58.588],
            t("Das stärkste Paar der Standardsuche", "Strongest pair in the standard search"),
            t("Nahe dem linken Rand ziehen schmale Rippen durch das Quadrat. Rechts ergibt sich 0,50518 und links 0,49124. Beide Werte liegen unter 0,65.",
              "Near the left edge, narrow ridges cross the square. The right look scores 0.50518 and the left 0.49124. Both values are below 0.65."));
          const field = southernImage("B1", 768, 384, t(
            "Richtungsfeld B1 im Linksblick und Rechtsblick. Eine Helligkeitsstufe durchquert das rechte Bild.",
            "B1 in the left and right looks. A brightness step crosses the right image."), "B161-232");
          box.append(node("strong", t("Wie viel hängt am Bildausschnitt?", "How much depends on the crop?")),
            node("p", t("Eine eigene Prüfung im 28,8 km breiten Feld B1 vergleicht zwei Richtungen. Links und rechts passen beide in neun von neun Ausschnitten. Die senkrechte Helligkeitsstufe im rechten Bild könnte das Ergebnis beeinflussen.",
              "A separate test in the 28.8 km wide B1 field compares two directions. Both match in nine of nine crops in each look. The vertical brightness step in the right image may affect the result.")), field,
            node("p", t("Wir verschoben beide Bildausschnitte gemeinsam um jeweils 1,8 km. Nur die Ausgangslage bestand beidseitig alle Tests. Ein Schritt nach rechts senkte den Rechtsblick auf 7 von 9, ein Schritt nach oben auf 8 von 9. Die 81 Positionen überlappen sich.",
              "We moved both crops together in 1.8 km steps. Only the initial position passed all tests in both looks. One step right reduced the right look to 7 of 9, one step up to 8 of 9. The 81 positions overlap.")),
            links(["survey/B161-232.md", t("Bericht zum Hochland", "Highland report (German)")],
              ["survey/B161-232-controls.json", t("Formvergleich", "Template check")],
              ["survey/B161-232/fixed-stereo.json", t("Stereo am selben Ort", "Stereo at the same location")],
              ["survey/B161-232-transfer.json", t("Alle 81 Positionen", "All 81 positions")]));
        }
        if (/^V180-0(?:4[89]|5[0-5])$/.test(id)) {
          if (id === "V180-052") {
            const panel = node("div", "", "control-template");
            const link = southernImage("052-Left-strongest", 600, 300, t(
              "Schräge helle Linien nahe einer Lücke im linken Radarbild. Der rechte Blick fehlt.",
              "Slanted bright lines near a gap in the left radar image. The right look is missing."), "V180");
            panel.append(node("strong", t("Ein Quadrat zwischen zwei Lücken", "A square between two gaps")),
              node("p", t("Am Rand des hellen Linienbündels passt die Schablone mit 1,50 km Seitenlänge am besten. Keine der 54 Varianten erreicht die Schwelle von 0,65. Der beste Wert liegt bei 0,607. Auch im Stereobild fehlen hier Daten.",
                "The closest fit is a square with 1.50 km sides at the edge of a bright set of lines. None of the 54 local trials reaches the 0.65 threshold. The best scores 0.607. Stereo data are also missing here.")), link);
            sampleOverlay(panel, link, t("Schablone zeigen", "Show template"), [[150.8,151,20,10.417]]);
            panel.append(links(["survey/B180-048-controls.json", t("Messung am Bild", "Template measurement")]));
            box.append(panel);
          }
          controlProfile(box, id);
        }
        if (/^V194-(?:10[4-9]|11[01])$/.test(id)) {
          if (id === "V194-109") {
            const panel = node("div", "", "coast-template");
            const link = southernImage("refine", 600, 300, t(
              "Links die helle Gabelung im Radarbild. Rechts fehlen die Stereodaten.",
              "The bright fork in the left radar image. Stereo data are missing on the right."), "B194-104");
            panel.append(node("strong", t("Drei Schablonen, derselbe Wert", "Three templates, one score")),
              node("p", t("Die Feinsuche liegt weiter südlich als der Kartenpunkt. Drei der 54 Varianten erreichen dort 0,586. Ihre Seiten messen 1,50 oder 1,61 km. Keine erreicht 0,65. Rechts fehlen die Stereodaten.",
                "The refinement lies south of the map pin. Three of the 54 trials score 0.586 there, with sides of 1.50 or 1.61 km. None reaches 0.65. Stereo data on the right are missing.")), link);
            sampleOverlay(panel, link, t("Erste Schablone zeigen", "Show the first template"), [[150,254.2,20,7.784]]);
            panel.append(links(["survey/B194-104-refine.json", t("Alle Varianten", "All trials")]));
            box.append(panel);
          }
          waterComparison(box, id);
          box.append(coastLinks());
        }
        if (/^V151-32[0-7]$/.test(id)) {
          if (id === "V151-321") {
            const panel = node("div", "", "equator-template");
            const link = southernImage("refine", 600, 300, t(
              "Westlicher Rand des Ovals im Linksblick und im Stereomosaik.",
              "Western rim of the oval in the left look and stereo mosaic."), "B151-320");
            panel.append(node("strong", t("Ein Quadrat am Rand des Ovals", "A square on the rim of the oval")),
              node("p", t("Die 2,01 km breite Schablone erreicht links 0,600. Im Stereo fällt der Wert auf 0,011. Die schwarze Datenlücke rechts liegt außerhalb des Tests. Die Schwelle liegt bei 0,65.",
                "The 2.01 km template scores 0.600 on the left. In stereo the score falls to 0.011. The black gap in the right image is outside the test area. The threshold is 0.65.")), link);
            sampleOverlay(panel, link, t("Beide Schablonen zeigen", "Show both templates"),
              [[150,149.84,26.825,5.989],[450,149.84,26.825,5.989]]);
            panel.append(links(["survey/B151-320-refine.json", t("Alle Varianten", "All trials")]));
            box.append(panel);
          }
          waterComparison(box, id);
          box.append(equatorLinks());
        }
        if (/^V187-(?:29[6-9]|30[0-3])$/.test(id)) {
          if (id === "V187-302") {
            const panel = node("div"), link = southernImage("refine", 600, 300, t(
              "Schablone an derselben Stelle, zuerst von rechts und dann von links gesehen.",
              "The same location in the right and then the left look."), "B187-296");
            panel.className = "relief-template";
            panel.append(node("strong", t("Dasselbe Quadrat aus zwei Richtungen", "One square from two directions")),
              node("p", t("Im Rechtsblick erreicht das 3 km breite Quadrat 0,628. Mit unveränderter Lage und Drehung bleiben links nur 0,012. Die Schwelle liegt bei 0,65.",
                "The 3 km square scores 0.628 in the right look. At the same position and angle the left score is just 0.012. The threshold is 0.65.")), link);
            sampleOverlay(panel, link, t("Beide Schablonen zeigen", "Show both templates"),
              [[149.6,149.6,40,63.942],[449.6,149.6,40,63.942]]);
            panel.append(links(["survey/B187-296-refine.json", t("Alle Varianten", "All trials")]));
            box.append(panel);
          }
          if (id === "V187-303") {
            const panel = node("div"), link = southernImage("side", 600, 300, t(
              "Zweigeteilte Helligkeit zwischen schmalen Rippen in zwei Blickrichtungen.",
              "Contrasting brightness between narrow ridges in two viewing directions."), "B187-296");
            panel.className = "relief-side";
            panel.append(node("strong", t("Warum 0,652 nicht genügt", "Why 0.652 falls short")),
              node("p", t("Der Zusatztest findet zwei benachbarte helle Seiten. Für vier Flächen müsste auch die zweite Diagonale deutlich sein. Sie erreicht nur 0,33 von geforderten 0,75. Im Gegenblick sinkt der Formwert auf null.",
                "The extra test picks up two adjacent bright sides. To distinguish four faces it also needs a clear second diagonal. That check scores 0.33 against a requirement of 0.75. The opposite shape score is zero.")), link);
            sampleOverlay(panel, link, t("Quadrat zeigen", "Show square"), [[150.116,150.208,23.792,101.88],[450.116,150.208,23.792,101.88]]);
            panel.append(links(["survey/B187-296-rotation.json", t("27 Lagen im Vergleich", "Compare 27 poses")]));
            box.append(panel);
          }
          if (id === "V187-297") {
            const link = southernImage("core", 600, 300, t(
              "Stärkster gemeinsamer Helligkeitsunterschied des festen Rasters. Links und rechts derselbe Ort.",
              "Highest paired contrast on the fixed grid. Both views show the same place."), "B187-296");
            box.append(node("strong", t("Wie hell ist die Mitte?", "How bright is the centre?")), link,
              node("p", t("Bei 1.957 vollständig gemessenen Bildpaaren erreicht kein Kern in beiden Blicken den festgelegten Abstand von 18 Grauwertstufen zum Ring. Hier liegt der höchste gemeinsame Wert bei 10,65. In beiden Bildern ist ein Teil des Rings heller als die Mitte.", "Of 1,957 fully measured pairs, no centre clears the required 18 grey levels above the ring in both looks. The highest shared difference is 10.65 here. Part of the ring is brighter than the centre in each view.")),
              node("p", t("Türkis markiert 900 m Radius. Die gestrichelten Kreise begrenzen den Vergleichsring. Die Bilder sind einzeln aufgehellt. Gemessen wird vor der Darstellung.",
                "Turquoise marks a radius of 900 m. The dashed circles enclose the comparison ring. Each image is stretched separately for display. Measurements use the original values."), "quiet"));
            const {svg, overlay} = comparisonLayer(box, link, t("Messkreise anzeigen", "Show measuring circles"));
            for (const x of [150.5,450.5]) {
              for (const radius of [12,24,32]) {
                const circle = svg("circle");
                circle.setAttribute("cx", x);
                circle.setAttribute("cy", 32.5);
                circle.setAttribute("r", radius);
                circle.setAttribute("stroke", radius === 12 ? "var(--aqua)" : "white");
                if (radius !== 12) circle.setAttribute("stroke-dasharray", "4 2");
                overlay.append(circle);
              }
            }
          }
          if (id === "V187-297" || id === "V187-301") {
            const spot = id === "V187-297";
            box.append(node("strong", t("Was bleibt vom hellen Punkt?", "Does the bright spot persist?")),
              node("p", spot ? t("Zwei weitere Lesungen zeigen auf dieselbe kleine Punktgruppe. Die Marken liegen 270 m auseinander. Schon diese Verschiebung entscheidet, ob der helle Kern rechts alle acht Nachbarorte übertrifft. Links ist er schwächer.",
                "Two additional readings picked the same small group of dots, 270 m apart. Even that shift changes whether the bright core beats all eight neighbours in the right look. It is weaker in the left look.")
                : t("An der Spitze des dunklen Dreiecks treffen mehrere Rippen aufeinander. Im Linksblick ist die Mitte heller als ihre Umgebung, im Rechtsblick dunkler. Das gilt bei allen drei Messradien.",
                "Two additional readings mark the tip of the dark triangle. Its centre is brighter than its surroundings in the left look and darker in the right look at all three radii.")),
              southernImage("track-"+id.slice(-3),1044,600,t("Dieselbe Stelle von links und rechts. Beide Bilder verwenden dieselbe Grauskala.",
                "The same location in left and right looks on a shared grey scale."), "B187-296"),
              links(["survey/B187-296-track.json", t("Helligkeiten vergleichen", "Compare brightness")]));
          }
          waterComparison(box, id);
          box.append(reliefLinks());
          box.append(links(["survey/B187-296.md", t("Erste Sichtung", "First reading (German)")],
            ["survey/B187-296-cross.json", t("Kreise und Vergleichsfelder", "Circles and control fields")],
            ["survey/B187-296-transfer.json", t("Feste Richtungen", "Fixed directions")]));
        }
        if (/^V233-1(?:3[6-9]|4[0-3])$/.test(id)) {
          if (id === "V233-136") {
            const link = southernImage("refine", 600, 300, t(
              "Dasselbe Rippenende im Rechtsblick und im Linksblick. Beide Ausschnitte sind je 22,5 km breit.",
              "The same ridge tip in the right and left looks, each 22.5 km across."), "B233-136");
            box.append(node("strong", t("Was bleibt von der Spitze?", "What remains of the tip?")),
              node("p", t("Im ersten Bild passt das 1,50 km breite Quadrat an die hellen Rippenenden. Der Formwert erreicht 0,60. Im zweiten Bild sinkt er an derselben Stelle auf 0,069. Keine der 54 Varianten im Rechtsblick erreicht 0,65.",
                "In the first image a square 1.50 km wide fits the bright ridge ends with a score of 0.60. In the second image it falls to 0.069 at the same spot. None of the 54 right-look trials reaches 0.65.")), link);
            sampleOverlay(box, link, t("Beide Schablonen zeigen", "Show both templates"),
              [[150.2,150.2,20,66.262],[450.2,150.2,20,66.262]]);
            box.append(links(["survey/B233-136-refine.json", t("Alle 54 Varianten", "All 54 trials")]));
          }
          if (id === "V233-137") {
            const link = southernImage("dark", 600, 300, t(
              "Dunkle Flecken oberhalb eines hellen Feldes, Linksblick und Rechtsblick nebeneinander.",
              "Dark spots above a bright area in the left and right looks."), "B233-136");
            box.append(node("strong", t("Wie weit wandert die dunkelste Mitte?", "How far does the dark centre move?")), link,
              node("p", t("Beide Blicke zeigen eine dunkle Gruppe. Der beste Messpunkt verschiebt sich um 1,27 km. Die Kreise zeigen beide Messfelder mit 2,4 km Radius in jedem Bild. Sie überlappen sich stark.",
                "Both looks show a dark group. The strongest response shifts by 1.27 km. The circles show both test areas with a radius of 2.4 km in each image. They largely overlap.")));
            const {svg, overlay} = comparisonLayer(box, link, t("Messkreise zeigen", "Show circles"));
            for (const dx of [0, 300]) {
              for (const [x, y, colour] of [[144,156,"var(--aqua)"],[156,144,"white"]]) {
                const c = svg("circle");
                c.setAttribute("cx", x+dx);
                c.setAttribute("cy", y);
                c.setAttribute("r", 32);
                c.setAttribute("stroke", colour);
                overlay.append(c);
              }
            }
            box.append(node("p", t("Türkis markiert die Wahl im Linksblick, Weiß die im Rechtsblick. An beiden Positionen bleibt das dunkle Zentrum auch im jeweils anderen Bild deutlicher als an acht Vergleichsstellen mit ähnlicher Körnung.",
              "Turquoise marks the left-look pick and white the right-look pick. At each position the dark centre in the opposite look scores above eight comparison sites with similar texture."), "quiet"),
              links(["survey/B233-136-dark.json", t("Die acht Vergleiche", "Eight controls")]));
          }
          if (id === "V233-138") {
            const link = southernImage("track", 1044, 600, t(
              "Ein heller Fleck im Linksblick und Rechtsblick mit gemeinsamer Grauskala.",
              "Bright patch in the left and right looks on a shared grey scale."), "B233-136");
            box.append(node("strong", t("Ein heller Fleck in beiden Bildern", "A bright spot in both images")), link,
              node("p", t("Vergleiche den Fleck in der Bildmitte mit seiner Umgebung. In beiden Blicken hebt er sich stärker ab als alle acht Nachbarproben. Das gilt bei drei Radien von 0,6 bis 1,8 km. Die scheinbar gerade Unterkante verändert sich mit der Blickrichtung.",
                "Compare the spot near the centre with its surroundings. In both looks it stands out more than all eight nearby samples at three radii from 0.6 to 1.8 km. The apparently straight lower edge changes with the viewing direction.")),
              links(["survey/B233-136-track.json", t("Kontrast nachmessen", "Check the contrast")],
                ["survey/B233-136-third.md", t("Dritte Lesung und 562 Vergleiche", "Third reading and 562 comparisons (German)")]));
          }
          waterComparison(box, id);
          box.append(links(["survey/B233-136.md", t("Bericht zum Südprofil", "Southern strip report (German)")],
            ["survey/B233-136-water.json", t("Vier Höhenprofile", "Four elevation profiles")],
            ["survey/B233-136-transfer.json", t("Richtungen und Abstände", "Directions and distances")]));
        }
        if (/^V079-0(?:2[4-9]|3[01])(?:-|$)/.test(id)) {
          if (id === "V079-029") {
            const link = node("a"), image = node("img");
            link.href = image.src = "media/radar/B079-024-refine.svg";
            image.alt = t("Links helle, versetzte Kanten am Ort der Feinsuche. Rechts fehlen Stereodaten.",
              "Left, bright offset edges at the refinement site. Right, no stereo data.");
            image.width = 600;
            image.height = 300;
            link.append(image);
            box.append(node("strong", t("Wie nah ist die Datenlücke?", "How close is the gap?")),
              node("p", t("Das beste Quadrat ist 1,50 km breit. Keine der 54 Varianten erreicht 0,65. Vom Mittelpunkt bis zum nächsten fehlenden Messwert im Linksblick sind es 14,35 km. Rechts fehlt der Stereovergleich.",
                "The best square is 1.50 km wide. None of the 54 trials reach 0.65. The closest missing sample in the left look is 14.35 km from the centre. The stereo comparison on the right is unavailable.")), link);
            sampleOverlay(box, link, t("Schablone anzeigen", "Show template"), [[150.2,150,20,69.286]]);
            box.append(links(["survey/B079-024-refine.json", t("Alle 54 Varianten", "All 54 trials")],
              ["survey/B079-024-track.json", t("Abstand zur Datenlücke", "Distance to the gap")]));
          }
          box.append(links(["survey/B079-024.md", t("Bericht zur schmalen Spur", "Thin trace report (German)")],
            ["survey/B079-024-transfer.json", t("Richtungen und Abstände", "Directions and distances")]));
        }
        if (/^V219-16[0-7](?:-|$)/.test(id)) {
          if (id === "V219-161") {
            const link = southernImage("refine", 600, 300, t("Beste Schablone im Süden des Fensters. Rechts fehlen Stereodaten.",
              "Best template in the south of the window. Stereo data are missing on the right."));
            box.append(node("strong", t("Wie gut passt das Quadrat?", "How well does the square fit?")),
              node("p", t("Die beste Variante hat eine Seitenlänge von 1,95 km und erreicht 0,52998. Alle 81 Varianten bleiben unter 0,65. Diese Stelle liegt südwestlich der drei Bögen. Rechts fehlen Stereodaten.",
                "The best match spans 1.95 km and scores 0.52998. All 81 trials fall below 0.65. This location lies southwest of the three arcs. Stereo data are missing on the right.")), link);
            sampleOverlay(box, link, t("Schablone anzeigen", "Show template"), [[149.96,259.96,26,50.683]]);
            box.append(links(["survey/B219-160-refine.json", t("Alle 81 Varianten", "All 81 trials")]));
          }
          box.append(links(["survey/B219-160.md", t("Die drei Bögen im Süden", "Three arcs in the south (German)")],
            ["survey/B219-160-water.json", t("Höhen und Modellpegel", "Elevations and model levels")],
            ["survey/B219-160-transfer.json", t("Richtungen und Abstände", "Directions and distances")]));
        }
        if (/^V079-0(?:1[6-9]|2[0-3])(?:-|$)/.test(id)) {
          if (id === "V079-022") {
            const link = node("a"), image = node("img");
            link.href = image.src = "media/radar/B079-016-refine-022.svg";
            image.alt = t("Die helle Sichel im Detail. Rechts fehlen Stereodaten.",
              "The bright crescent in detail. Stereo data are missing on the right.");
            image.width = 600;
            image.height = 300;
            link.append(image);
            box.append(node("strong", t("Die Sichel unter der Schablone", "The crescent under the template")),
              node("p", t("Nahe der Sichel erreicht eine 2,48 km breite Schablone denselben Wert wie in V079-016. Mit 0,51724 bleibt auch die beste von 81 Varianten unter 0,65. Die rechte Hälfte zeigt die Lücke im Stereomosaik.",
                "Near the crescent, a 2.48 km template ties the maximum in V079-016. At 0.51724 even the best of 81 trials stays below 0.65. The right half shows the gap in the stereo mosaic.")), link);
            sampleOverlay(box, link, t("Schablone anzeigen", "Show template"), [[150,159,33,34.021]]);
            box.append(links(["survey/B079-016-strip.json", t("Alle 81 Varianten", "All 81 trials")]));
          }
          if (id === "V079-016") {
            const link = node("a"), image = node("img");
            link.href = image.src = "media/radar/B079-016-refine.svg";
            image.alt = t("Links die Stelle der Feinsuche in V079-016, rechts die Lücke im Stereomosaik.",
              "Refinement site in V079-016 on the left and a gap in the stereo mosaic on the right.");
            image.width = 600;
            image.height = 300;
            link.append(image);
            box.append(node("strong", t("Wie gut passt das Quadrat?", "How well does the square fit?")),
              node("p", t("Bei 1,61 km Seitenlänge erreicht die beste Variante 0,51724. Keine der 54 zulässigen Varianten erreicht 0,65. Die übrigen 27 sind kleiner als die Mindestgröße von 20 Pixeln. Rechts fehlen Stereodaten.",
                "At a side length of 1.61 km the best variant scores 0.51724. None of the 54 eligible variants reach 0.65. The other 27 fall below the 20-pixel minimum. Stereo data are missing on the right.")), link);
            sampleOverlay(box, link, t("Schablone anzeigen", "Show template"), [[150,150.2,21.5,8.845]]);
            box.append(links(["survey/B079-016-refine.json", t("Varianten der Feinsuche", "Refinement variants")]));
          }
          if (id === "V079-021") {
            box.append(node("p", t("Zwei Linienrichtungen fallen in allen neun Ausschnitten auf. Drehen wir eine Suchrichtung um drei Grad, bleiben fünf oder sechs übrig. Die neun Ausschnitte überlappen sich.",
              "Two line directions stand out in all nine crops. Turning one search direction by three degrees leaves five or six matches. The nine crops overlap.")));
          }
          box.append(links(["survey/B079-016.md", t("Bericht zur Corona", "Corona report (German)")],
            ["survey/B079-016-transfer.json", t("Richtungen und Abstände", "Directions and distances")]));
        }
        if (/^V079-0(?:0[89]|1[0-5])(?:-|$)/.test(id)) {
          if (id === "V079-009") {
            const link = node("a"), image = node("img");
            link.href = image.src = "media/radar/B079-008-refine.svg";
            image.alt = t("Die helle Rippe durchquert die Schablone. Rechts fehlen Stereodaten.",
              "The bright ridge crosses the template. Stereo data are missing on the right.");
            image.width = 600;
            image.height = 300;
            link.append(image);
            box.append(node("strong", t("Feinsuche an der hellen Rippe", "Refinement on the bright ridge")),
              node("p", t("Die 2,10 km breite Schablone erreicht 0,55172. Die Rippe läuft über das Quadrat hinaus. Keine der 81 Varianten erreicht 0,65. Die rechte Hälfte zeigt die Datenlücke im Stereomosaik.",
                "The 2.10 km template scores 0.55172. The ridge extends beyond the square. None of the 81 variants reach 0.65. The right half shows the gap in the stereo mosaic.")), link);
            sampleOverlay(box, link, t("Schablone anzeigen", "Show template"), [[169,149.96,27.95,54.536]]);
            box.append(links(["survey/B079-008-refine.json", t("Alle 81 Varianten", "All 81 variants")]));
          }
          box.append(links(["survey/B079-008.md", t("Bericht zu Ganiki Planitia", "Ganiki Planitia report (German)")],
            ["survey/B079-008-transfer.json", t("Richtungen und Abstände", "Directions and distances")]));
        }
        if (id === "V079-007" || id === "V079-015") {
          const link = node("a"), image = node("img");
          link.href = image.src = "media/radar/B079-008-angles.svg";
          image.alt = t("Zwei verschiedene Felder im Linksblick. V079-007 A1 links und V079-015 A3 rechts.",
            "Two separate fields in the left look. V079-007 A1 on the left and V079-015 A3 on the right.");
          image.width = 768;
          image.height = 384;
          link.append(image);
          box.append(node("strong", t("Gleiche Winkel, andere Abstände", "Same angles, different distances")),
            link, node("p", t("Links V079-007 A1, rechts V079-015 A3. Beide Felder sind 28,8 km breit. In beiden wiederholen sich Helligkeiten bei 75° und 39°. Tauscht man den Abstand bei 39° zwischen den Feldern, sinkt der Wert in beiden von 9/9 auf 0/9.",
              "V079-007 A1 on the left and V079-015 A3 on the right. Each field spans 28.8 km. Both feature recurring brightness at 75° and 39°. Swapping the distance at 39° reduces both scores from 9/9 to 0/9.")),
            links(["survey/B079-008-scale.json", t("Vier Abstandspaare", "Four distance pairs")]));
        }
        if (id === "V079-011") {
          const link = node("a"), image = node("img");
          link.href = image.src = "media/radar/B079-008-second-a191abac.svg";
          image.alt = t("Eine helle Flanke läuft spitz aus. Rechts fehlen Daten.",
            "A bright slope tapers to a point. The right look is missing.");
          image.width = 600;
          image.height = 300;
          link.append(image);
          box.append(node("strong", t("Zweite Sichtung · Offene Spitze", "Second reading · Open tip")),
            link, node("p", t("Die zweite Sichtung markiert eine helle Spitze zwischen gestaffelten Rücken. Bei 0° sind sieben von zwölf Sektoren im Mittel heller als Kern und Umgebung, beim Median nur drei. Beide verfehlen die Vorgabe.",
              "The second reading picks out a bright tip among stepped ridges. At 0°, seven of twelve sectors are brighter than the core and surroundings by mean, only three by median. Both fall short.")),
            links(["survey/B079-008-second.md", t("Beide Sichtungen", "Both readings (German)")]));
        }
        if (/^V079-00[0-7](?:-|$)/.test(id)) {
          if (id === "V079-003") {
            const link = node("a"), image = node("img");
            link.href = image.src = "media/radar/B079-000-refine.svg";
            image.alt = t("Feinsuche im Rippenfeld links. Rechts fehlt die Stereoaufnahme.",
              "Refinement among ridges on the left. Stereo data are missing on the right.");
            image.width = 600;
            image.height = 300;
            link.append(image);
            box.append(node("strong", t("Feinsuche weiter östlich", "Refinement farther east")),
              node("p", t("Bei 40,627306° N und 185,605400° O erreicht eine 1,95 km breite Schablone 0,58566. Alle 81 Varianten bleiben unter 0,65. Die schwarze Hälfte zeigt die Lücke im Stereomosaik.",
                "At 40.627306° N, 185.605400° E a 1.95 km template scores 0.58566. All 81 variants fall below 0.65. The black half marks the gap in the stereo mosaic.")), link);
            sampleOverlay(box, link, t("Schablone anzeigen", "Show template"), [[150.04,149.96,26,89.997]]);
            box.append(links(["survey/B079-000-refine.json", t("Alle 81 Varianten", "All 81 variants")]));
          }
          box.append(links(["survey/B079-000.md", t("Bericht zur neuen Reihe", "Survey report (German)")],
            ["survey/B079-000-transfer.json", t("Richtungen und Abstände", "Directions and distances")]));
        }
        if (/^V078-24[0-7](?:-|$)/.test(id)) {
          if (id === "V078-242") {
            const link = node("a"), image = node("img");
            link.href = image.src = "media/radar/B078-240-refine.svg";
            image.alt = t("Feinsuche zwischen gekreuzten Rippen. Schwarze Lücke im Stereobild rechts.",
              "Refinement among crossing ridges. Black gap in the stereo mosaic on the right.");
            image.width = 600;
            image.height = 300;
            link.append(image);
            box.append(node("strong", t("Feinsuche an einem anderen Ort", "Refinement at a different location")),
              node("p", t("Bei 41,343148° N und 171,408601° O erreicht eine 1,95 km breite Schablone 0,65517. Nur eine von 81 Varianten erreicht 0,65. Für eine Meldung braucht es mindestens drei an zwei Mittelpunkten.",
                "At 41.343148° N, 171.408601° E a 1.95 km template scores 0.65517. Only one of 81 variants reaches 0.65. Reporting requires at least three across two centres.")), link);
            sampleOverlay(box, link, t("Schablone anzeigen", "Show template"),
              [[150, 149.96, 26, 35.318], [450, 149.96, 26, 35.318]]);
            box.append(node("p", t("Links der Linksblick, rechts Stereo. Die Quadrate markieren die Prüflage. Im schwarzen Bereich fehlen die Daten.",
              "Left look on the left, stereo on the right. Squares show the tested position. Black marks missing data."), "quiet"),
              links(["survey/B078-240-refine.json", t("Alle 81 Varianten", "All 81 variants")]));
          }
          box.append(links(["survey/B078-240.md", t("Bericht zum Mosaikrand", "Mosaic edge report (German)")],
            ["survey/B078-240-transfer.json", t("Richtungen und Abstände", "Directions and distances")]));
        }
        if (/^V078-23[2-9](?:-|$)/.test(id)) {
          if (id === "V078-237") {
            const link = node("a"), image = node("img");
            link.href = image.src = "media/radar/B078-232-237.svg";
            image.alt = t("V078-237 · Benachbarte Felder A3 und A4 im Linksblick",
              "V078-237 · Adjacent fields A3 and A4 in the left look");
            image.width = 600;
            image.height = 300;
            link.append(image);
            box.append(link, node("p", t(
              "Zwei benachbarte Felder derselben Aufnahme. In beiden wiederholen sich Helligkeitsmuster bei 3,900 und 5,475 km. Die Winkel zwischen den beiden Richtungen betragen 84° und 66°. Auch mit vertauschten Abständen passt keines der Muster in einen der neun Ausschnitte des Nachbarfelds.",
              "Two adjacent fields from the same look. Both show recurring brightness patterns at 3.900 and 5.475 km. The angles between the two directions are 84° and 66°. Even after swapping the distances, neither pattern matches any of the nine crops in the neighbouring field."), "quiet"));
            box.append(links(["survey/B078-232-comparison.md", t("Die beiden Felder im Vergleich", "Comparing both fields (German)")],
              ["survey/B078-232-rotation.json", t("Tausch und Drehung", "Swap and rotation tests")]));
          }
          box.append(links(["survey/B078-232.md", t("Bericht zu den acht Fenstern", "Survey report (German)")],
            ["survey/B078-232-transfer.json", t("Übertragung und Winkelprobe", "Transfer and angle test")]));
        }
        if (/^V078-(22[4-9]|23[01])(?:-|$)/.test(id)) {
          box.append(links(["survey/B078-224.md", t("Bericht zu den acht Fenstern", "Survey report (German)")],
            ["survey/B078-224-transfer.json", t("Winkelprobe ±3°", "Angle test ±3°")]));
        }
        box.append(links([method + "/README.md", t("Methode und Gegenproben", "Method and checks")],
          [source.slice("research/".length), t("Messwerte", "Measurements")]));
      }
    };
    result.push(record);
  }

  for (const row of data.pyramid || []) addTemplate(row, "pyramid");

  const zones = {water: t("überflutet", "submerged"), coast: t("Küste", "coast"),
    inland: t("Inland", "inland"), buffer: t("Zwischenzone", "intermediate zone")};
  const motifs = [t("dunkle Streifen", "dark bands"), t("unterbrochene Bögen", "broken arcs"), t("kurze Striche", "short strokes")];
  const scenarios = [100, 310, 500];
  for (const row of data.coast || []) {
    const found = motifs.filter((_, i) => row.pass[i]);
    add("coast", row, t("Küstenvergleich", "Coast survey") + " · " + row.id, found.join(" "), (box, gel) => {
      box.append(stats([found.length + " / 3", t("Vorlagen erreichen die Schwelle", "Templates at or above threshold")],
        [fmt(row.alt) + " m", t("Höhe zur Referenzkugel", "Height above reference sphere")]));
      box.append(node("p", found.length ?
        t("Ähnlichkeit mit Vorlagen aus Maxwell Montes · ", "Matches to Maxwell Montes templates · ") + found.join(", ") + "." :
        t("Keine der drei Vorlagen aus Maxwell Montes erreicht in diesem Feld die Ähnlichkeitsschwelle.",
          "None of the three Maxwell Montes templates meets the similarity threshold in this field.")));
      if (row.id === "1-6-5-0") box.append(node("p", t("Für dieses Feld fehlt der Gegenblick.",
        "The opposite look is missing for this field.")));
      if (row.id === "3-3-2-2") box.append(node("p", t("Im Gegenblick erreicht keine der beiden Vorlagen ihre Schwelle.",
        "Neither template reaches its threshold in the opposite look.")));
      const note = node("p", t("Die Zone bezieht sich auf das Vergleichsraster in der Mitte des 19,2 km breiten Feldes.",
        "Zones refer to the central cell of this 19.2 km field on the reference grid."), "quiet");
      note.append(node("br"));
      scenarios.forEach((v, i) => {
        if (i) note.append(" · ");
        note.append(node(v === gel ? "strong" : "span", v + " m " + zones[row.zones[i]]));
      });
      if (!scenarios.includes(gel)) note.append(node("br"), t("Für die gewählte Wassermenge liegt keine Einteilung vor.",
        "No classification is available for the selected water amount."));
      box.append(note, links([found.length > 1 ? "water/recheck.md" : "water/README.md",
        found.length > 1 ? t("Gegenprobe", "Opposite look") : t("Küstentest", "Coast test")],
        ["water/survey.json", t("Alle Messwerte", "All measurements")]));
    });
  }

  // The seven original FMAP previews cover four columns and two rows each.
  function fieldImage(scene, field) {
    const svg = tag => document.createElementNS("http://www.w3.org/2000/svg", tag);
    const panel = svg("svg"), image = svg("image"), frame = svg("rect");
    panel.setAttribute("viewBox", "0 0 400 200");
    panel.setAttribute("width", "100%");
    panel.setAttribute("role", "img");
    panel.setAttribute("aria-label", t("Radarbild mit Prüffeld ", "Radar image with test field ") + field);
    image.setAttribute("href", "media/radar/" + scene + ".webp");
    image.setAttribute("width", 400);
    image.setAttribute("height", 200);
    frame.setAttribute("x", (Number(field[1]) - 1) * 100 + 1);
    frame.setAttribute("y", field[0] === "A" ? 1 : 101);
    frame.setAttribute("width", 98);
    frame.setAttribute("height", 98);
    frame.setAttribute("fill", "none");
    frame.setAttribute("stroke", "currentColor");
    frame.setAttribute("stroke-width", 2);
    panel.append(image, frame);
    return panel;
  }
  for (const row of data.direction || []) {
    const [scene, field] = row.id.split("-");
    const name = regions.has(scene) ? regions.get(scene) + " · " + row.id : row.id;
    add("direction", row, name, t("Richtungen Verschiebung", "Directions shift"), box => {
      const axis = v => v ? [fmt(v[0]) + "°", fmt(v[1]) + " km"] : ["—", t("kein Wert", "no value")];
      box.append(fieldImage(scene, field), stats(axis(row.primary), axis(row.secondary)));
      box.append(node("p", row.primary ?
        t("Wir verschieben das Radarbild, um ähnliche Helligkeitsverläufe zu finden. Die Winkel zählen ab Nord, die Abstände geben die Bildverschiebung an.",
          "We shift the radar image to find similar brightness patterns. Angles run from north and distances give the amount of image shift.") :
        t("Keine der geprüften Verschiebungen erfüllt in diesem Feld die Vorzeichenregel.",
          "No tested shift meets the sign criterion in this field.")));
      if (row.id === "PIA00149-A3" || row.id === "PIA00147-B3") {
        const n = row.id === "PIA00149-A3" ? 9 : 8;
        box.append(node("p", t("Beide Richtungen passen in " + n + " von 9 überlappenden Ausschnitten. Im Nachbarstreifen passt das Paar in keinem der vier Prüffelder.",
          "Both directions match in " + n + " of 9 overlapping crops. The pair fails in all four fields in the adjacent strip."), "quiet"));
      }
      if (row.id === "PIA00106-A1") {
        box.append(node("p", t("Bei 57° und 5,7 km erfüllen im ersten Blick alle neun überlappenden Ausschnitte die Regel, im Gegenblick nur zwei.",
          "At 57° and 5.7 km, all nine overlapping crops pass in the first look, compared with two in the opposite look."), "quiet"));
      }
      box.append(links(["README.md", t("Richtungstest", "Direction test")], ["results.json", t("Messwerte", "Measurements")]));
    });
  }
  // Visual leads stay separate from the curated findings, even at the same location.
  for (const row of data.archive || []) addTemplate(row, "archive");

  const reviewStatus = {
    open:t("Prüfung offen", "Review pending"),
    alternative:t("Mögliche andere Erklärung", "Possible alternative explanation"),
    repeat:t("Wiederholung", "Repeat observation"),
    missing:t("Gegenprobe nicht verfügbar", "Cross-check unavailable")
  };
  // Coordinates are source pixel centres in the left half of a fixed pair of 300 px crops.
  function comparisonLayer(box, link, label) {
    const svg = tag => document.createElementNS("http://www.w3.org/2000/svg", tag);
    const overlay = svg("svg"), controls = node("div", "", "radar-tools");
    const toggle = node("button", label);
    link.className = "stereo-window";
    overlay.setAttribute("viewBox", "0 0 600 300");
    overlay.setAttribute("aria-hidden", "true");
    toggle.type = "button";
    toggle.setAttribute("aria-pressed", "false");
    toggle.onclick = () => {
      const active = link.classList.toggle("show-offset");
      toggle.setAttribute("aria-pressed", String(active));
    };
    link.append(overlay);
    controls.append(toggle);
    box.append(controls);
    return {svg, overlay, controls};
  }
  function sampleOverlay(box, link, label, squares) {
    const {svg, overlay} = comparisonLayer(box, link, label);
    for (const [x, y, size, angle, inside] of squares) {
      const r = svg("rect");
      r.setAttribute("x", x - size/2);
      r.setAttribute("y", y - size/2);
      r.setAttribute("width", size);
      r.setAttribute("height", size);
      r.setAttribute("transform", "rotate("+angle+" "+x+" "+y+")");
      r.setAttribute("stroke", inside ? "white" : "var(--aqua)");
      if (inside) r.setAttribute("stroke-dasharray", "4 2");
      overlay.append(r);
    }
  }
  function matrixDetail(box, pair, row) {
    const details = node("details", "", "second-reading matrix-detail");
    const inset = node("div"), image = node("img");
    image.src = "media/radar/matrix-27d6549e.png";
    image.width = image.height = 64;
    image.alt = t("Vergrößerung aus dem linken Radarbild. Rechts stehen vier helle Flecken untereinander.",
      "Enlargement from the left radar image. Four bright spots form a column on the right.");
    inset.append(image);
    if(gallery?.scales){
      inset.append(gallery.scales.scaleBar(64*gallery.scales.cellKm));
      gallery.scales.orientation?.(inset,{centre:[row.lat,row.lon],side:row.look});
    }
    details.append(node("summary", t("Punktmatrix unten rechts untersuchen", "Inspect the lower-right dot pattern")), inset);
    const {svg, overlay, controls} = comparisonLayer(details, inset, t("Neun Markierungen", "Nine markers"));
    const smooth = node("button", t("Glättung 3 × 3", "3 × 3 smoothing"));
    smooth.type = "button";
    smooth.setAttribute("aria-pressed", "true");
    smooth.onclick = () => {
      const active = smooth.getAttribute("aria-pressed") !== "true";
      smooth.setAttribute("aria-pressed", String(active));
      image.src = active ? "media/radar/matrix-27d6549e.png" : "media/radar/matrix-27d6549e-raw.png";
    };
    controls.append(smooth, node("span", t("4,8 km Breite", "4.8 km across")));
    overlay.setAttribute("viewBox", "0 0 64 64");
    // Approximate manual picks in the local 75 m grid, not fitted peaks.
    for (const [x,y] of [[644,579],[651,581],[658,581],[645,586],[651,587],[658,588],[651,592],[658,593],[657,598]]) {
      const circle = svg("circle");
      circle.setAttribute("cx", x - 620 + .5);
      circle.setAttribute("cy", y - 556 + .5);
      circle.setAttribute("r", 1.8);
      overlay.append(circle);
    }
    // The left half of the 600 × 300 comparison begins at (386, 360).
    const locator = svg("svg"), frame = svg("rect");
    locator.setAttribute("viewBox", "0 0 600 300");
    locator.setAttribute("aria-hidden", "true");
    frame.setAttribute("x", 620 - 386);
    frame.setAttribute("y", 556 - 360);
    frame.setAttribute("width", 64);
    frame.setAttribute("height", 64);
    frame.setAttribute("stroke", "var(--aqua)");
    locator.append(frame);
    pair.classList.add("stereo-window");
    pair.append(locator);
    details.ontoggle = () => pair.classList.toggle("show-offset", details.open);
    details.append(node("p", t(
      "Der türkise Rahmen zeigt den Ausschnitt. Die neun Kreise markieren die von Hand ausgewählten Stellen. Rechts liegen vier Helligkeitsspitzen nach Mittelung über 3 × 3 Pixel je 450 m auseinander. Ohne Glättung schwanken die Abstände. Ein regelmäßiges Gitter bleibt unbestätigt.",
      "The teal frame locates the crop. The nine circles mark spots selected by hand. On the right, four brightness peaks are 450 m apart after averaging over 3 × 3 pixels. The gaps vary without smoothing. A regular grid remains unconfirmed.")),
      links(["review/matrix.md", t("Messung und Gegenproben", "Measurements and controls (German)")]));
    box.append(details);
  }
  const arcTests = {
    "31cba070": {points:[[136,246],[179,186],[176,215],[159,234],[180,202],[145,205]], minimum:[19.6781,19.6781]},
    "48deed31": {points:[[95,50],[232,159],[182,155],[147,117],[206,159],[172,114]], minimum:[3.6478,2.4679]}
  };
  function showOffset(box, link, x, y, dx, dy, radius, note) {
    const {svg, overlay, controls} = comparisonLayer(box, link, t("Versatz anzeigen", "Show offset"));
    for (const [u, v, predicted] of [[x, y, false], [300+x, y, false], [300+x+dx, y+dy, true]]) {
      const ring = svg("circle");
      ring.setAttribute("cx", u + .5);
      ring.setAttribute("cy", v + .5);
      ring.setAttribute("r", radius);
      ring.setAttribute("stroke", predicted ? "var(--aqua)" : "white");
      if (!predicted) ring.setAttribute("stroke-dasharray", "4 3");
      overlay.append(ring);
    }
    controls.append(node("span", -dx+t(" px nach links · ", " px left · ")+dy+t(" px nach unten", " px down")));
    box.append(node("p", t(
      "Gestrichelt siehst du denselben Kartenpunkt, durchgezogen die Vorhersage aus dem umliegenden Gelände. Der Versatz belegt keine Bewegung. ",
      "Dashed circles mark the same map position. The solid circle shows the prediction from surrounding terrain. The offset does not establish motion. ")+note, "quiet"));
  }
  // Clockwise sector flags at 0° and 15°, then best control. Checked against B079-008-rims.json.
  const smallRings = {
    "cf238a89": {mean:["111111111111", "111111111111", 6], median:["111111111111", "111111111111", 6], shifts:[8,8,4]},
    "d34e958b": {mean:["101111111111", "101111110111", 7], median:["101111111111", "101111110111", 6], shifts:[8,7,3]},
    "0a2c0881": {mean:["011011000100", "010110000000", 7], median:["001110000100", "010110000000", 5]},
    "c19f2eff": {mean:["110000000011", "110000000011", 3], median:["110000000011", "100000000011", 4]},
    "2ba380e8": {
      mean:["000000000000","000000000000",6],median:["000000000000","000000000000",6],
      half: {mean:["111111111111","111111111111",6],median:["111111111111","111111111111",6]},
      second: {
        mean:["000000000000","000000000000",6],median:["000000000000","000000000000",5],
        half: {mean:["111111111111","111111111111",8],median:["111111111111","111111111111",9]}
      }
    },
    "a8064675": {mean:["001111100000", "011111100001", 5], median:["001110100000", "011110100000", 5]}
  };
  function ringDetail(box, row, sample) {
    const fig = node("figure", "", "rim-sample"), frame = node("div"), img = node("img");
    const svg = tag => document.createElementNS("http://www.w3.org/2000/svg", tag);
    const overlay = svg("svg"), controls = node("div", "", "radar-tools");
    const status = node("figcaption");
    img.src = "media/radar/"+(sample.shifts ? "B079-000" : "B079-008")+"-ring-"+row.id+".svg";
    img.width = img.height = 486;
    img.alt = row.window+t(" · Vergrößerung des kleinen hellen Saums im Linksblick",
      " · Enlarged view of the small bright rim in the left look");
    overlay.setAttribute("viewBox", "-40.5 -40.5 81 81");
    overlay.setAttribute("aria-hidden", "true");
    status.setAttribute("aria-live", "polite");
    controls.setAttribute("role", "group");
    controls.setAttribute("aria-label", t("Einteilung des Randes", "Rim divisions"));
    let angle = 0, method = "mean", half = false, secondary = false;
    const methods = node("div", "", "radar-tools");
    methods.setAttribute("role", "group");
    methods.setAttribute("aria-label", t("Helligkeitsmaß", "Brightness statistic"));
    const options = ["mean", "median"].map(key => {
      const btn = node("button", key === "mean" ? t("Mittelwert", "Mean") : "Median");
      btn.type = "button";
      btn.onclick = () => { method = key; show(angle || 1); };
      methods.append(btn);
      return btn;
    });
    const check = node("p", "", "quiet");
    const buttons = [t("Bild", "Image"), "0°", "15°"].map((label, mode) => {
      const btn = node("button", label);
      btn.type = "button";
      btn.onclick = () => show(mode);
      controls.append(btn);
      return btn;
    });
    const selectors = [];
    function pairOfButtons(label, labels, change) {
      const group = node("div", "", "radar-tools");
      group.setAttribute("role", "group");
      group.setAttribute("aria-label", label);
      for (const [i, text] of labels.entries()) {
        const btn = node("button", text);
        btn.type = "button";
        btn.onclick = () => { change(Boolean(i)); show(angle || 1); };
        group.append(btn);
      }
      selectors.push(group);
    }
    if (sample.half) {
      pairOfButtons(t("Prüfradius", "Test radius"),
        ["7–12 px", t("Zusatzprobe · 3,5–6 px", "Exploratory · 3.5–6 px")], value => { half = value; });
      pairOfButtons(t("Prüfmitte", "Test centre"),
        [t("Atlas", "Atlas"), t("Zweite Sichtung", "Second reading")], value => { secondary = value; });
    }
    function show(mode) {
      angle = mode;
      const reading = secondary ? sample.second : sample;
      const band = half ? reading.half : reading;
      selectors.forEach((group, i) => Array.from(group.children).forEach((btn, j) => {
        btn.setAttribute("aria-pressed", String(Boolean(j) === (i ? secondary : half)));
      }));
      options.forEach((b, i) => b.setAttribute("aria-pressed", String(i === (method === "mean" ? 0 : 1))));
      check.textContent = t("Beste der acht versetzten Kontrollen im schwächeren Durchgang",
        "Best of eight offset controls using the lower count")+" · "+band[method][2]+"/12";
      buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(mode === i)));
      overlay.replaceChildren();
      if (!mode) {
        status.textContent = t("Linksblick · 81 × 81 Pixel · 6,075 km breit. Mit 0° und 15° blendest du zwei Einteilungen desselben Bildes ein.",
          "Left look · 81 × 81 pixels · 6.075 km wide. Choose 0° or 15° to see two divisions of the same image.");
        return;
      }
      const sectors = band[method][mode-1];
      const marks = svg("g");
      if (sample.half) marks.setAttribute("transform",
        "translate("+(secondary ? -1 : 0)+" 0) scale("+(half ? 0.5 : 1)+")");
      overlay.append(marks);
      for (const radius of [4, 15, 21]) {
        const c = svg("circle");
        c.setAttribute("r", radius);
        marks.append(c);
      }
      const xy = degrees => [9.5*Math.cos(degrees*Math.PI/180), 9.5*Math.sin(degrees*Math.PI/180)].join(" ");
      for (let i=0; i<12; ++i) {
        const arc = svg("path"), start = (mode-1)*15 + i*30;
        arc.setAttribute("d","M "+xy(start+2)+" A 9.5 9.5 0 0 1 "+xy(start+28));
        arc.setAttribute("class", sectors[i] === "1" ? "bright" : "weak");
        marks.append(arc);
      }
      status.textContent = (sectors.split("1").length-1)+t(" von 12 Abschnitten sind heller als der Kern und das äußere Band. Türkis markiert diese Abschnitte. ",
        " of 12 sectors are brighter than the core and the outer band. These sectors are marked in turquoise. ")+
        (sectors.includes("0") ? t("Gestrichelte Abschnitte verfehlen die Bedingung.", "Dashed sectors fall short.") : "");
    }
    frame.append(img, overlay);
    fig.append(node("strong", t("Wie weit reicht der helle Rand?", "How far does the bright rim extend?")), frame, controls, methods, ...selectors, status);
    show(0);
    box.append(fig, check);
    if (sample.shifts) {
      box.append(node("p", t("Verschobene Mitte beim Mittelwert. Bei 1, 2 und 3 Pixeln je veränderter Achse bestehen ",
        "Shifting the centre with the mean test. At 1, 2 and 3 pixels along each shifted axis, the passing counts are ")+
        sample.shifts.map(k => k+"/8").join(" · ")+t(". Für einen zweiten Blick fehlen Daten.", ". No second look is available."), "quiet"));
    } else if (row.id === "2ba380e8") {
      box.append(node("p", t("Die beiden Prüfmitten liegen einen Pixel (75 m) auseinander. In der zweiten Sichtung liegt die Mitte weiter links. Beim ursprünglichen Radius von 7–12 Pixeln verfehlen beide den hellen Saum. Erst nach der Messung haben wir alle Radien halbiert. Das Ergebnis beschreibt den Kontrast im selben Bild.",
        "The two centres differ by one pixel (75 m). The second reading is farther left. Both miss the bright rim at 7–12 pixels. We halved all radii only after the original test. This measures contrast in the same image.")),
        node("p", t("In der künstlichen Gegenprobe besteht auch ein Kreis mit einer 60° breiten Lücke. Die Helligkeitsprobe allein kann also offenlassen, ob der Rand geschlossen ist.",
          "In a synthetic control even a circle with a 60° gap passes. The brightness test alone can leave rim closure unresolved.")),
        links(["survey/B079-016-calibration.md", t("Kontrolle mit offenen Bögen", "Open-arc controls (German)")]),
        links(["survey/B079-008-second.md", t("Beide Sichtungen", "Both readings (German)")],
          ["survey/B079-008-scale.json", t("Alle drei Größen", "All three scales")]));
    } else {
      box.append(node("p", t("Gegenprobe an einer offenen Form. Mindestens neun Abschnitte müssten bei beiden Drehungen heller sein.",
        "Open-shape control. At least nine sectors would have to be brighter at both rotations."), "quiet"));
    }
  }
  function track025(box) {
    const link = node("a"), image = node("img");
    link.href = image.src = "media/radar/B079-024-track.svg";
    image.width = 1024;
    image.height = 384;
    image.alt = t("Eine feine helle Linie steigt nach rechts an und kreuzt in der Mitte eine steile Kante.",
      "A faint bright line rises to the right and crosses a steep edge in the middle.");
    link.append(image);
    box.append(node("strong", t("Wie weit läuft die Spur geradeaus?", "How far does the trace run straight?")), link);
    const {svg, overlay} = comparisonLayer(box, link, t("Gerade prüfen", "Test straight line"));
    overlay.setAttribute("viewBox", "0 0 1024 384");
    // The middle 192 columns alone set the slope. Coordinates are pixel centres.
    const y = x => 192.5 - (x - 512.5) * 22 / 96;
    for (const [a, b, colour] of [[32.5,416.5,"white"], [416.5,608.5,"#ffc764"],
                                  [608.5,704.5,"var(--aqua)"], [704.5,992.5,"white"]]) {
      const line = svg("line");
      for (const [key, value] of Object.entries({x1:a, y1:y(a), x2:b, y2:y(b), stroke:colour}))
        line.setAttribute(key, value);
      line.setAttribute("stroke-width", "4");
      if (colour === "white") line.setAttribute("stroke-dasharray", "9 7");
      overlay.append(line);
    }
    box.append(node("p", t("Gold zeigt das Mittelstück, an dem die Gerade ausgerichtet wurde. Nur im türkis markierten Abschnitt direkt rechts davon ist die Spur kontrastreicher als alle acht parallelen Vergleichslinien. In den sieben gestrichelten Abschnitten gelingt das nicht. Der Gegenblick fehlt.",
      "Gold marks the central span used to fit the line. Only the turquoise section just to its right has higher contrast than all eight parallel controls. The seven dashed sections fall short. There is no opposite look."), "quiet"));
  }
  // Three GTDR rows per area, from the frozen cell-centre comparison in B233-136-water.json.
  function reliefLinks() {
    const refs = links(["survey/B187-296-relief.md", t("Bericht über das Relief", "Relief report (German)")],
      ["survey/B187-296-water.json", t("Pegel und Höhenzellen", "Levels and elevation cells")],
      ["survey/B187-296-profile.json", t("Vergleich der 52 Längengrade", "Compare all 52 longitudes")],
      ["survey/B187-296-distance.json", t("Richtungen und Abstände", "Directions and distances")]);
    const profile = node("a", t("Höhenprofil bei 310 m öffnen", "Open 310 m profile"));
    profile.href = "media/radar/B187-296-water.svg";
    refs.append(profile);
    return refs;
  }
  // Three measured GTDR rows at the same longitude. Horizontal positions are cell centres.
  function reliefTransect(panel, windowId, rows, options = {}) {
    const {firstColumn = 1934, topM = 5100, edges, jumps, start} = options;
    const n = rows.length/3, box = node("div", "", "relief-transect");
    const width = 560, step = width/n, x = i => (i+.5)*step, y = z => 12+(topM-z)*.026;
    const palette = ["#ffc17b", "#f0e2fa", "#9eb8ff"];
    const rowNames = [t("Nord", "North"), t("Mitte", "Middle"), t("Süd", "South")];
    const svg = (name, attrs = {}) => {
      const item = document.createElementNS("http://www.w3.org/2000/svg", name);
      for (const [k,v] of Object.entries(attrs)) item.setAttribute(k, v);
      return item;
    };
    const chart = svg("svg", {viewBox:"0 0 560 192", "aria-hidden":true});
    const sea = svg("rect", {x:0, width, fill:"#388b9e", opacity:.3});
    const waterline = svg("line", {x1:0, x2:width, stroke:"#60ebdf", "stroke-width":2});
    const cursor = svg("line", {y1:0, y2:192, stroke:"#fff", opacity:.75, "stroke-width":2});
    chart.append(sea, svg("line", {x1:0, x2:width, y1:y(0), y2:y(0), stroke:"#8291a3", "stroke-dasharray":"5 5"}));
    const cells = node("div", "", "relief-values");
    const points = palette.map((color, i) => {
      const data = rows.slice(i*n, (i+1)*n);
      const points = data.map((z,j) => x(j)+","+y(z)).join(" ");
      chart.append(svg("polyline", {points, stroke:color, "stroke-width":2.5, fill:"none"}));
      const dot = svg("circle", {r:5.5, fill:color, stroke:"#0d151e", "stroke-width":2});
      const col = node("div"), high = node("b"), state = node("span");
      col.style.color = color;
      col.append(node("span", rowNames[i]), high, state);
      cells.append(col);
      return {dot, data, high, state};
    });
    chart.append(waterline, cursor, ...points.map(p=>p.dot));
    const at = node("b"), readout = node("span"), heading = node("div", "", "relief-location");
    const slider = node("input");
    Object.assign(slider, {type:"range", min:"0", max:String(n-1), step:"1"});
    slider.setAttribute("aria-label", t("Längengrad im Höhenprofil", "Longitude along the profile"));
    const lon = i => (firstColumn+i+.5)*360/2048-180;
    const tile = i => edges ? edges.findIndex(edge => edge > i)-1 :
      Math.floor((lon(i)-159.90573208)*8/(169.09237318-159.90573208));
    const range = i => {
      const h = points.map(p=>p.data[i]);
      return Math.max(...h)-Math.min(...h);
    };
    const label = i => options.outside ? "V151-"+(240+tile(i)) : edges ? "V153-"+String(16+tile(i)).padStart(3,"0") : "V187-"+(296+tile(i));
    const cols = Array.from({length:n}, (_,i)=>i);
    const widest = indices => indices.reduce((a,b)=>range(a)>=range(b)?a:b);
    slider.value = start ?? widest(cols.filter(i=>label(i)===windowId));
    heading.append(at, readout);
    box.append(node("strong", t("Drei Höhen am selben Längengrad", "Three elevations at one longitude")),
      heading, chart, slider, cells);
    const adjacent = options.outside?.map((row, i) => {
      const col = node("div"), high = node("b");
      col.append(node("span", i ? t("Südlich", "South") : t("Nördlich", "North")), high);
      return {col, high, row};
    });
    if (adjacent) {
      const rim = node("div", "", "ridge-neighbours");
      rim.append(...adjacent.map(a=>a.col));
      box.append(node("p", t("Je eine Reihe außerhalb des Suchstreifens", "One row beyond each edge of the survey"), "quiet"), rim);
    }
    const jumpButtons = [];
    const margin = node("p", "", "relief-clearance");
    if (jumps) {
      const picker = node("div", "", "relief-jumps");
      picker.setAttribute("role", "group");
      picker.setAttribute("aria-label", t("Höhen vergleichen", "Compare elevations"));
      for (const [i, row, name] of jumps) {
        const button = node("button", name);
        button.type = "button";
        button.append(node("b", fmt(points[row].data[i])+" m"));
        button.onclick = () => { slider.value = i; inspect(); };
        picker.append(button);
        jumpButtons.push({button, i, row});
      }
      margin.setAttribute("aria-live", "polite");
      box.append(margin, picker, node("p", adjacent ? t(
        "Wähle die höchste Probe. Direkt südlich davon liegt das Gelände weitere 763 m höher. Die beiden äußeren Reihen zählen nur zum Vergleich.",
        "Select the highest probe. The next cell to its south rises another 763 m. Both outer rows are shown for comparison only.") : t(
        "Die Suche prüft 72 von 150 Zellmitten direkt. Springe von der höchsten Probe eine Spalte nach Osten zur höchsten Zelle. Sie liegt 140 m höher und zählt als Nachbar beim Reliefvergleich mit.",
        "The search samples 72 of 150 cell centres directly. Jump one column east from the highest probe to the highest cell. It rises another 140 m and contributes to the relief comparison as a neighbour.")));
    } else {
      const jump = node("button", t("Größter Höhenunterschied", "Largest elevation difference"));
      jump.type = "button";
      jump.onclick = () => { slider.value = widest(cols); inspect(); };
      box.append(jump);
    }
    box.append(node("p", t(
        "Ziehe den Regler von West nach Ost. Die drei Linien verbinden benachbarte Messpunkte. Nord und Süd liegen rund 37 km auseinander. Die gestrichelte Linie zeigt die Referenzhöhe, Türkis den Modellpegel.",
        "Drag from west to east. Lines connect adjacent samples. North and south are about 37 km apart. The dashed line marks zero elevation and turquoise shows the model water level."), "quiet"));
    panel.append(box);
    let level;
    function inspect() {
      const i = Number(slider.value);
      at.textContent = fmt(+Math.abs(lon(i)).toFixed(2))+(lon(i) < 0 ? "° W" : t("° O", "° E"))+" · "+label(i);
      readout.textContent = (jumps ? t("Spanne ", "Range ") : "Δ ")+fmt(range(i))+" m";
      cursor.setAttribute("x1", x(i));
      cursor.setAttribute("x2", x(i));
      const notes = [];
      for (const [j,p] of points.entries()) {
        const h = p.data[i];
        p.dot.setAttribute("cx", x(i));
        p.dot.setAttribute("cy", y(h));
        p.high.textContent = fmt(h)+" m";
        p.state.textContent = level !== null && h < level ? t("Wasser","Water") : "Land";
        notes.push(rowNames[j]+" "+p.high.textContent+" "+p.state.textContent);
      }
      for (const p of adjacent || []) {
        const height = hydro.z[2048*p.row+firstColumn+i];
        p.high.textContent = height === -32768 ? "—" : fmt(height)+" m";
        notes.push(p.col.firstChild.textContent+" "+p.high.textContent);
      }
      if (jumps) {
        const low = Math.min(...points.map(p => p.data[i]));
        const gap = level === null ? t("Wasser aus", "Water off") :
          fmt(Math.abs(Math.round(low-level)))+(low<level?t(" m unter dem Pegel", " m below the waterline"):
            t(" m über dem Pegel", " m above the waterline"));
        margin.textContent = t("Tiefste Zelle hier ", "Lowest cell here ")+fmt(low)+" m · "+gap;
        const active = jumpButtons.find(b => b.i === i);
        jumpButtons.forEach(b => b.button.setAttribute("aria-pressed", String(b === active)));
        points.forEach((p, j) => p.high.parentElement.classList.toggle("relief-focus", j === active?.row));
        notes.push(gap);
      }
      slider.setAttribute("aria-valuetext", at.textContent+" · "+notes.join(", "));
    }
    slider.oninput = inspect;
    return current => {
      level = current;
      const row = level === null ? 192 : y(level);
      const top = Math.max(0, Math.min(192, row));
      sea.setAttribute("y", top);
      sea.setAttribute("height", 192-top);
      waterline.setAttribute("y1", top);
      waterline.setAttribute("y2", top);
      waterline.setAttribute("visibility", level === null || row < 0 || row > 192 ? "hidden" : "visible");
      inspect();
    };
  }
  // Three GTDR rows per area. Check against the frozen water receipts in research/survey.
  function equatorEdge(panel) {
    // The preselected V151-321 centre is in the last row of the strip.
    const wrap = node("div", "", "terrain-edge");
    const toggle = node("button");
    toggle.type = "button";
    const grid = node("div", "", "edge-grid");
    const report = node("p", "", "quiet");
    report.setAttribute("aria-live", "polite");
    wrap.append(node("strong", t("Eine einzelne Wasserzelle?", "A single wet cell?")),
      node("p", t("V151-321 · Stelle 320 m ein. Die Mitte liegt jetzt unter dem Modellpegel. Was liegt direkt südlich am Rand des Profils?",
        "V151-321 · Set the depth to 320 m. The centre now lies below the model level. What lies just beyond the southern edge of the strip?")),
      grid, toggle, report);
    panel.append(wrap);
    const cells = Array.from({length: 9}, (_, i) => {
      const z = hydro.z[2048*(504+Math.floor(i/3))+1992+i%3];
      const el = node("div"), state = node("span");
      el.append(node("b", fmt(z)+" m"), state);
      grid.append(el);
      return {z, el, state};
    });
    let expanded = false;
    function draw(level) {
      toggle.setAttribute("aria-expanded", String(expanded));
      toggle.textContent = expanded ? t("Südrand ausblenden", "Hide southern row") : t("Südrand zeigen", "Show southern row");
      let wet = 0;
      cells.forEach(({z, el, state}, i) => {
        el.hidden = !expanded && i >= 6;
        const water = level !== null && z < level;
        el.className = water ? "wet" : "dry";
        state.textContent = water ? t("Wasser", "Water") : t("Land", "Land");
        if (i !== 4 && !el.hidden && water) wet++;
      });
      const n = expanded ? 8 : 5;
      report.textContent = t("Nachbarn unter dem Pegel · "+wet+" von "+n+". Die Zahlen im Raster sind Geländehöhen.",
        "Neighbours below the water level · "+wet+" of "+n+". Grid values show elevation.") +
        (expanded ? t(" Die untere Zeile liegt außerhalb der 147 Profilzellen.", " The bottom row is outside the 147 cells in the strip.") : "");
    }
    toggle.onclick = () => { expanded = !expanded; draw(hydro.state().level); };
    return draw;
  }

  function equatorLinks() {
    return links(["survey/B151-320.md", t("Bericht zum Äquator", "Equatorial report (German)")],
      ["survey/B151-320-water.json", t("Alle elf Pegelwechsel", "All eleven transitions")],
      ["survey/B151-320-readings.json", t("Beide Bildlesungen", "Both readings")],
      ["survey/B151-320-distance.json", t("Richtungen und Abstände", "Directions and distances")]);
  }


  function coastContacts(panel, control, northern) {
    // Row and column in the 2048-wide height grid, including neighbours outside the strip.
    const north = northern ? 195 : control ? 593 : 636;
    const examples = northern ?
      [[198,212,"V052-019",320], [195,255,"V052-023",60],
       [195,261,"V052-023",70], [198,250,"V052-022",90]] : control ?
      [[593,319,"V180-049"], [595,332,"V180-051"], [595,309,"V180-048"], [595,325,"V180-050"]] :
      [[636,710,"V194-106"], [638,713,"V194-106"], [638,726,"V194-108"]];
    const wrap = node("div", "", "terrain-edge coast-contacts");
    const picker = node("div", "", "contact-picker");
    const caption = node("p", "", "quiet"), grid = node("div", "", "edge-grid");
    const report = node("p", "", "quiet");
    report.setAttribute("aria-live", "polite");
    let active = 0;
    const reveal = node("button");
    let includeRim = false;
    if (control || northern) picker.classList.add("matched-pairs");
    if (northern) {
      wrap.classList.add("northern-edge");
      reveal.type = "button";
      reveal.onclick = () => { includeRim = !includeRim; draw(hydro.state().level); };
    }
    const labels = northern ? examples.map(([y,x,id,depth]) =>
      hydro.z[2048*y+x]+" m · "+t("bei ", "at ")+depth+" m") : control ?
      [t("364 m · West", "364 m · West"), t("364 m · Ost", "364 m · East"),
        t("831 m · West", "831 m · West"), t("831 m · Ost", "831 m · East")] :
      [t("825 m · Start", "825 m · Start"), t("817 m · West", "817 m · West"),
      t("817 m · Ost", "817 m · East")];
    const buttons = labels.map((label, i) => {
      const btn = node("button", label);
      btn.type = "button";
      btn.onclick = () => {
        active = i;
        if (northern) hydro.setDepth(examples[i][3]);
        draw(hydro.state().level);
      };
      picker.append(btn);
      return btn;
    });
    const cells = Array.from({length: 9}, () => {
      const el = node("div"), height = node("b"), state = node("span");
      el.append(height, state);
      grid.append(el);
      return {el, height, state};
    });
    if (northern) {
      wrap.append(node("strong", t("Eine einzelne Wasserzelle?", "One isolated wet cell?")),
        node("p", t("Wähle eine Höhe. Der Regler springt zum ersten Schritt, bei dem die Mitte unter dem Pegel liegt. Blende dann die Nachbarn jenseits der Profilkante ein.",
          "Choose an elevation to set the first step at which the centre goes under water. Then reveal the neighbours beyond the edge of the strip.")),
        picker, caption, grid, reveal, report);
    } else wrap.append(node("strong", t("Gleiche Höhe, andere Nachbarn", "Same elevation, different neighbours")),
      node("p", control ? t(
        "Vergleiche bei 100 m die beiden Zellen auf 364 m Höhe. Im Westen ist die Mitte von trockenem Gelände umgeben. Bei 120 m bekommt sie einen nassen Nachbarn. Probiere das zweite Paar bei 310 m.",
        "At 100 m compare the two cells at 364 m elevation. The western one is surrounded by dry cells. At 120 m one neighbour is submerged. Try the second pair at 310 m.") :
        t("Stelle 310 m ein und vergleiche die beiden 817 m hohen Zellen. Wechsle dann auf 320 m. Was passiert nördlich der westlichen Zelle?",
        "Set 310 m and compare the two cells at 817 m. Then try 320 m. What changes north of the western cell?")),
      picker, caption, grid, report);
    panel.append(wrap);
    function draw(level) {
      buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(i === active)));
      const [y, x, id] = examples[active];
      caption.textContent = id+" · "+t("Höhen in Metern. Die "+(y === north ? "obere" : "untere")+" Reihe liegt außerhalb des Profils.",
        "Elevations in metres. The "+(y === north ? "top" : "bottom")+" row is outside the strip.");
      grid.classList.toggle("north-edge", y === north);
      if (northern) {
        caption.textContent = id+" · "+t("Höhen in Metern. Gestrichelte Felder liegen außerhalb des Profils.",
          "Elevations in metres. Dashed cells lie outside the strip.");
        reveal.textContent = includeRim ? t("Nur Profil zeigen", "Show strip only") :
          t("Nachbarn einblenden", "Reveal neighbours");
        reveal.setAttribute("aria-pressed", String(includeRim));
      }
      let direct = 0, diagonal = 0, visible = 0;
      cells.forEach(({el, height, state}, i) => {
        const row = y-1+Math.floor(i/3), col = x-1+i%3;
        const outside = northern && (row < 195 || row > 198 || col < 175 || col > 261);
        if (outside && !includeRim) {
          el.className = "rim hidden-rim";
          height.textContent = "···";
          state.textContent = t("Rand", "Edge");
          return;
        }
        const z = hydro.z[2048*row+col];
        const missing = z === -32768;
        const water = !missing && level !== null && z < level;
        el.className = missing ? "missing" : water ? "wet" : "dry";
        if (outside) el.classList.add("rim");
        if (i !== 4 && !missing) visible++;
        height.textContent = missing ? "—" : fmt(z)+" m";
        state.textContent = missing ? t("Lücke", "Gap") : water ? t("Wasser", "Water") : t("Land", "Land");
        if (water && i !== 4) {
          if (i%2) direct++;
          else diagonal++;
        }
      });
      if (northern) {
        report.textContent = t("Nachbarn unter dem Pegel · ", "Neighbours below the water level · ")+
          (direct+diagonal)+" / "+visible;
        return;
      }
      report.textContent = t("Nachbarn unter dem Pegel · "+direct+" von 4 an einer Kante und "+diagonal+" von 4 an einer Ecke.",
        "Neighbours below the water level · "+direct+" of 4 across an edge and "+diagonal+" of 4 across a corner.");
    }
    return draw;
  }

  function darkGrid(box, id) {
    // Display all five highland examples and both complete northern grids.
    const northern = ["V052-018", "V052-023"].includes(id);
    if (!northern && !["V166-280", "V166-285", "V166-286", "V166-287"].includes(id)) return;
    const details = node("details", "", "second-reading grid-forecast");
    details.append(node("summary", t("Die dritte Punktreihe testen", "Test the third row of dots")),
      node("p", t("Zwei Reihen legen die dritte fest. Verschiebe nur die letzte Reihe. Wie viele dunkle Punkte bleiben am erwarteten Platz?",
        "Two rows predict the third. Shift just the last row. How many dark points still match?")));
    box.append(details);
    details.addEventListener("toggle", async () => {
      try {
        const response = await fetch(northern ? "media/radar/B052-016-grids.json" : "media/radar/B166-280-grids.json");
        if (!response.ok) throw Error();
        const fields = (await response.json()).fields[id];
        const canvas = node("canvas"), ctx = canvas.getContext("2d");
        canvas.width = canvas.height = 512;
        canvas.setAttribute("role","img");
        const controls = node("div", "", "radar-tools"), report = node("p");
        report.setAttribute("aria-live","polite");
        let index = 0, mode = 0, marked = true;
        function button(label, action) {
          const btn = node("button",label);
          btn.type = "button";
          btn.onclick = () => { action(); draw(); };
          controls.append(btn);
          return btn;
        }
        const samples = fields.length > 1 ? fields.map((_,i) =>
          button(t("Stelle ","Site ")+(i+1), () => { index=i; mode=0; })) : [];
        const modes = [t("Vorhersage","Prediction"), t("Versatz −","Shift −"),t("Versatz +","Shift +")]
          .map((label,i) => button(label, () => { mode=i; }));
        const toggle = button(t("Marken","Markers"), () => { marked=!marked; });
        function draw() {
          samples.forEach((b,i) => b.setAttribute("aria-pressed", String(i===index)));
          modes.forEach((b,i) => b.setAttribute("aria-pressed", String(i===mode)));
          toggle.setAttribute("aria-pressed",String(marked));
          const field = fields[index], points = field.trials[mode];
          const dn = Array.from(atob(field.dn),c=>c.charCodeAt(0));
          const lo = Math.min(...dn), span = Math.max(1,Math.max(...dn)-lo);
          dn.forEach((d,i) => {
            const v = Math.round(255*(d-lo)/span);
            ctx.fillStyle = "rgb("+v+","+v+","+v+")";
            ctx.fillRect(i%32*16,Math.floor(i/32)*16,16,16);
          });
          if (marked) points.forEach(([x,y,hit],j) => {
            ctx.beginPath();
            ctx.arc(16*x+8,16*y+8,21,0,Math.PI*2);
            ctx.lineWidth=7;
            ctx.strokeStyle="#121315";
            ctx.stroke();
            ctx.lineWidth=4;
            ctx.strokeStyle=hit ? "#92f2d9" : "#ffad68";
            ctx.stroke();
            if (j>=6) {
              ctx.fillStyle=ctx.strokeStyle;
              ctx.fillRect(16*x+4,16*y+31,8,8);
            }
          });
          const hits = points.filter(p => p[2]).length;
          const exact = points.filter(p => p[2]===2).length;
          const row = points.slice(6).filter(p => p[2]).length;
          report.textContent = hits+" / 9 · "+t("davon "+exact+" exakt · letzte Reihe ",exact+" exact · last row ")+row+" / 3";
          canvas.setAttribute("aria-label",id+" · "+modes[mode].textContent+" · "+report.textContent);
        }
        details.append(canvas,controls,report,
          node("p",t("Linksblick · 2,4 km Breite. Türkis zählt auch Nachbarn bis ein Pixel je Achse. Orange zeigt Lücken im Muster. Die drei kleinen Quadrate kennzeichnen die letzte Reihe.",
            "Left look · 2.4 km across. Teal includes neighbours within one pixel per axis. Orange marks a miss. Small squares identify the last row."),"quiet"),
          node("p", northern ? t("Zwei dunkle Raster treffen alle neun Stellen. Auch beide verschobenen Suchen finden jeweils zwei vollständige Raster. Der Rechtsblick fehlt. Die Strecke zwischen Pixelmitten beträgt 75 m.",
            "Two dark grids match all nine points. Both shifted searches also find two full grids each. The right look is missing. Pixel centres are 75 m apart.") : t("Im gesamten Paket erreichen 5 von 1.460 Vorhersagen mindestens acht Punkte. Bei beiden Verschiebungen sind es jeweils 11. Der Rechtsblick fehlt.",
            "Across the batch, 5 of 1,460 predictions reach at least eight points. Each shifted control reaches 11. The right look is missing.")),
          links([northern ? "review/runs/predict/B052-016-cbab2038eba78373.json" : "review/runs/predict/B166-280-cbab2038eba78373.json",t("Alle Messwerte","All measurements")]));
        draw();
      } catch {
        details.append(node("p", t("Der Ausschnitt konnte nicht geladen werden.", "Could not load the crop.")));
      }
    }, {once:true});
  }

  function dryTemplate(box) {
    const panel = node("div", "", "control-template");
    panel.append(node("strong", t("Bleibt das Quadrat im zweiten Bild?", "Does the square survive a second look?")),
      node("p", t("Im Linksblick erreicht eine 1,5 km breite Schablone 0,65517. Das Stereomosaik ergibt am selben Ort 0,13037. Dort bleiben alle 25 geprüften Lagen unter 0,65.",
        "A 1.5 km template scores 0.65517 in the left look and 0.13037 in the stereo mosaic. All 25 positions in stereo stay below 0.65.")));
    for (const [name, size, label] of [["context",25,"18"],["detail",100,t("4,5","4.5")]]) {
      const sample = node("div", "", "dry-sample");
      const link = southernImage(name, 600, 300, t(
        "Links der Linksblick, rechts das Stereomosaik. Jede Hälfte zeigt "+label+" km.",
        "Left look on the left, stereo mosaic on the right. Each half spans "+label+" km."), "V166-287");
      sample.append(link);
      sampleOverlay(sample, link, t("Schablone zeigen", "Show template"),
        [[150,150,size,14.13],[450,150,size,14.13]]);
      sample.querySelector(".radar-tools").append(node("span", label+t(" km je Bild", " km per view")));
      panel.append(sample);
    }
    panel.append(node("p", t("Links der Linksblick, rechts das Stereomosaik. Die langen hellen Rippen laufen aus der Schablone hinaus. Die untere Zeile zeigt die Mitte vierfach vergrößert.",
      "Left look on the left, stereo mosaic on the right. The long bright ridges extend outside the template. The lower row enlarges the centre four times."), "quiet"),
      links(["survey/B166-280-hit.json", t("54 Varianten nachprüfen", "Check 54 variants")],
        ["survey/B166-280-controls.json", t("Messstellen", "Measured locations")]));
    box.append(panel);
  }

  function northernSpot(box, link) {
    // Simplified 50% contour, sigma = 4 px. Display in image-edge coordinates.
    const {svg, overlay, controls} = comparisonLayer(box, link, t("Umriss", "Outline"));
    controls.classList.add("spot-models");
    const outline = svg("polygon");
    outline.setAttribute("points", "173.5,93.5 143.5,110.5 131.5,124.5 126.5,125.5 115.5,140.5 115.5,151.5 122.5,160.5 127.5,178.5 138.5,183.5 144.5,191.5 149.5,193.5 157.5,189.5 166.5,190.5 183.5,199.5 191.5,206.5 199.5,206.5 204.5,204.5 227.5,179.5 230.5,173.5 229.5,164.5 239.5,148.5 239.5,143.5 230.5,131.5 230.5,117.5 220.5,113.5 205.5,96.5 190.5,97.5 181.5,93.5");
    outline.setAttribute("stroke", "var(--aqua)");
    overlay.append(outline);
    const [cx, cy] = [179.4829, 148.4483];
    const label = node("p", "", "quiet");
    label.setAttribute("aria-live","polite");
    const modes = [
      [t("Quadrat", "Square"), 7.4041, 7.4041, 24, 926],
      [t("Kreis", "Circle"), 8.3547, 8.3547, 0, 620],
      [t("Ellipse", "Ellipse"), 8.8434, 7.8929, 176, 526]
    ];
    const toggle = controls.firstElementChild;
    const entries = modes.map(([name, w, h, angle, missed],i) => {
      const button = node("button", name);
      button.type = "button";
      button.setAttribute("aria-pressed","false");
      const shape = svg(i === 0 ? "rect" : "ellipse");
      const rx = w / .15, ry = h / .15;
      const attrs = i === 0 ? {x:-rx, y:-ry, width:2*rx, height:2*ry} : {cx:0,cy:0,rx,ry};
      for (const [k,v] of Object.entries(attrs)) shape.setAttribute(k,v);
      shape.setAttribute("transform", "translate("+cx+" "+cy+") rotate("+angle+")");
      shape.setAttribute("stroke", "#ffd097");
      shape.setAttribute("stroke-dasharray", "5 3");
      shape.style.display = "none";
      overlay.append(shape);
      controls.append(button);
      button.onclick = () => select(i);
      return {button, shape, missed, name};
    });
    function select(index) {
      const show = index !== null;
      link.classList.toggle("show-offset", show);
      toggle.setAttribute("aria-pressed", String(show));
      entries.forEach(({button,shape},i) => {
        button.setAttribute("aria-pressed", String(i===index));
        shape.style.display = i===index ? "" : "none";
      });
      const chosen = entries[index];
      label.textContent = chosen ? chosen.name+" · "+t(chosen.missed+" von 9.746 dunklen Pixeln liegen außerhalb.",
        chosen.missed+" of 9,746 dark pixels fall outside.") :
        show ? t("Türkis zeigt die geglättete Außenkante.", "Teal traces the smoothed outer edge.") :
          t("Wähle eine Form zum Vergleichen.", "Choose a shape to compare.");
    }
    toggle.onclick = () => select(link.classList.contains("show-offset") ? null : -1);
    select(null);
    box.append(label, node("strong", t("Wie eckig ist der Fleck?", "How square is this patch?")),
      node("p", t("Beide Bildlesungen trafen denselben Pixel. Die Ellipse passt bei allen neun Einstellungen besser als das Quadrat. Die gestrichelten Formen haben denselben Mittelpunkt und dieselbe Fläche. Die Zahl gilt für die mittlere Einstellung.",
        "Both readers picked the same pixel. The ellipse fits better than the square at all nine settings. Dashed shapes share a centre and area. Counts refer to the middle setting.")),
      links(["survey/B052-016-dark.json",t("Sechs Formen im Vergleich","Compare six shapes")]));
  }

  function isRidge151(id) {
    return /^V151-24[0-7](?:-[LR]\d*)?$/.test(id);
  }

  function forkProfile(box, link) {
    // B151-240-fork.json, 15 DN prominence. Both crops start at raster index (903,62).
    const {svg, overlay} = comparisonLayer(box, link, t("Vier Messlinien zeigen", "Show four profiles"));
    for (const dx of [0,300]) {
      for (const y of [113.5,133.5,153.5,173.5]) {
        const line = svg("path");
        line.setAttribute("d", "M"+(97.5+dx)+" "+y+"h120");
        line.setAttribute("stroke", "white");
        line.setAttribute("stroke-width", "1.25");
        line.setAttribute("stroke-dasharray", "3 4");
        overlay.append(line);
      }
      for (const [x,y,colour] of [[131.5,113.5,"var(--aqua)"],[dx ? 175.5 : 173.5,173.5,"#ffcf8a"]]) {
        const ring = svg("circle");
        ring.setAttribute("cx", dx+x);
        ring.setAttribute("cy", y);
        ring.setAttribute("r", "7");
        ring.setAttribute("stroke", colour);
        overlay.append(ring);
      }
    }
    box.append(node("strong", t("Die Gabel aus zwei Blickrichtungen", "The fork in opposite radar looks")),
      node("p", t("Oben im türkisen Kreis liegt links eine helle Spitze und rechts ein dunkler Einschnitt am selben Ort. Unten im goldenen Kreis liegen zwei dunkle Stellen fast genau übereinander. Die übrigen Linien zeigen, wie schnell die Ähnlichkeit abreißt.",
        "The upper teal circle marks a bright peak in the left image and a dark notch at the same spot on the right. In the lower gold circle two dark spots nearly coincide. The other lines show how quickly the match fades.")),
      node("p", t("Die vier Messlinien wurden nach der Sichtung gewählt. Bei 15 Graustufen Mindestkontrast und zwei Pixeln Toleranz finden auch verschobene Linien mindestens so viele Treffer.",
        "The four profiles were chosen after inspection. At a minimum prominence of 15 grey levels and a tolerance of two pixels, shifted profiles yield at least as many matches."), "quiet"),
      links(["survey/B151-240-fork.json",t("Messwerte der Gabel", "Fork measurements")]));
  }

  function ridgeProfile(box, id) {
    if (id === "V151-240") {
      const pair = southernImage("A4", 768, 384, t("A4 aus zwei Richtungen. Die gebogenen Rippen ziehen durch beide je 28,8 km breiten Aufnahmen.",
        "A4 from both radar directions. Curved ridges cross each 28.8 km wide image."), "B151-240");
      box.append(node("strong", t("Zwei Abstände in beiden Blicken", "Two spacings in both looks")), pair,
        node("p", t("Im Feld oben rechts wiederholt sich die Radarhelligkeit nach 4,350 und 4,425 km in zwei verschiedenen Richtungen. Das Muster bleibt in drei von 81 überlappenden Ausschnitten stabil. In den sieben weiteren Fenstern besteht es in keinem von 75 prüfbaren Feldern.",
          "In the upper-right field, radar brightness repeats at 4.350 and 4.425 km in two different directions. The pattern holds in three of 81 overlapping crops. None of the 75 usable fields in the other seven windows passes the same test.")),
        links(["survey/B151-240-transfer.json",t("Die festen Abstände nachprüfen","Check the fixed spacings")]));
    }
    if (id === "V151-242") {
      const pair = southernImage("Right-peak", 600, 300, t("Links der Rechtsblick auf helle Rippen, rechts dieselbe Stelle aus dem Linksblick. Je 22,5 km breit.",
        "Right-looking radar on the left and left-looking radar on the right, each spanning 22.5 km."), id);
      box.append(node("strong",t("Eine Form zwischen langen Rippen", "A shape between long ridges")),pair);
      sampleOverlay(box,pair,t("Schablone zeigen","Show template"),[[150.5,263.58,24.725,56.412],[450.5,263.58,24.725,56.412]]);
      box.append(node("p",t("Mit 0,68541 übersteigt die Form im Rechtsblick die Schwelle von 0,65. Nur eine von 81 Varianten erreicht diese Schwelle. Im Gegenbild erzielt dieselbe Schablone 0,01524. Die Rippen setzen sich außerhalb des Quadrats fort.",
        "At 0.68541 the shape exceeds the 0.65 threshold in the right look. Only one of 81 variants reaches that threshold. The same template scores 0.01524 in the opposite look. The ridges continue outside the square.")),
        links(["survey/B151-240-refine.json",t("Feinprüfung","Refinement results")]));
    }
    waterComparison(box, id.slice(0,8));
    box.append(links(["survey/B151-240.md", t("Bericht zur Hochlage", "Highland report (German)")],
      ["survey/B151-240-water.json", t("Höhen und Nachbarreihen", "Elevations and adjacent rows")],
      ["survey/B151-240-rows.json", t("Die vierte Punktreihe", "The fourth row")],
      ["survey/B151-240-bridge.json", t("Netz mit und ohne Lückenschluss", "Network with and without bridging")]));
  }

  function isPolar298(id) {
    return /^V298-0(1[6-9]|2[0-3])(?:-[LR]\d*)?$/.test(id);
  }

  function polarProfile(box, id) {
    waterComparison(box, id.slice(0, 8));
    const detail = node("details", "", "second-reading polar-cells");
    detail.append(node("summary", t("Zwei geschlossene Linien im Radarbild", "Two closed outlines in the radar image")),
      node("p", t("Links V298-017, rechts V298-021. Die Bildmitten liegen auf schrägen, stark gekörnten Bändern. Jeder Ausschnitt zeigt 7,2 × 7,2 km.",
        "V298-017 on the left, V298-021 on the right. Both centres lie on grainy diagonal bands. Each panel spans 7.2 × 7.2 km.")));
    const photo = node("img"), source = "media/radar/B298-016-cells.svg";
    photo.src = source;
    photo.alt = t("Zwei körnige Radarstreifen mit je einer kleinen geschlossenen Kontur in der Mitte.",
      "Two grainy radar strips, each with a small closed outline at its centre.");
    photo.width = 776;
    photo.height = 384;
    const tools = node("div", "", "radar-tools");
    const toggle = node("button", t("Helle Linien nachzeichnen", "Trace bright lines"));
    toggle.type = "button";
    toggle.setAttribute("aria-pressed", "false");
    toggle.onclick = () => {
      const on = toggle.getAttribute("aria-pressed") !== "true";
      toggle.setAttribute("aria-pressed", String(on));
      photo.src = source+(on ? "#lines" : "");
    };
    tools.append(toggle);
    const gallery = node("a", t("Linkes Bild in der Galerie öffnen ↗", "Open the left image in the gallery ↗"));
    gallery.href = t("aufnahmen.html", "images.html")+"?image=9dc83aa5e5a0d89c&net=1";
    detail.append(photo, tools, node("p", t(
      "Die hellen Linien umschließen links 59, rechts 51 Bildpunkte. Keine Fläche teilt sich einen längeren Rand mit einer zweiten. Bei gröberer Auflösung öffnet sich die linke Kontur in allen vier getesteten Rasterlagen. In der verkleinerten Galerie können die Linien deshalb anders aussehen.",
      "Bright lines enclose 59 pixels on the left and 51 on the right. Neither shares a long edge with a second cell. At coarser resolution the left outline opens in all four grid positions tested. The smaller gallery preview may show different lines.")), gallery);
    box.append(detail);
    box.append(links(["survey/B298-016.md", t("Bericht zur Südpolarregion", "South polar report (German)")],
      ["survey/B298-016-water.json", t("Höhen und Stichprobe", "Elevations and samples")],
      ["survey/B298-016-controls.json", t("Punktgitter", "Point grids")],
      ["survey/B298-016-network.json", t("Netzsuche im Originalraster", "Network in the original grid")]));
  }

  function polarRim(panel) {
    // Direct 3 × 3 samples projected from the eight windows to registered GTDR indices.
    const probes = [516,527,537,548,559,569,580,591,601,612,623,633,
      644,655,665,676,687,697,708,719,729,740,750,761];
    const get = (r,c) => hydro.z[2048*r+c];
    const sample = [959,960,961].flatMap(r => probes.map(c => get(r,c)));
    const block = node("div", "", "polar-rim");
    const result = node("p", "", "polar-sample");
    result.setAttribute("aria-live","polite");
    block.append(result, node("strong", t("V298-021 · Am Südrand", "V298-021 · Southern edge")),
      node("p", t("Vergleiche zehn Höhen in Metern mit ihren Nachbarn direkt südlich der Suchgrenze. Der weiße Rahmen in der Zahlenreihe markiert eine Stichprobe.",
        "Compare ten elevations in metres with their neighbours just south of the survey boundary. The white frame in the row of numbers marks a direct sample."), "quiet"));
    const rows = [961,962].map((r, index) => {
      const row = node("div", "", "polar-row");
      const heading = node("div", "", "polar-title");
      const name = index ? t("Außerhalb", "Outside") : t("Im Suchstreifen", "Inside strip");
      const count = node("span");
      heading.append(node("span", name), count);
      block.append(heading, row);
      const cells = Array.from({length:10}, (_,i) => {
        const col = 679+i, h = get(r,col), probe = !index && probes.includes(col);
        const item = node("span", h === -32768 ? "—" : String(h), probe ? "polar-probe" : "");
        row.append(item);
        return {item, h, probe};
      });
      return isDry => {
        let n = 0, valid = 0;
        for (const {item, h, probe} of cells) {
          const missing = h === -32768;
          valid += !missing;
          n += isDry(h);
          item.dataset.state = missing ? "gap" : isDry(h) ? "dry" : "wet";
          const state = missing ? t("Datenlücke", "Missing") :
            fmt(h)+" m · "+(isDry(h) ? "Land" : t("Wasser","Water"));
          item.title = state+(probe ? t(" · Stichprobe", " · Sample") : "");
          item.setAttribute("aria-label", item.title);
        }
        count.textContent = n+" / "+valid+t(" trocken"," dry");
      };
    });
    panel.append(block);
    return level => {
      const isDry = h => h !== -32768 && (level === null || h >= level);
      result.textContent = t("Trocken in der Stichprobe · ", "Dry in the direct sample · ")+
        sample.filter(isDry).length+" / "+sample.filter(h => h !== -32768).length+
        (level === null ? "" : t(" · Modellpegel ", " · Model level ")+fmt(Math.round(level*10)/10)+" m");
      rows.forEach(update => update(isDry));
    };
  }

  function isHighland153(id) {
    return /^V153-0(1[6-9]|2[0-3])(?:-[LR]\d*)?$/.test(id);
  }

  function highlandTerms(id) {
    if (isRidge151(id)) return t(" B151-240 Hochland Wasser Land Punktreihe", " B151-240 highland water land points");
    if (isPolar298(id)) return t(" B298-016 Südpol Wasser Land Südrand Netz", " B298-016 South pole water land rim network");
    return isHighland153(id) ? t(" B153-016 Äquator Hochland Höhenprofil Wasser Land Stichprobe Gitter",
      " B153-016 equator highland elevation profile water land probe grid") : "";
  }

  function chainProfile(box, link, row) {
    // Native x columns from B153-016-chain.json, fixed transect at dy = 0.
    const left = [755,766,790,854,889,952,984,1001,1029,1040,1061,1087,1100,1113,1165];
    const right = [751,801,837,894,912,959,993,1070,1156];
    const levels = [
      [10, left, right],
      [15, [766,790,854,889,984,1001,1040,1061,1087,1100,1113], [751,837,959,1070,1156]],
      [20, [766,790,854,984,1001,1040,1061,1087,1100,1113], [959]]
    ];
    const {svg, overlay, controls} = comparisonLayer(box, link, t("Messlinie", "Transect"));
    const toggle = controls.firstElementChild;
    const label = node("p", "", "quiet");
    label.setAttribute("aria-live","polite");
    const firstLeft = row.id === "56ebe929";
    const x0 = row.x - 150, y0 = row.y - 150;
    const height = x => 545 - (x - 730)*265/520;
    const buttons = levels.map(([threshold]) => {
      const button = node("button", threshold+" DN");
      button.type = "button";
      controls.append(button);
      return button;
    });
    function set(i) {
      const [threshold, l, r] = levels[i];
      buttons.forEach((b,j) => b.setAttribute("aria-pressed", String(j === i)));
      overlay.replaceChildren();
      for (const [j, points] of (firstLeft ? [l,r] : [r,l]).entries()) {
        const base = 300*j, colour = points === l ? "var(--aqua)" : "#ffcf8a";
        const line = svg("path");
        line.setAttribute("d", "M"+base+" "+(height(x0-.5)-y0+.5)+"l300 "+(-300*265/520));
        line.setAttribute("stroke", colour);
        line.setAttribute("stroke-dasharray", "4 4");
        line.setAttribute("stroke-width", "1.5");
        overlay.append(line);
        for (const x of points) {
          if (x < x0 || x >= x0+300) continue;
          const ring = svg("circle");
          ring.setAttribute("cx", base + x - x0 + .5);
          ring.setAttribute("cy", Math.round(height(x)) - y0 + .5);
          ring.setAttribute("r", "5");
          ring.setAttribute("stroke", colour);
          overlay.append(ring);
        }
      }
      label.textContent = t("Gesamte Linie · "+threshold+" DN · Linksblick "+l.length+" (türkis), Rechtsblick "+r.length+" (gold). Hier siehst du einen Ausschnitt.",
        "Full transect · "+threshold+" DN · Left look "+l.length+" (turquoise), right look "+r.length+" (gold). Only part of the line is shown.");
    }
    buttons.forEach((b,i) => { b.onclick = () => {
      set(i);
      if (!link.classList.contains("show-offset")) toggle.click();
    }; });
    set(1);
    box.append(node("strong", t("Wie gleichmäßig ist die Kette?", "How regular is the chain?")), label,
      node("p", t("Die Kreise zeigen dunkle Stellen auf einer 43,77 km langen Geraden. Erhöhe die Kontrastschwelle, um schwache Stellen auszublenden. Bei keiner der drei Schwellen trifft ein Kreis im anderen Blick auf dieselbe Stelle (±2 Bildspalten).",
        "Circles mark dark dips along a 43.77 km line. Raise the contrast threshold to hide weaker dips. At none of the three settings does a circle match one in the opposite look within two image columns.")),
      node("p", t("Die Gerade wurde nach der Sichtung gewählt. Sie kann eine gebogene Reihe verfehlen. Auch ein Wechsel der hellen Hangseite kann die Punkte verschieben.",
        "The line was chosen after inspection. It can miss a curved row. A change in the bright side of a slope may also shift the dips."), "quiet"),
      links(["survey/B153-016-chain.json", t("Messlinie und sechs Parallelproben", "Transect and six parallel controls")]));
  }

  function highlandProfile(box, id) {
    if (id === "V153-020") {
      const pair = southernImage("Right-peak", 600, 300, t("Rechtsblick und Gegenblick am stärksten Feinmaximum. Je 22,5 km.",
        "Right look and opposite view at the strongest local peak. Each spans 22.5 km."), id);
      box.append(node("strong", t("Zwischen schrägen Rippen", "Between diagonal ridges")), pair);
      sampleOverlay(box, pair, t("Schablone", "Template"), [[161.3,211.3,20,56.637],[461.3,211.3,20,56.637]]);
      box.append(node("p", t("Die stärkste Feinmessung bleibt mit 0,60558 unter der Schwelle von 0,65. Die Rippen ziehen über die Markierung hinaus. Im Gegenblick erhält dieselbe Schablone den Wert null.",
        "The strongest refinement scores 0.60558, below the 0.65 threshold. The ridges continue past the outline. The same template scores zero in the opposite view.")),
        links(["survey/B153-016-refine.json", t("Feinprüfung", "Refinement results")]));
    }
    if (id === "V153-023") {
      box.append(node("strong",t("Neun Punkte, zwei Raster", "Nine points, two grids")),
        node("p",t("Zwei vollständige Raster im Linksblick nutzen dieselben neun dunklen Punkte. Die erlaubte Abweichung von einem Pixel lässt beide Raster passen. Keines wiederholt sich im Gegenblick.",
          "Two complete grids in the left look use the same nine dark points. A one-pixel tolerance allows both to fit. Neither repeats in the opposite view.")));
    }
    waterComparison(box, id.slice(0, 8));
    box.append(links(["survey/B153-016.md", t("Bericht zum Äquatorhochland", "Equatorial highland report (German)")],
      ["survey/B153-016-water.json", t("Höhen und 71 Wasserstände", "Elevations and 71 water settings")],
      ["survey/B153-016-controls.json", t("Punktgitter und Gegenproben", "Point grids and controls")]));
  }

  function isNorthernStrip(id) {
    return /^V052-0(1[6-9]|2[0-3])$/.test(id);
  }

  function northernProfile(box, id) {
    darkGrid(box, id);
    if (id === "V052-018") {
      const pair = southernImage("Left-peak", 600, 300, t("Links die Feinprüfung, rechts fehlen Daten. Je 22,5 km.",
        "Left look at the refinement. The right look is missing. Each spans 22.5 km."), id);
      box.append(node("strong",t("Die stärkste Feinlage", "Highest local refinement")),pair);
      sampleOverlay(box,pair,t("Schablone einblenden","Show template"),[[150.3,150.5,20,0.227]]);
      box.append(node("p",t("Die Rippen ziehen über die Markierung hinaus. Mit 0,58943 bleibt diese Stelle unter der Schwelle von 0,65. Das Punktgitter liegt in einem anderen Bildteil.",
        "The ridges extend beyond the marker. At 0.58943 this location stays below the 0.65 threshold. The dot grid lies elsewhere in this image.")),
        links(["survey/B052-016-refine.json",t("Feinprüfung","Refinement results")]));
    }
    waterComparison(box, id);
    box.append(links(["survey/B052-016.md", t("Bericht zum Nordprofil", "Northern strip report (German)")],
      ["survey/B052-016-water.json", t("Alle 71 Wasserstände", "All 71 water settings")],
      ["survey/B052-016-controls.json", t("Punktgitter und Gegenproben", "Point grids and controls")]));
  }

  function dryProfile(box, id) {
    darkGrid(box,id);
    waterComparison(box, id);
    box.append(links(["survey/B166-280.md", t("Bericht zum Hochland", "Highland report (German)")],
      ["survey/B166-280-water.json", t("Alle 71 Wasserstände", "All 71 water settings")],
      ["survey/B166-280-parallel.json", t("Versetzte Punktreihen", "Shifted dot rows")],
      ["survey/B166-280-transfer.json", t("Richtungen im Umfeld", "Directions nearby")]));
  }

  function controlProfile(box, id) {
    waterComparison(box, id);
    box.append(links(["survey/B180-048.md", t("Bericht zur Kontrollfläche", "Control area report (German)")],
      ["survey/B180-048-scale.json", t("Wie knapp ist der Pegel?", "How close is the water level?")],
      ["survey/B180-048-stereo-fields.json", t("Abdeckung im Stereo", "Stereo coverage")],
      ["survey/B180-048-water.json", t("Alle gleich hohen Paare", "All equal-elevation pairs")],
      ["survey/B180-048-readings.json", t("Beide Bildlesungen", "Both readings")],
      ["survey/B180-048-refine.json", t("Gleichstände in der Feinsuche", "Tied refinement scores")],
      ["survey/B180-048-cross.json", t("Abstände einzeln prüfen", "Testing each spacing")],
      ["survey/B180-048-transfer.json", t("Ausschnitt verschieben", "Moving the crop")]));
  }

  function coastLinks() {
    return links(["survey/B194-104.md", t("Bericht zur Modellküste", "Model coastline report (German)")],
      ["survey/B194-104-water.json", t("Wechsel und Nachbarn", "Transitions and neighbours")],
      ["survey/B194-104-readings.json", t("Beide Bildlesungen", "Both readings")],
      ["survey/B194-104-cross.json", t("Richtungen und Abstände", "Directions and distances")],
      ["survey/B194-104-stereo-fields.json", t("Abdeckung im Stereo", "Stereo coverage")],
      ["survey/B194-104-offsets.json", t("Vergleich der Bildmarken", "Sight mark checks")]);
  }

  function waterComparison(box, windowId) {
    if (!hydro) return;
    const northern = isNorthernStrip(windowId);
    const polar = isPolar298(windowId);
    // GTDR centres for B153-016. The probe and the neighbouring maximum both lie in the south row.
    const ridge = isRidge151(windowId);
    const highland = ridge ? {
      firstColumn:1489, topM:5500, edges:[0,7,13,19,25,31,38,44,50], outside:[502,506],
      jumps:[[26,1,t("Tiefste Zelle", "Lowest cell")], [34,2,t("Höchste Probe", "Highest probe")],
        [47,1,t("Höchste Zelle", "Highest cell")]]
    } : isHighland153(windowId) ? {
      firstColumn:99, topM:5700, edges:[0,6,13,19,25,31,38,44,50],
      start:windowId === "V153-020" ? 29 : windowId === "V153-023" ? 48 : null,
      jumps:[[28, 2, t("Höchste Probe", "Highest probe")],
        [29, 2, t("Höchste Zelle", "Highest cell")], [48, 1, t("Tiefste Zelle", "Lowest cell")]]
    } : null;
    const dryProfileActive = /^V166-28[0-7]$/.test(windowId);
    const control = windowId.startsWith("V180-");
    const coast = windowId.startsWith("V194-");
    const equator = /^V151-32[0-7]$/.test(windowId);
    const relief = windowId.startsWith("V187-");
    const panel = node("section", "", "terrain-comparison");
    const title = node("strong", t("Wie viel Land bleibt?", "How much land remains?"));
    const buttons = node("div", "", "radar-tools");
    const description = node("p", "", "quiet");
    const data = [
      ["B233-136", 757, 1160, 69, t("Südprofil", "Southern strip")],
      ["B219-160", 714, 1223, 61, t("Bei Inanna", "Near Inanna")],
      ["B161-232", 534, 1443, 50, t("Hochland", "Highland")],
      ["B151-320", 503, 1986, 49, t("Zufall", "Random")]
    ];
    if (dryProfileActive || northern) {
      data.splice(0, data.length, ["B166-280", 549, 1750, 50, t("Hochland", "Highland")],
        ["B180-048", 593, 308, 51, t("Kontrolle", "Control")],
        ["B194-104", 636, 697, 53, t("Modellküste", "Model coast")]);
    }
    if (northern) data.unshift(["B052-016", 195, 175, 87, t("Norden", "North"), 4]);
    if (polar) data.splice(0, data.length, ["B298-016", 959, 511, 256, t("Südpolregion", "South polar region")],
      ["B153-016", 509, 99, 50, t("Äquator", "Equator")]);
    if (ridge) data.splice(0, data.length, ["B151-240", 503, highland.firstColumn, 50, t("Hochlage", "Highlands")],
      ["B151-320", 503, 1986, 49, t("Gleiche Breite", "Same latitude")]);
    else if (highland) data.splice(0, data.length,
      ["B153-016", 509, highland.firstColumn, 50, t("Äquator", "Equator")],
      ["B166-280", 549, 1750, 50, t("Hochland", "Highland")],
      ["B052-016", 195, 175, 87, t("Norden", "North"), 4]);
    if (control) {
      data[3][4] = t("Äquator", "Equator");
      data.unshift(["B180-048", 593, 308, 51, t("Kontrolle", "Control")]);
    }
    if (coast) {
      data[3][4] = t("Äquator", "Equator");
      data.unshift(["B194-104", 636, 697, 53, t("Modellküste", "Model coast")]);
    }
    if (equator) {
      data.pop();
      data.unshift(["B151-320", 503, 1986, 49, t("Äquator", "Equator")],
        ["B187-296", 614, 1934, 52, "Relief"]);
    }
    if (relief) data.unshift(["B187-296", 614, 1934, 52, "Relief"]);
    panel.append(title, description, buttons);
    const group = t("Wassermenge am Globus einstellen", "Set water on the globe");
    buttons.setAttribute("role", "group");
    buttons.setAttribute("aria-label", group);
    const steps = polar ? [0, 80, 310, 340, 370, 380, 700] : highland ? [0, 50, 100, 310, 500, 640, 700] : northern ? [40, 50, 100, 310, 320, 500, 700] : control ? [90, 100, 110, 120, 300, 310, 320] : coast ? [0, 100, 110, 300, 310, 320, 700] : [0, 100, 300, 310, 320, 500, 700];
    const options = steps.map(depth => {
      const btn = node("button", depth+" m");
      btn.type = "button";
      btn.value = depth;
      btn.onclick = () => hydro.setDepth(depth);
      buttons.append(btn);
      return btn;
    });
    let transect;
    const grids = data.map(([job, y, x, width, name, rows = 3]) => {
      const line = node("div", "", "terrain-line"), count = node("span");
      line.dataset.job = job;
      const label = node("span", name+" · "+job);
      line.append(label, count);
      const canvas = node("canvas");
      canvas.width = width * 8;
      canvas.height = rows * 8;
      canvas.setAttribute("aria-hidden", "true");
      line.append(canvas);
      panel.append(line);
      const ctx = canvas.getContext("2d");
      const heights = Array.from({length:rows*width}, (_, i) =>
        hydro.z[2048*(y+Math.floor(i/width))+x+i%width]);
      if ((coast || control || northern) && job === data[0][0]) transect = coastContacts(panel, control, northern);
      if (polar && job === data[0][0]) transect = polarRim(panel);
      if (equator && job === data[0][0]) transect = equatorEdge(panel);
      if ((relief || highland) && job === data[0][0])
        transect = reliefTransect(panel, windowId, heights, highland || undefined);
      return level => {
        let dry = 0, known = 0;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        heights.forEach((z, i) => {
          const missing = z === -32768;
          const land = !missing && (level === null || z >= level);
          if (!missing) known++;
          if (land) dry++;
          ctx.fillStyle = missing ? "#797c80" : land ? "#e4ae6e" : "#51bbb9";
          ctx.fillRect(i%width*8, Math.floor(i/width)*8, 7, 7);
        });
        if (job === data[0][0]) {
          const i = Number(windowId.slice(-3))-Number(job.slice(-3));
          ctx.strokeStyle = "#fff";
          ctx.lineWidth = 2;
          // Column boundaries from the GTDR cell centres of each FMAP window.
          const columns = highland ? highland.edges : northern ? [0,11,22,32,43,54,65,76,87] : dryProfileActive ? [0,6,12,19,25,31,37,44,50] : control ? [0,6,12,19,25,32,38,44,51] : coast ? [0,6,13,20,26,33,40,47,53] : equator ? [0,6,12,18,25,31,37,43,49] : null;
          const x = columns ? 8*columns[i] : i*width;
          const span = columns ? 8*(columns[i+1]-columns[i]) : width;
          ctx.strokeRect(x+1, 1, span-2, canvas.height-2);
        }
        count.textContent = dry+" / "+known;
      };
    });
    const note = node("p", t("Ocker zeigt trockene Zellen, Türkis überflutete. Der weiße Rahmen zeigt "+windowId+". Die Zahlen nennen die trockenen Zellen von allen gültigen. Die Gebiete vergleichen wir hier anhand ihrer Höhen. Eine frühere Küste ist damit nicht belegt.",
      "Ochre shows dry cells and turquoise shows submerged cells. The white frame locates "+windowId+". Counts show dry cells out of all valid cells. The strips are compared by elevation here. These simulations cannot establish a past coastline."), "quiet");
    if (dryProfileActive) {
      const gap = node("p", "", "terrain-margin");
      panel.append(gap);
      const minimum = hydro.z[2048*549+1799];
      transect = level => {
        gap.textContent = t("V166-287 · Tiefste Zellmitte im Profil auf 2.900 m. ",
          "V166-287 · Lowest cell centre in the strip at 2,900 m. ") +
          (level === null ? t("Die Wasserschicht ist ausgeschaltet.", "The water layer is off.") :
            minimum<level ? t("Rund "+Math.round(level-minimum)+" m unter dem Pegel.",
              "About "+Math.round(level-minimum)+" m below the water level.") :
            t("Abstand zum Pegel rund "+Math.round(minimum-level)+" m.",
              "About "+Math.round(minimum-level)+" m above the water level."));
      };
    }
    panel.append(note, node("p", ridge ? t(
      "Die beiden Streifen liegen gleich weit vom Äquator entfernt. Stelle 700 m ein. Im Hochland bleibt selbst die tiefste Stelle noch 832 m über dem Modellpegel.",
      "Both strips are at the same latitude. Set the global layer to 700 m. Even the lowest point in this highland strip remains 832 m above the model waterline.") : polar ? t(
      "Bei 340 m liegen alle 72 Stichproben unter dem Modellpegel, sechs der 768 Zellmitten bleiben noch trocken. Bei 380 m verschwindet die letzte trockene Stelle aus dem Streifen. Südlich davon ragen weitere Höhen aus dem Wasser.",
      "At 340 m all 72 samples are below the model waterline, while six of the 768 cell centres remain dry. At 380 m the last dry spot disappears from the strip. Higher terrain still emerges just south of it.") : highland ? t(
      "Bei 700 m globaler Wasserschicht liegen alle 150 Zellmitten im Äquatorprofil noch über dem Pegel. Im Nordprofil B052-016 sind schon bei 640 m alle 348 Zellmitten unter Wasser.",
      "With 700 m of global water, all 150 cell centres in the equatorial strip remain above the waterline. In the northern strip B052-016 all 348 centres are submerged at 640 m.") : northern ? t(
      "Bei 40 m liegen alle 348 Zellmitten über dem Pegel. Bei 50 m wechseln zuerst zwei Nachbarn auf 100 und 113 m Höhe in V052-022. Im Hochland B166-280 bleiben selbst bei 700 m alle Zellmitten trocken.",
      "At 40 m all 348 cell centres are above the water level. At 50 m the first two neighbours at elevations of 100 and 113 m in V052-022 go under. In the B166-280 highlands every centre stays dry even at 700 m.") : dryProfileActive ? t(
      "Bei 700 m globaler Wasserschicht bleiben hier alle 150 Zellmitten trocken. Schon eine Zelle weiter östlich liegt das Gelände 26 m tiefer, außerhalb dieses Profils.",
      "At 700 m of global water all 150 cell centres remain dry. The next cell to the east, outside this strip, is 26 m lower.") : control ? t(
      "Bei 100 m liegt der Modellpegel nur 0,18 m über den beiden auf ganze Meter angegebenen Höhen. Die Zuordnung ist entsprechend empfindlich. Grau markiert die fehlende Höhe in V180-049.",
      "At 100 m the model level is only 0.18 m above the two elevations reported in whole metres. Classification is sensitive to small changes. Grey marks the missing elevation in V180-049.") : coast ? t(
      "Die größten Veränderungen liegen zwischen 100 und 110 m. Dann wechseln 13 Zellen im Westen von Land zu Wasser. In V194-111 fehlen sechs Höhen. Die grauen Zellen bleiben aus der Zählung heraus.",
      "The largest change occurs between 100 and 110 m. Thirteen western cells switch from land to water. Six elevations are missing in V194-111. These grey cells are excluded from the counts.") : equator ? t(
      "Bei 300, 310 und 320 m liegen hier 65, 71 und 76 von 147 Zellmitten unter dem Pegel. Mit allen acht Nachbarn hat jede der elf neu überfluteten Zellen mindestens einen nassen Nachbarn.",
      "At 300, 310 and 320 m, 65, 71 and 76 of the 147 cell centres lie below the water level. Including all eight neighbours, each of the eleven newly submerged cells has at least one wet neighbour.") : relief ? t(
      "Bei 310 m liegen hier 45 von 156 Zellmitten unter dem Pegel. Von 300 auf 310 m wechselt nur eine Zelle, im Südprofil dagegen 39.",
      "At 310 m, 45 of 156 cell centres are below the water level here. From 300 to 310 m just one cell changes, compared with 39 on the southern strip.") : t(
      "Probiere 300 und 310 m. Im Südprofil wechseln dabei 39 von 207 Zellen von Land zu Wasser. Das ist der größte Sprung in diesem Profil bei Schritten von 10 m.",
      "Try 300 and 310 m. In the southern strip 39 of 207 cells change from land to water, the largest change here for a 10 m step.")));
    function draw() {
      const {gel, level} = hydro.state();
      const layer = Number.isInteger(gel) ? gel : fmt(Math.round(gel*10)/10);
      description.textContent = t("Trocken bei "+layer+" m globaler Wasserschicht · mit dem Globus verbunden",
        "Dry cells at "+layer+" m of global water · linked to globe");
      options.forEach(btn => btn.setAttribute("aria-pressed", String(Number(btn.value) === gel)));
      grids.forEach(update => update(level));
      if (transect) transect(level);
    }
    panel.addEventListener("waterchange", draw);
    draw();
    box.append(panel);
  }

  const southMarks = {
    "ef7bbdea": {patch:"0.384", point:[257.07,147.16,525]},
    "72c3068a": {patch:"1152.0", point:[482.74,235.34,501]},
    "db78df67": {patch:"0.0", point:[588.06,217.65,501]}
  };
  function highlandPair(box, name, pose, label, explanation) {
    const panel = node("div", "", "highland-pair");
    const link = southernImage(name, 600, 300, t(
      "Rechtsblick links, Linksblick rechts. Beide Bilder zeigen dieselbe Stelle.",
      "Right look on the left and left look on the right, at the same location."), "V161");
    panel.append(node("strong", label), node("p", explanation), link);
    const [x,y,size,angle] = pose;
    // The survey uses pixel centres, SVG uses the outer edge of pixel zero.
    sampleOverlay(panel, link, t("Schablone in beiden Bildern zeigen", "Show template in both looks"),
      [0,300].map(dx => [x+.5+dx, y+.5, size, angle]));
    panel.append(node("p", t("Links der Rechtsblick, rechts der Linksblick. Je 22,5 km Bildbreite.",
      "Right look on the left, left look on the right. Each image spans 22.5 km."), "quiet"));
    box.append(panel);
  }

  function southernImage(name, width, height, alt, batch = "B219-160") {
    const link = node("a"), img = node("img");
    link.href = img.src = "media/radar/"+batch+"-"+name+".svg";
    Object.assign(img, {width, height, alt});
    link.append(img);
    return link;
  }
  const profileMarks = {
    "2afb3696":[111.97,182.8,549], "685f16cf":[111.97,182.8,549],
    "0ac11bdb":[489.35,252.1,549], "98e34ed6":[718.47,321.4,525], "a81aa677":[853.25,363.2,525]
  };
  function profileDetail(box, row) {
    waterComparison(box, row.window);
    const details = node("details");
    const link = southernImage("water", 1200, 620, t(
      "Drei Höhenreihen von West nach Ost, darunter die Verteilung von Land und Wasser bei 310 m.",
      "Three elevation rows from west to east with land and water at 310 m below the chart. German labels."), "B233-136");
    const note = row.window === "V233-139" ? t(
      "Die Zelle unter den Rippen liegt nur 3,34 m unter dem Modellpegel. Alle acht Nachbarzellen bleiben trocken. Eine einzelne Zelle im groben Höhenraster ist kein Beleg für einen See.",
      "The cell beneath the ridges lies just 3.34 m below the model level. All eight neighbouring cells stay dry. A single cell in this coarse grid cannot establish a lake.") :
      row.window === "V233-136" ? t(
      "Beide Sichtmarken liegen in derselben trockenen Zelle auf 892 m. Die drei südlichen Nachbarn liegen unter dem Modellpegel.",
      "Both visual marks fall in the same dry cell at 892 m. The three southern neighbours lie below the model level.") : t(
      "Diese Höhenzelle und ihre acht Nachbarn liegen unter dem Modellpegel.",
      "This elevation cell and all eight neighbours lie below the model level.");
    details.append(node("summary", t("Höhenprofil bei festen 310 m", "Elevation profile at a fixed 310 m")), link);
    box.append(node("p",t("Bei 310 m globaler Wasserschicht · ", "At 310 m of global water · ")+note), details);
    markProfile(details, link, row, 136, profileMarks[row.id]);
  }
  function southernProfile(box, row) {
    const link = southernImage("water", 1200, 620, t(
      "Höhenprofil von West nach Ost mit vier Modellpegeln. Unten drei Höhenreihen bei 310 m globaler Wasserschicht.",
      "West to east profile at four model levels. Below, three rows at a global equivalent layer of 310 m. German labels."));
    const text = row.id === "72c3068a" ?
      t("Der Keil liegt im Modell knapp 144 m über dem Pegel. Schon die Nachbarzellen im Osten und Südwesten liegen darunter.",
        "The wedge sits about 144 m above the model level. Its eastern and southwestern neighbours are already below it.") :
      t("Hier bleiben die markierte Zelle und alle acht Nachbarn trocken.",
        "The selected cell and all eight neighbours stay dry here.");
    box.append(node("strong", t("Wo würde das Wasser stehen?", "Where would water reach?")),
      node("p", t("Bei 310 m gleichmäßig über die Venus verteilter Wassermenge liegen 27 von 183 Höhenzellen unter dem Modellpegel. ",
        "For a global equivalent water layer of 310 m, 27 of 183 elevation cells fall below the model level. ")+text), link);
    markProfile(box, link, row, 160, southMarks[row.id].point);
  }
  function markProfile(box, link, row, first, point) {
    const {svg, overlay} = comparisonLayer(box, link, row.window+t(" markieren", " · locate"));
    overlay.setAttribute("viewBox", "0 0 1200 620");
    const x = 84 + 115*(Number(row.window.slice(-3))-first);
    const [cx, cy, cell] = point;
    for (const [y, h, centre] of [[97,330,cy],[492,66,cell]]) {
      const area = svg("rect"), dot = svg("circle");
      area.setAttribute("x", x);
      area.setAttribute("y", y);
      area.setAttribute("width", 115);
      area.setAttribute("height", h);
      area.setAttribute("stroke", "white");
      area.setAttribute("stroke-width", 4);
      dot.setAttribute("cx", cx);
      dot.setAttribute("cy", centre);
      dot.setAttribute("r", 9);
      dot.setAttribute("stroke", "white");
      dot.setAttribute("stroke-width", 4);
      overlay.append(area, dot);
    }
    box.append(node("p", t("Rahmen und Kreis zeigen das Fenster und die Höhenzelle. Türkis liegt unter dem Pegel, Ocker darüber oder darauf. Die Rechnung mit dem heutigen Relief belegt keine frühere Küste.",
      "The frame and circle locate the window and elevation cell. Turquoise is below the water level and ochre at or above it. This simulation uses present relief and cannot establish a past coastline."), "quiet"));
  }
  function southernArcs(box) {
    const link = southernImage("arcs", 960, 576, t("Drei helle Bögen fast untereinander. Ähnliche Bögen stehen seitlich versetzt.",
      "Three bright arcs in a near-vertical row with similar arcs on either side."));
    box.append(node("strong", t("Wie regelmäßig ist die Reihe?", "How regular is the row?")),
      node("p", t("Von heller Kante zu heller Kante sind es rund 7,02 und 6,24 km. Der mittlere Messpunkt liegt 940 m neben der Geraden durch die beiden äußeren Punkte.",
        "The bright edges are about 7.02 and 6.24 km apart. The middle point is 940 m off the line through the outer two.")), link);
    const {svg, overlay} = comparisonLayer(box, link, t("Messpunkte anzeigen", "Show samples"));
    overlay.setAttribute("viewBox", "0 0 960 576");
    const samples = [[807,385],[796,478],[810,560],[437,665],[562,573],[573,534],[702,601],[771,294],[1016,413],[1234,560]];
    samples.forEach(([x, y], i) => {
      const circle = svg("circle");
      circle.setAttribute("cx", x-384+.5);
      circle.setAttribute("cy", y-192+.5);
      circle.setAttribute("r", 13);
      circle.setAttribute("stroke", i < 3 ? "var(--aqua)" : "white");
      circle.setAttribute("stroke-width", 4);
      if (i >= 3) circle.setAttribute("stroke-dasharray", "7 4");
      overlay.append(circle);
    });
    box.append(node("p", t("Türkis markiert die drei Bögen, Weiß die Vergleichsstellen. Bei drei Pixeln Spielraum je Achse können die Abstände gleich werden. Der seitliche Versatz bleibt.",
      "Turquoise marks the three arcs and white marks the comparisons. Allowing three pixels per axis can equalise the spacing. The sideways offset persists."), "quiet"));
    const usgs = node("a", t("USGS · Inanna Corona (PDF)", "USGS · Inanna Corona (PDF)"));
    usgs.href = "https://pubs.usgs.gov/sim/3250/downloads/sim3250_pamphlet.pdf#search=Inanna";
    usgs.target = "_blank";
    usgs.rel = "noopener noreferrer";
    box.append(node("p", t("Die Gruppe liegt rund 161 km nordöstlich der Mitte von Inanna Corona. Am Nordrand beschreibt die USGS-Karte Gruppen kleiner vulkanischer Schilde. Ob diese drei Bögen dazugehören, ist offen.",
      "The group lies about 161 km northeast of the centre of Inanna Corona. USGS describes clusters of volcanic shields along the northern margin. Whether these three arcs belong to them remains open.")), usgs);
  }
  function coronaStrip(box) {
    const link = node("a"), img = node("img");
    link.href = img.src = "media/radar/B079-016-corona.svg";
    img.width = 1536;
    img.height = 384;
    img.alt = t("Die Sichel liegt unten in der Mitte. Enge Bögen staffeln sich vor allem im Osten.",
      "The crescent is near the lower centre. Closely spaced arcs are especially clear in the east.");
    link.append(img);
    box.append(node("strong", t("Der Messstreifen im Detail", "The survey strip in detail")), link);
    const {svg, overlay} = comparisonLayer(box, link, t("Kartenkreis einblenden", "Show mapped circle"));
    overlay.setAttribute("viewBox", "0 0 1536 384");
    // B079-016-context.json gives coordinates from pixel edges at twice the display resolution.
    const mark = (shape, attrs) => {
      const obj = svg(shape);
      for (const [k,v] of Object.entries(attrs)) obj.setAttribute(k, v);
      obj.setAttribute("stroke-width", 5);
      overlay.append(obj);
    };
    const cx = 746.23337, cy = 290.61163;
    mark("circle", {cx, cy, r:500, stroke:"white", "stroke-dasharray":"14 10"});
    mark("path", {d:"M "+cx+" "+cy+" m-12 0 h24 m-12 -12 v24", stroke:"#ffce70"});
    mark("circle", {cx:758.25, cy:303.25, r:9, stroke:"var(--aqua)"});
    box.append(node("p", t("Der Streifen ist 230,4 km breit. Türkis markiert die dritte Sichtung, das goldene Kreuz die publizierte Mitte der Corona, rund 2,6 km entfernt. Der gestrichelte Kreis zeigt die Literaturangabe von 150 km Durchmesser. Wir sehen nur einen Teil davon.",
      "The strip is 230.4 km wide. Turquoise marks the third visual pick. The gold cross marks the published centre of the corona, about 2.6 km away. The dashed circle shows the published diameter of 150 km. The strip covers only part of it."), "quiet"));
  }
  function corona(box) {
    const link = node("a"), img = node("img");
    link.href = img.src = "media/radar/B079-016-context.jpg";
    img.width = img.height = 1024;
    img.alt = t("Magellan, rund 230 km Bildbreite. Ein heller Haken sitzt nahe der Mitte. Enge Bögen ziehen sich vor allem um die rechte Seite.",
      "Magellan, about 230 km across. A bright hook lies near the centre with tight arcs curving around the right side.");
    link.append(img);
    box.append(node("strong", t("Vom Haken zur Corona", "From a hook to a corona")),
      node("p", t("Zwei getrennte Lesungen dieses Radarbilds setzen ihre Marken am Haken nur 300 m auseinander. Im größeren Bild siehst du, wie sich die Linien rechts um die Mitte biegen. Öffne das Bild zum Vergrößern.",
        "Two separate readings of the same radar image marked the hook just 300 m apart. In the wider view, the lines on the right bend around the centre. Open the image to enlarge it.")), link);
    const {svg, overlay} = comparisonLayer(box, link, t("Corona und Messstreifen", "Corona and survey strip"));
    overlay.setAttribute("viewBox", "0 0 1024 1024");
    // Image-edge coordinates in B079-016-context.json. The literature diameter is approximate.
    const mark = (shape, attrs) => {
      const obj = svg(shape);
      for (const [k,v] of Object.entries(attrs)) obj.setAttribute(k, v);
      overlay.append(obj);
    };
    mark("path", {d:"M0 320 H1024 M0 576 H1024", stroke:"var(--aqua)", "stroke-width":3});
    mark("ellipse", {cx:497.489, cy:513.741, rx:332.67, ry:333.333,
      stroke:"white", "stroke-width":4, "stroke-dasharray":"14 10"});
    mark("path", {d:"M478.489 513.741 h38 M497.489 494.741 v38", stroke:"#ffce70", "stroke-width":4});
    for (const [cx,cy] of [[505.833,522.833],[843.833,423.833]]) {
      mark("circle", {cx, cy, r:22, stroke:"var(--aqua)", "stroke-width":5});
    }
    const source = node("a", t("Basilevsky und Head · Seite 103 ↗", "Basilevsky and Head · page 103 ↗"));
    source.href = "https://link.springer.com/content/pdf/10.1023/A%3A1006009531826.pdf#page=37";
    box.append(node("p", t(
      "Türkis zeigt den geprüften Streifen und beide Bildmarken. Das goldene Kreuz liegt an der veröffentlichten Position der Corona. Der gestrichelte Kreis zeigt ihren ungefähren Durchmesser von 150 km. Er dient als Maßstab. Die genaue Grenze bleibt offen.",
      "Turquoise marks the surveyed strip and both visual picks. The gold cross marks the published location of the corona. The dashed circle shows its approximate diameter of 150 km for scale. The exact boundary is uncertain."), "quiet"),
      node("p", t("Im Osten folgen die kräftigen Kanten dem Bogen besonders deutlich, im Westen kaum. Die größere Ansicht stammt aus demselben Linksblick.",
        "Strong edges follow the arc most clearly in the east. There is little preference in the west. The wider image uses the same left look.")), source);
  }
  function unitkak(box, link) {
    const {svg, overlay} = comparisonLayer(box, link, t("Katalog einblenden", "Show catalogue"));
    const mark = (shape, attrs) => {
      const obj = svg(shape);
      for (const [k,v] of Object.entries(attrs)) obj.setAttribute(k, v);
      overlay.append(obj);
    };
    mark("circle", {cx:150.5, cy:78.5, r:6, stroke:"var(--aqua)"});
    mark("ellipse", {cx:148.109742, cy:158.783769, rx:55.472086, ry:55.333334, stroke:"white", "stroke-dasharray":"6 4"});
    mark("path", {d:"M 99.365 74.296 h12 M 105.365 68.296 v12", stroke:"#ffce70"});
    box.append(node("p", t(
      "Türkis zeigt die erste Bildmarke. Der gestrichelte Kreis zeigt Unitkak laut LPI mit 8,3 km Durchmesser. Seine Mitte liegt 6,02 km von der Marke entfernt. Das goldene Kreuz zeigt den Schwerpunkt der vom USGS kartierten Fläche, 3,39 km entfernt.",
      "Turquoise marks the first visual pick. The dashed circle shows Unitkak at the LPI position with a diameter of 8.3 km. Its centre lies 6.02 km from the pick. The gold cross marks the centroid of the area mapped by the USGS, 3.39 km away."), "quiet"));
    const pair = node("a"), img = node("img");
    img.src = pair.href = "media/radar/B079-008-context.svg";
    img.width = 1536;
    img.height = 384;
    img.alt = t("V079-012 links und V079-013 rechts. Ein dunkles Band zieht vom hellen Hof nach links unten.",
      "V079-012 on the left and V079-013 on the right. A dark band extends down and left from the bright halo.");
    pair.append(img);
    box.append(node("strong", t("Wie weit zieht sich das dunkle Band?", "How far does the dark band extend?")), pair);
    const layer = comparisonLayer(box, pair, t("Prüflinien einblenden", "Show test lines"));
    layer.overlay.setAttribute("viewBox", "0 0 1536 384");
    for (const [x,y,colour] of [[244.75,311.17638,"var(--aqua)"],[532.75,317.39441,"white"]]) {
      const line = svg("line");
      line.setAttribute("x1",1204.25);
      line.setAttribute("y1",39.25);
      line.setAttribute("x2",x);
      line.setAttribute("y2",y);
      line.setAttribute("stroke",colour);
      line.setAttribute("stroke-width",4);
      if (colour === "white") line.setAttribute("stroke-dasharray","12 9");
      layer.overlay.append(line);
    }
    for (const [x,y] of [[616.75,205.75],[1204.25,39.25]]) {
      const dot = svg("circle");
      dot.setAttribute("cx",x);
      dot.setAttribute("cy",y);
      dot.setAttribute("r",13);
      dot.setAttribute("stroke","var(--aqua)");
      dot.setAttribute("stroke-width",4);
      layer.overlay.append(dot);
    }
    box.append(node("p", t(
      "Zwei benachbarte Aufnahmen, zusammen 230,4 km breit. Türkis verbindet die beiden Sichtmarken und verlängert die Linie nach Westen. Weiß zeigt Westsüdwest. In 5 von 18 bzw. 3 von 12 Abschnitten ist die Mitte dunkler als beide Vergleichsbänder. Keine der Linien trifft durchgehend einen dunklen Streifen.",
      "Two adjacent images span 230.4 km. Turquoise joins the visual marks and extends the line westward. White shows west-southwest. The middle is darker than both flanks in 5 of 18 and 3 of 12 sections respectively. Neither line traces a continuously dark band."), "quiet"));
  }
  function secondReading(box, number) {
    const notes = {
      232: t("Beide Markierungen liegen am hellen Kern. Für eine Vorhersage im Stereobild gibt es nur einen geeigneten Vergleichsblock.",
        "Both readings mark the bright core. Only one usable patch is available to predict its position in stereo."),
      234: t("Die zweite Markierung liegt am Knick, rund 3,95 km von der ersten entfernt. Mit demselben Versatz beträgt die Korrelation dort +0,47675. Am ersten Prüfpunkt sind es +0,16146.",
        "The second mark is on the bend, about 3.95 km from the first. With the same offset, correlation here is +0.47675 compared with +0.16146 at the first point."),
      235: t("Die zweite Sichtung markiert eine schwächer werdende Linie rund 13,85 km von der Kreuzung entfernt. Die Farbe der Kreuzung gilt nur dort.",
        "The second reading marks a fading line about 13.85 km from the crossing. The crossing’s grade applies only at that location."),
      238: t("Die Markierungen liegen rund 0,69 km auseinander. Die Korrelation steigt an beiden Stellen. Trotzdem ist eine Spitze dunkler als das Innenfeld.",
        "The marks are about 0.69 km apart. Correlation improves at both positions, yet one tip is darker than the interior."),
      239: t("Die zweite Sichtung markiert eine Verzweigung rund 48,51 km von der Sichel entfernt. Beide liegen in derselben Aufnahme und zeigen verschiedene Stellen.",
        "The second reading marks a fork about 48.51 km from the crescent. They are separate locations in the same image.")
    };
    if (!notes[number]) return;
    const stereo = ["232", "234", "238"].includes(number);
    const details = node("details", "", "second-reading");
    const link = node("a"), image = node("img");
    link.href = image.src = "media/radar/B078-232-detail-"+number+".svg";
    image.width = 600;
    image.height = 300;
    image.alt = "V078-"+number+t(" · Zweite Markierung im Linksblick", " · Second location in the left look");
    link.append(image);
    details.append(node("summary", t("Zweitsicht vergleichen", "Compare second reading")),
      node("p", notes[number]), link, node("p", stereo
        ? t("Links der Linksblick, rechts das Stereomosaik. Jede Hälfte zeigt 22,5 km Breite.",
            "Left look on the left, stereo mosaic on the right. Each half spans 22.5 km.")
        : t("Links der Linksblick. Die schwarze Hälfte steht für den fehlenden Rechtsblick. Auch in Stereo fehlt am Prüfpunkt ein vollständiger Vergleich.",
            "Left look on the left. Black marks the missing right look. Stereo coverage at this point is also incomplete."), "quiet"),
      links(["survey/B078-232-comparison.md", t("Vergleich der Markierungen", "Comparing the marks (German)")],
        ["survey/B078-232-second.json", t("Zweitprotokoll", "Second review log")]));
    box.append(details);
  }
  for (const row of data.visual || []) {
    const look = row.look === "Right" ? t("Rechtsblick", "Right look") : t("Linksblick", "Left look");
    const status = reviewStatus[row.status] || reviewStatus.open;
    const title = row.window+" · "+look;
    const feature=[...gallery?.collection?.specials || []].find(([id])=>id.startsWith(row.id));
    const pick=gallery?.priorities?.records?.["visual:"+row.id]?.targeted;
    const keywords = [t("Prüfhinweis Prüfhinweise", "Review note notes"), row.look, status, row.note,
      feature ? "Besonderheiten Curiosities "+feature[1][lang].title : "",
      row.id === "27d6549e" ? t("Punktmatrix Punktgitter Punktmuster", "Dot matrix grid pattern") : "",
      row.id === "7dade4b0" || row.id === "b0ee626e" ? "Corona B079-016" : "",
      row.source.includes("/B161-232-") ? t("B161-232 Hochland Messfelder", "B161-232 highlands test areas") : "",
      row.source.includes("/B180-048-") ? t("B180-048 Kontrollgebiet Wasser Land", "B180-048 control area water land") : "",
      highlandTerms(row.window),
      row.source.includes("/B052-016-") ? t("B052-016 Nordprofil Wasser Land Gitter", "B052-016 northern strip water land grid") : "",
      row.source.includes("/B166-280-") ? t("B166-280 Hochland Wasser Land Punktreihen", "B166-280 highland water land dot rows") : "",
      row.source.includes("/B137-040-") ? t("B137-040 Punktreihen und Rippen", "B137-040 dot patterns and ridges") : "",
      row.source.includes("/B195-104-") ? t("B195-104 Südlicher Anschluss", "B195-104 southern extension") : "",
      row.source.includes("/B194-104-") ? t("B194-104 Modellküste Wasser Land", "B194-104 model coast water land") : "",
      row.source.includes("/B151-320-") ? t("B151-320 Äquator Wasser Land Rand", "B151-320 equator water land edge") : "",
      row.source.includes("/B209-104-") ? t("B209-104 Modellküste", "B209-104 model coast") : "",
      row.source.includes("/B205-232-") ? t("B205-232 Kontrollgebiet", "B205-232 control area") : "",
      row.source.includes("/B187-296-") ? t("B187-296 Relief Wasser Land Höhenprofil", "B187-296 relief water land elevation profile") : "",
      profileMarks[row.id] ? t("B233-136 Wasser Land Modellküste", "B233-136 water land model coast") : "",
      southMarks[row.id] ? t("B219-160 Wasser Land Modellküste", "B219-160 water land model coast") : ""].join(" ");
    add("visual", row, title, keywords, box => {
      if (/^media\/radar\/visual\/[\w-]+\.svg$/.test(row.image)) {
        const link = node("a"), image = node("img");
        link.href = image.src = row.image;
        image.width = 600;
        image.height = 300;
        image.alt = title+t(" · Radarvergleich in voller Größe öffnen", " · Open full-size radar comparison");
        link.append(image);
        link.classList.add("detail-pair");
        gallery?.scales?.detailScales(link,{centre:[row.lat,row.lon],side:row.look});
        const caption = t("Links die geprüfte Aufnahme, rechts der Gegenblick am selben Ort. Jedes Bild zeigt 22,5 km Breite. Schwarz markiert Datenlücken.",
          "The reviewed image is on the left and the opposite look at the same location on the right. Each image spans 22.5 km. Black marks data gaps.");
        box.append(link, node("p", caption, "quiet"));
        if(feature){
          const a=node("a",t("Besonderheiten · ","Curiosities · ")+feature[1][lang].title+" →","special-link");
          a.href=t("aufnahmen.html","images.html")+"?category=special&image="+feature[0];
          box.append(a,node("p",feature[1][lang].question));
        }else if(pick?.previewEndpoints || pick?.previewCorners){
          const a=node("a",t("Maße im ganzen Bild ansehen →","See measurements in context →"));
          a.href=t("aufnahmen.html","images.html")+"?image="+pick.sha256.slice(0,16);
          box.append(a);
        }
        if (row.id === "2f8894e9") forkProfile(box, link);
        if (row.id === "fddc5ca2") northernSpot(box, link);
        if (row.id === "56ebe929" || row.id === "cc62f438") chainProfile(box, link, row);
        if (row.id === "47030914" || row.id === "69fc86dc" || row.id === "c889aabb") {
          box.append(node("strong", t("Körnige Blöcke am Bildrand", "Grainy blocks near the edge")),
            node("p", t("Bei 10 von 12 Vergleichen ändert sich die Körnung im Abstand von 322 Pixeln stärker als an den beiden Stellen dazwischen. Die regelmäßige Folge könnte beim Zusammensetzen des Radarbilds entstanden sein. Der Abstand wurde nach der Sichtung gewählt.",
              "In 10 of 12 comparisons, the change in grain at 322-pixel intervals exceeds both halfway controls. This pattern may reflect how the mosaic was assembled. The spacing was chosen after inspection.")),
            links(["survey/B052-016-track.json", t("Alle Messstreifen", "All sampled strips")]));
        }
        if (row.id === "d987dcb9" || row.id === "515da7f6") {
          const ladder = row.id === "d987dcb9";
          box.append(node("strong", ladder ? t("Die gleichen Sprossen", "The same rungs") : t("Ein Knoten, zwei Urteile", "One junction, two judgements")),
            node("p", ladder ? t("Beide Lesungen markieren die kurzen Stege. Ihre Zentren liegen 541 m auseinander. Die Messfelder teilen 3.599 von 4.225 Pixeln. Unterhalb des Bogens ändern die Stege Abstand und Richtung.",
              "Both readings flag the short rungs. The marks are 541 m apart and the test areas share 3,599 of 4,225 pixels. Below the arc the spacing and direction of the rungs change.") :
              t("Beide Lesungen beschreiben den Knick am hellen Band. Die Messfelder teilen 3.481 von 4.225 Pixeln. Nur die erste Lesung sieht hier Prüfbedarf.",
                "Both readings describe the bend in the bright band. The test areas share 3,481 of 4,225 pixels. Only the first reading flags it for review.")),
            node("p", t("Türkis zeigt die erste Lesung, weiß gestrichelt die zweite. Beide nutzen dasselbe Bild. Auch das Stereomosaik hat hier eine Lücke.",
              "Teal shows the first reading and dashed white the second. Both use the same image. Stereo coverage is also missing here."), "quiet"));
          sampleOverlay(box, link, t("Beide Messfelder zeigen", "Show both test areas"),
            [[150.5,150.5,65,0],[156.5,ladder ? 146.5 : 156.5,65,0,true]]);
        }
        if (row.id === "27d6549e") matrixDetail(box, link, row);
        if (row.id === "45b4e4e4") {
          box.append(node("strong", t("Derselbe Knick, zwei Urteile", "One bend, two judgements")),
            node("p", t("Die erste Lesung markiert den Knick zur Nachprüfung. Die zweite hält ihn für unauffällig. Die Punkte liegen 474 m auseinander. Von 4.225 Pixeln je Messfeld teilen sie 3.717.",
              "The first reading flags the bend for review. The second considers it ordinary. The marks are 474 m apart. The two test areas share 3,717 of their 4,225 pixels.")),
            node("p", t("Türkis zeigt die erste Marke, weiß gestrichelt die zweite. Beide stammen aus dem linken Bild. Rechts siehst du dieselben Flächen im Gegenblick.",
              "Teal marks the first reading and dashed white the second. Both used the image on the left. The same areas appear on the right in the opposite look."), "quiet"));
          sampleOverlay(box, link, t("Beide Messfelder zeigen", "Show both test areas"),
            [[150.5,150.5,65,0],[152.5,144.5,65,0,true],[450.5,150.5,65,0],[452.5,144.5,65,0,true]]);
        }
        if (row.id === "8015a23c") {
          box.append(node("strong", t("Sind die schwarzen Sprenkel eine Lücke?", "Are the black speckles a data gap?")),
            node("p", t("Alle 2.304 Pixel im türkis umrandeten Quadrat liefern Werte. Beim Glätten dieses Ausschnitts bestehen acht von neun Richtungsprüfungen. Dasselbe passiert in zwei Vergleichsfeldern. Rechts fehlt die Aufnahme vollständig.",
              "All 2,304 pixels in the turquoise square have data. After smoothing this area, eight of nine direction tests pass. Two control areas give the same result. The right look is entirely missing.")),
            node("p", t("Weiß gestrichelt sind die fünf Vergleichsfelder. Drei weitere würden über das untersuchte Feld hinausragen.",
              "Dashed white outlines show the five control areas. Three more would extend past the tested field."), "quiet"));
          // The 300 px crop starts at (567,304). The selected 48 px square starts at (696,432).
          sampleOverlay(box, link, t("Prüffeld und fünf Kontrollen", "Test area and five controls"),
            [[105,104,48,0,true],[153,104,48,0,true],[105,152,48,0,true],
             [105,200,48,0,true],[153,200,48,0,true],[153,152,48,0]]);
        }
        if (row.id === "7dade4b0" || row.id === "b0ee626e") corona(box);
        if (row.id === "7dade4b0") {
          const details = node("details");
          details.append(node("summary", t("Dritte Sichtung und Vergleichskreis", "Third reading and reference circle")),
            node("p", t("Die dritte Marke liegt jeweils rund 168 m von den ersten beiden entfernt. Alle drei Lesungen beruhen auf demselben Radarbild.",
              "The third pick lies about 168 m from each of the first two. All three readings use the same radar image.")));
          coronaStrip(details);
          box.append(details);
        }
        if (profileMarks[row.id]) profileDetail(box, row);
        if (row.id === "ef7bbdea") southernArcs(box);
        if (southMarks[row.id]) southernProfile(box, row);
        if (row.id === "9d1230cb") unitkak(box, link);
        if (row.id === "7d9c12c4") track025(box);
        if (row.id === "32713f84") {
          const pair = southernImage("grid", 600, 300, t(
            "Links das Netz im Rechtsblick. Rechts liefert Stereo nur einen Teil der unteren rechten Ecke.",
            "The mesh in the right look, next to the partially covered stereo view."), "B205-232");
          box.append(node("strong", t("Reicht Stereo bis zur Kreuzung?", "Does stereo reach the crossing?")),
            pair, node("p", t("Links siehst du die gekrümmten Maschen. Rechts liefert das Stereomosaik 25.218 von 90.000 Bildpunkten. Am markierten Ort fehlen Daten für den Vergleich.",
              "The curved mesh is on the left. On the right, the stereo mosaic covers 25,218 of 90,000 pixels. The marked location lacks the data needed for a comparison."), "quiet"));
          sampleOverlay(box, pair, t("Prüffeld einblenden", "Show test area"),
            [[150.5, 150.5, 65, 0, false], [450.5, 150.5, 65, 0, false]]);
        }
        if (row.id === "44c17132") {
          const frames = southernImage("fields", 768, 384, t(
            "Zwei Ausschnitte des Rechtsblicks mit derselben hellen Rippe im gelben Rahmen.",
            "Two crops of the right look with the same bright ridge in each yellow frame."), "B205-232");
          box.append(node("strong", t("Eine Rippe in zwei Suchfeldern", "One ridge in two search fields")),
            node("p", t("Zum Vergleich eine andere Stelle in V205-238. Beide Felder stammen aus dem Rechtsblick. Die gelben Rahmen zeigen dieselben 48 × 48 Pixel. Der Kontrast ist pro Feld angepasst.",
              "Compare another location in V205-238. Both fields come from the right look. The yellow frames enclose the same 48 × 48 pixels. Contrast is scaled per field.")),
            frames);
          sampleOverlay(box, frames, t("Gemeinsames Viertel zeigen", "Show shared quarter"),
            [[225, 225, 150, 0, false], [375, 75, 150, 0, false]]);
          box.append(node("p", t("Im eigenen Feld passen beide Richtungspaare jeweils in 9 von 9 Ausschnitten. Im jeweils anderen Feld passen sie in 0 von 9. Die Wiederholung hängt von der Umgebung ab.",
            "Both direction pairs pass 9 of 9 local tests in their own field and 0 of 9 in the other field. The pattern depends on the surrounding terrain."), "quiet"));
        }
        if (row.id === "bf952718") {
          box.append(node("strong", t("Datenlücke oder dunkler Boden?", "Dark ground or a data gap?")),
            node("p", t("Die schwarze Fläche liegt abseits der markierten Rinne. Im Linksblick fehlen 32.143 zusammenhängende Messwerte. Rechts sind alle 32.143 Stellen abgedeckt. Die Ursache der Datenlücke bleibt offen.", "The black area is separate from the marked trough. It is a data gap of 32,143 connected pixels in the left look. All 32,143 positions have data in the right look. The cause remains unknown.")),
            southernImage("gap", 600, 300, t("Das schwarze Viereck im Linksblick und derselbe Ort im Rechtsblick.",
              "The black quadrilateral in the left look and the same area in the right look."), "B187-296"));
        }
        const arc = arcTests[row.id];
        if (arc) {
          sampleOverlay(box, link, t("Randpunkte anzeigen", "Show rim samples"),
            arc.points.map(([x, y], i) => [x+.5, y+.5, 7, 0, i === 5]));
          box.append(node("p", t("Fünf Felder am Rand, gestrichelt das Innenfeld. Kleinster Helligkeitsunterschied zum Innenfeld bei drei und fünf Randpunkten",
            "Five rim samples and a dashed interior sample. Minimum brightness difference from the interior for three and five rim samples") +
            " · "+arc.minimum.map(fmt).join(" → ")+" DN", "quiet"));
        }
      }
      box.append(stats(
        [row.opposite == null ? "—" : fmt(row.opposite), t("Korrelation im Gegenblick", "Opposite-look correlation")],
        [row.heightM == null ? "—" : fmt(row.heightM)+" m", t("Rasterhöhe zur Referenzkugel", "Grid elevation relative to reference sphere")]));
      box.append(node("p", row.opposite == null ?
        t("Am Prüfpunkt lässt sich die Korrelation der Blicke nicht bestimmen.",
          "The two looks cannot be correlated at this point.") :
        t("Die Korrelation vergleicht die Helligkeitsmuster auf 65 × 65 Pixeln um den Prüfpunkt.",
          "The correlation compares brightness patterns in a 65 × 65 pixel area around the review point."), "quiet"));
      if (lang === "en") box.append(node("p", "Field notes (German)", "quiet"));
      for (const [label, text] of [
        [t("Beobachtung", "Observation"), row.note],
        [t("Gegenprobe", "Cross-check"), row.assessment],
        [t("Nächste Prüfung", "Next check"), row.next]
      ]) {
        const line = node("p"), note = node("span", text);
        note.lang = "de";
        line.append(node("strong", label), node("br"), note);
        box.append(line);
      }
      const refs = [[row.source, t("Prüfprotokoll", "Review log")+" · "+row.id]];
      if (row.source === "review/runs/visual/B209-104-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B209-104.md", t("Bericht zur Modellküste", "Model coast report (German)")],
          ["survey/B209-104-marks.json", t("Abstände zur Schablone", "Template distances")],
          ["survey/B209-104-coverage.json", t("Vergleich mit Stereo", "Stereo comparison")]);
        if (row.id === "8015a23c") refs.push(
          ["survey/B209-104-controls.json", t("Alle Filterproben", "All filter tests")],
          ["survey/B209-104-cross.json", t("Winkel und Abstände übertragen", "Transferring angles and distances")]);
      }
      if (row.source === "review/runs/visual/B205-232-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B205-232.md", t("Bericht zum Kontrollgebiet", "Control area report (German)")],
          ["survey/B205-232-marks.json", t("Abstände zur Schablone", "Template distances")]);
        if (row.id === "32713f84") refs.push(["survey/B205-232-coverage.json", t("Abdeckung im Stereobild", "Stereo coverage")]);
        if (row.id === "44c17132") refs.push(["survey/B205-232-cross.json", t("Alle 28 Übertragungen", "All 28 transfers")]);
      }
      if (smallRings[row.id]) {
        ringDetail(box, row, smallRings[row.id]);
        refs.push(["survey/B079-008-rims.json", t("Mittelwert und Median", "Mean and median")]);
      }
      if (isNorthernStrip(row.window)) northernProfile(box, row.window);
      if (isHighland153(row.window)) highlandProfile(box, row.window);
      if (isPolar298(row.window)) polarProfile(box, row.window);
      if (isRidge151(row.window)) ridgeProfile(box, row.window);
      if (row.source === "review/runs/visual/B166-280-eb38a0bf35b6cd13.json") {
        dryProfile(box, row.window);
        refs.push(["survey/B166-280-marks.json", t("Abstände zum Feinmaximum", "Distances to the local maximum")],
          ["survey/B166-280-readings.json", t("Vergleich beider Lesungen", "Both readings")],
          ["survey/B166-280-cross.json", t("Richtungen vergleichen", "Compare directions")]);
      }
      if (row.source === "review/runs/visual/B137-040-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B137-040.md", t("Bericht zur Formprüfung", "Shape report (German)")],
          ["survey/B137-040-marks.json", t("Abstände zum Feinmaximum", "Distances to the local maximum")],
          ["survey/B137-040-readings.json", t("Vergleich beider Lesungen", "Both readings")],
          ["survey/B137-040-cross.json", t("Übertragung der Richtungen", "Direction transfers")],
          ["survey/B137-040-parallel.json", t("Punktreihen und Nachbarlinien", "Dot patterns and adjacent lines")]);
      }
      if (row.source === "review/runs/visual/B161-232-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B161-232.md", t("Bericht zum Hochland", "Highland report (German)")],
          ["survey/B161-232-readings.json", t("Beide Bildlesungen", "Both readings")],
          ["survey/B161-232-marks.json", t("Abstand zum Feinmaximum", "Distance to the local maximum")],
          ["survey/B161-232-refine.json", t("Gleichstände", "Tied scores")],
          ["survey/B161-232-cross.json", t("Winkel und Abstände", "Angles and spacings")],
          ["survey/B161-232-stereo-fields.json", t("Stereoabdeckung", "Stereo coverage")]);
      }
      if (row.source === "review/runs/visual/B180-048-eb38a0bf35b6cd13.json") {
        controlProfile(box, row.window);
      }
      if (row.source === "review/runs/visual/B194-104-eb38a0bf35b6cd13.json") {
        waterComparison(box, row.window);
        box.append(coastLinks());
      }
      if (row.source === "review/runs/visual/B151-320-eb38a0bf35b6cd13.json") {
        if (row.id === "40036c4a" || row.id === "9251acd4") {
          const oval = row.id === "40036c4a";
          const link = southernImage(row.id, 600, 300, t(
            "Links die erste Ansicht, rechts das Stereomosaik. Schwarz kennzeichnet fehlende Daten.",
            "Left look and stereo mosaic. Black areas indicate missing data."), "B151-320");
          box.append(node("strong", t("Was zeigt das Stereomosaik?", "What does the stereo mosaic show?")),
            node("p", oval ? t(
              "Der breite Bogen bleibt sichtbar. Im kleinen Messfeld im Inneren stimmen die Helligkeiten kaum überein (r = −0,105). Beide Lesungen wählten Punkte im Abstand von 237 m.",
              "The broad arc remains visible. Brightness in the small inner test area barely correlates (r = −0.105). The two readings picked points 237 m apart.") : t(
              "Links unten läuft der helle Bogen weiter. Nur 933 von 4.225 Messpunkten sind im zweiten Bild gültig. Ob sich der Ring schließt, bleibt offen.",
              "The bright arc continues at lower left. Only 933 of the 4,225 samples are valid in the second image. It remains unclear whether the ring closes.")), link);
          sampleOverlay(box, link, t("Messfelder zeigen", "Show test areas"),
            [[150.5,150.5,65,0],[450.5,150.5,65,0]]);
        }
        waterComparison(box, row.window);
        box.append(equatorLinks());
        refs.push(["survey/B151-320-offsets.json", t("Stereo und Kraterabgleich", "Stereo and crater checks")]);
      }
      if (row.source === "review/runs/visual/B187-296-eb38a0bf35b6cd13.json") {
        waterComparison(box, row.window);
        box.append(reliefLinks());
        refs.push(["survey/B187-296-readings.json", t("Drei Sichtungen vergleichen", "Compare three readings")]);
        refs.push(["survey/B187-296.md", t("Erste Sichtung", "First reading (German)")],
          ["survey/B187-296-offsets.json", t("Stereo und Kraterabgleich", "Stereo and crater checks")],
          ["survey/B187-296-cross.json", t("Kreise und Vergleichsfelder", "Circles and control fields")]);
        if (row.id === "bf952718") refs.push(["survey/B187-296-marks.json", t("Gültige Bildpunkte", "Valid pixels")]);
      }
      if (row.source === "review/runs/visual/B079-024-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B079-024.md", t("Bericht zur schmalen Spur", "Thin trace report (German)")],
          ["survey/B079-024-offsets.json", t("Gegenproben", "Controls")]);
        if (row.id === "7d9c12c4" || row.id === "27d1969f")
          refs.push(["survey/B079-024-track.json", t("Linien und Datenlücke", "Lines and missing data")]);
      }
      if (southMarks[row.id]) {
        refs.push(["survey/B219-160.md", t("Bericht zum Südprofil", "Southern profile (German)")],
          ["survey/B219-160-water.json", t("Höhenzellen", "Elevation cells")],
          ["survey/B219-160-offsets.json", t("Beide Bildlesungen", "Both readings")]);
        if (row.id === "ef7bbdea") refs.push(["survey/B219-160-arcs.json", t("Abstände der Bögen", "Arc spacing")]);
      }
      if (profileMarks[row.id]) {
        refs.push(["survey/B233-136.md", t("Bericht zum Südprofil", "Southern strip report (German)")],
          ["survey/B233-136-water.json", t("Vier Höhenprofile", "Four elevation profiles")],
          ["survey/B233-136-scale.json", t("Alle 71 Pegelstufen", "All 71 slider settings")],
          ["survey/B233-136-offsets.json", t("Beide Bildlesungen", "Both readings")]);
      }
      if (row.source.includes("/B195-104-")) {
        refs.push(["survey/B195-104.md", t("Südlicher Anschluss", "Southern extension (German)")],
          ["survey/B195-104-offsets.json", t("Prüfung der Sichtmarken", "Sight mark checks")],
          ["survey/B195-104-south.json", t("Vier Richtungsproben", "Four direction tests")]);
        if (row.id === "86d30e28" || row.id === "f4ddccc8") {
          box.append(node("strong", t("Zwei Marken, ein Krater?", "Two marks, one crater?")),
            node("p", t("Der helle Knoten in V195-106 liegt 2,1 km vom Katalogzentrum von LPI 222 entfernt. Der Doppelbogen in V195-107 liegt 12,6 km davon entfernt, nahe dem erwarteten Rand. Beide dürften zum selben Krater gehören.",
              "The bright knot in V195-106 is 2.1 km from the catalogue centre of LPI 222. The double arc in V195-107 lies 12.6 km from the centre, close to the expected rim. Both likely belong to one crater.")));
          refs.push(["survey/B195-104-rim.svg", t("Beide Bilder zusammen", "See both images together")]);
        }
      }
      const patchBatch = /^review\/runs\/visual\/(B079-(?:016|024)|B219-160|B233-136|B187-296|B205-232|B209-104|B151-320|B194-104|B161-232|B180-048|B195-104|B137-040|B166-280)-eb38a0bf35b6cd13\.json$/.exec(row.source)?.[1];
      if (patchBatch) {
        const patches = {
          "2670c409": "576.0", "1bfc8858": "192.192", "91aeba55": "576.192", "7462a6f7": "384.0", "a374e60f": "960.384", "517e0093": "384.0",
          "bb89ca80": "768.192", "054574f5": "0.384", "adc914c2": "768.0", "2815c75f": "0.0",
          "2a0f36ca": "576.0",
          "45b4e4e4": "768.0",
          "5d7124e3": "384.0",
          "a4c5c759": "192.0",
          "1190c0bf": "384.0",
          "fcbd7ece": "960.384",
          "0c451720": "0.384",
          "2cfba272": "768.384",
          "fd02e720": "192.384",
          "76d33792": "768.384", "c24e180f": "0.192", "a6f46b54": "960.0",
          "a45aa6f4": "0.192", "8015a23c": "1152.384",
          "9251acd4": "960.0",
          "40036c4a": "192.384",
          "af4c25d3": "576.384",
          "8dd9617e": "0.0",
          "1206d1ed": "0.0", "32713f84": "576.384", "6ba7b60d": "192.0",
          "ed8cd3ab": "960.384", "0529d240": "0.384",
          "2afb3696": "192.384",
          "0ac11bdb": "768.384",
          "98e34ed6": "768.0",
          "a81aa677": "192.192",
          "ff4d1603": "0.0",
          "562f3ab3": "0.384",
          "bf952718": "768.384",
          "791b908e": "192.0",
          "9f364d0c": "1152.0",
          "afcfbd15": "384.384",
          "0377643f": "0.0",
          "e19dc37d": "0.384",
          "0b8a6105": "768.384",
          "7f2cc45d": "1152.384",
          "47b27a8c": "960.192",
          "610468f2": "1152.0",
          "7dade4b0": "1152.0",
          "b0ee626e": "0.384",
          "7d9c12c4": "384.192",
          "1465707c": "1152.0",
          "bf3ee4d8": "0.0",
          "27d1969f": "192.0",
          "a0b3a42c": "0.384",
          "4470defc": "1152.0",
          "27d6549e": "1152.384",
          "5033438a": "1152.384",
          "616e5dca": "1152.192",
          "70a373b6": "384.0",
          "515da7f6": "0.192",
          "0d012da7": "768.192",
          "ac8bf093": "768.192",
          "d987dcb9": "768.384",
          "6fa92e04": "0.192",
          "63fb1bbd": "960.192", "86d30e28": "768.0", "f4ddccc8": "960.192",
          "b45cd432": "768.384", "029c6ead": "384.384"
        };
        const origin = southMarks[row.id]?.patch || patches[row.id];
        if (origin) {
          const linksBox = node("div", "", "radar-links");
          const a = node("a", t("Texturvergleich im selben Fenster →", "Texture comparison in this window →"), "patch-link");
          const key = [row.window, row.look, origin, "unusual"].join(".");
          a.href = t("aufnahmen.html", "images.html")+"?run="+patchBatch+"&patch="+key+"#second-look";
          linksBox.append(a);
          box.append(linksBox);
        }
      }
      if (row.source === "review/runs/visual/B079-016-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B079-016-third.md", t("Drei Sichtungen im Vergleich", "Comparing three readings (German)")]);
        refs.push(["survey/B079-016.md", t("Bericht zur Corona", "Corona report (German)")],
          ["survey/B079-016-offsets.json", t("Beide Bildlesungen", "Both readings")]);
        if (row.id === "7dade4b0" || row.id === "b0ee626e")
          refs.push(["survey/B079-016-context.json", t("Abstände zur Mitte", "Distances to centre")],
            ["survey/B079-016-arcs.json", t("Ausrichtung der Bögen", "Arc orientation")]);
        if (row.id === "47b27a8c") refs.push(["survey/B079-016-line.json", t("Kontrast der Spur", "Line contrast")]);
      }
      if (row.source === "review/runs/visual/B079-008-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B079-008.md", t("Bericht zu Ganiki Planitia", "Ganiki Planitia report (German)")],
          ["survey/B079-008-offsets.json", t("Gegenproben", "Controls")]);
        if (smallRings[row.id]) refs.push(["survey/B079-008-marks.json", t("Prüfmitten", "Fixed centres")]);
        if (row.id === "9d1230cb" || row.id === "c19f2eff")
          refs.push(["survey/B079-008-landmarks.json", t("Lageprüfung", "Position check")]);
        if (row.id === "9d1230cb") refs.push(["survey/B079-008-context.json", t("Zwei Prüfprofile", "Two profiles")]);
      }
      if (row.source === "review/runs/visual/B079-000-eb38a0bf35b6cd13.json") {
        refs.push(["survey/B079-000.md", t("Bericht zur neuen Reihe", "Survey report (German)")],
          ["survey/B079-000-offsets.json", t("Gegenproben", "Controls")]);
        if (smallRings[row.id]) {
          refs.push(["survey/B079-000-arcs.json", t("Festgelegte Sektoren", "Fixed sectors")],
            ["survey/B079-000-context.json", t("Verschobene Mittelpunkte", "Shifted centres")]);
        }
      }
      const batch = /^review\/runs\/visual\/(B078-(?:224|232|240))-eb38a0bf35b6cd13\.json$/.exec(row.source)?.[1];
      if (batch) {
        refs.push(["survey/"+batch+".md", t("Bericht zum Streifen", "Survey report (German)")]);
        if (batch === "B078-240") {
          refs.push(["survey/B078-240-offsets.json", t("Kontraste und Datenlücken", "Contrasts and data gaps")]);
          if (arcTests[row.id]) refs.push(["survey/B078-240-arcs.json", t("Vorab markierte Punkte", "Preselected points")]);
        }
        const stereo = batch === "B078-240" ? (row.id === "5437d651" ? "241" : null)
          : batch === "B078-232" ? row.window.slice(-3) : {"1af7378d": "228", "97724c2c": "230"}[row.id];
        if (stereo) {
          const link = node("a"), image = node("img");
          link.href = image.src = "media/radar/"+batch+"-"+stereo+".svg";
          image.width = 600;
          image.height = 300;
          image.alt = title+t(" · Linksblick und Stereomosaik", " · Left look and stereo mosaic");
          link.append(image);
          box.append(link, node("p", t(
            "Zusatzvergleich am selben Ort. Links der Linksblick, rechts das Stereomosaik. Beide Bilder zeigen 22,5 km Breite. Schwarz markiert Lücken. Der Rechtsblick fehlt weiterhin.",
            "Additional comparison at the same location. Left look on the left, stereo mosaic on the right. Each image spans 22.5 km. Black marks gaps. The right look is still missing."), "quiet"));
          if (batch === "B078-240") {
            sampleOverlay(box, link, t("Prüffeld anzeigen", "Show test area"), [[150.5,150.5,65,0],[450.5,150.5,65,0]]);
            box.append(node("p", t("Rechts oben im Stereoprüffeld fehlt ein einziger von 4.225 Werten. Die Korrelation bleibt offen.",
              "Just one of 4,225 values is missing at the upper right of the stereo test area. The correlation remains unavailable."), "quiet"));
          } else if (batch === "B078-224") {
            refs.push(["survey/B078-224-context.json", t("Stereo-Messwerte", "Stereo measurements")],
              ["survey/B078-224-registration.md", t("Versatz und Kontrollstellen", "Offset and controls (German)")]);
            if (stereo === "228") showOffset(box, link, 150, 71, -42, 14, 21, t(
              "Beide Enden und der linke Rand sind dort heller als die Kerbe.",
              "Both tips and the left rim are brighter there than the notch."));
            else box.append(node("p", t("Nur vier gültige Blöcke außerhalb des Bildpaars. Mindestens sechs sind nötig.",
              "Only four valid blocks outside the image pair. At least six are needed."), "quiet"));
          } else {
            refs.push(["survey/B078-232-offsets.json", t("Versatz und Kontrollstellen", "Offset and controls")],
              ["survey/B078-232-arcs.json", t("Vorab markierte Punkte", "Preselected points")]);
            if (stereo === "234") showOffset(box, link, 150, 150, -43, 12, 76, t(
              "Beide Enden und der linke Rand sind heller als das Innenfeld. Selbst der kleinste Unterschied übertrifft alle acht versetzten Kontrollen.",
              "Both tips and the left rim are brighter than the interior. Even the smallest difference beats all eight shifted controls."));
            else if (stereo === "238") showOffset(box, link, 150, 150, -32, 13, 76, t(
              "Die Bilder ähneln sich hier stärker. Trotzdem scheitert die Gegenprobe. Ein Ende des Bogens ist dunkler als das Innenfeld.",
              "The images match better here, but the arc fails the test. One tip is darker than the interior."));
            else box.append(node("p", stereo === "235"
              ? t("Kreuzung ohne offenen Bogen. Im Stereomosaik fehlt die Bildmitte.", "Crossing without an open arc. The centre is missing in stereo.")
              : t("Für eine Vorhersage fehlen genügend Vergleichsflächen außerhalb des Bildes.",
                  "Too few patches outside the image are available for a prediction."), "quiet"));
            secondReading(box, stereo);
          }
        }
      }
      box.append(links(...refs));
    });
    const visual = result[result.length-1];
    visual.numberedLabel = n => t("Prüfhinweis ", "Review note ")+n+" / "+data.visual.length+" · "+row.id;
    if(feature) visual.special = t("Besonderheiten","Curiosities");
    visual.verdict = status;
  }
  return result;
}

// A single disclosure serves all measurement types, including both radar looks.
function planetPriorityPanel(lang) {
  const t = (de, en) => lang === "de" ? de : en;
  const node = (tag, id, text) => {
    const element = document.createElement(tag);
    if (id) element.id = id;
    if (text) element.textContent = text;
    return element;
  };
  const panel = node("div", "priority");
  const status = node("p", "priority-status");
  const reason = node("p", "priority-reason");
  const details = node("details", "priority-details");
  const scope = node("p", "priority-scope", t(
    "Die fünf Prüfungen unten gelten für die ursprüngliche Doppellinie. Ihre automatische Einstufung bleibt Grün.",
    "The five checks below apply to the original double line. Its automatic priority remains green."));
  const evidence = node("dl", "priority-evidence");
  const geo = node("dd", "priority-geo"), test = node("dd", "priority-test");
  const notes = node("dl", "priority-notes");
  notes.append(node("dt", "", t("Geologische Einordnung", "Geological context")), geo,
    node("dt", "", t("Nächste Prüfung", "Next check")), test);
  details.append(node("summary", "", t("Warum diese Farbe?", "Why this colour?")), scope, evidence, notes,
    node("p", "", t("Die Farbe zeigt die Prüfpriorität. Sie gibt keine Wahrscheinlichkeit für einen künstlichen Ursprung an.",
      "The colour shows review priority. It gives no probability of an artificial origin.")));
  const rules = node("a", "", t("Farbregeln und Quellen ↗", "Colour rules and sources ↗"));
  rules.href = "https://github.com/AlexanderR1991/VENUS/blob/main/research/review/colours.md";
  details.append(rules);
  panel.append(status, reason, details);

  function dimension(key, label, support, mixed, against, missing) {
    const row = node("div"), value = node("dd");
    const phrases = {support, mixed, against, missing};
    row.dataset.dimension = key;
    row.append(node("dt", "", label), value);
    evidence.append(row);
    return states => {
      const state = Object.hasOwn(phrases, states[key]) ? states[key] : "missing";
      row.dataset.state = state;
      value.textContent = phrases[state];
    };
  }
  const dimensions = [
    dimension("vision", t("KI-Sichtprüfung", "AI image review"),
      t("Muster fällt auf", "Distinct pattern"), t("Uneindeutig", "Ambiguous"),
      t("Muster unauffällig", "No distinctive pattern"), t("Kein lokaler Bildbeleg", "No local visual match")),
    dimension("math", t("Mathematik", "Mathematics"),
      t("Messung stützt das Muster", "Measurement supports the pattern"), t("Gemischte Ergebnisse", "Mixed results"),
      t("Messung spricht dagegen", "Measurement weighs against it"), t("Kein Messwert", "No measurement")),
    dimension("place", t("Räumliche Passung", "Spatial fit"),
      t("Lage passt", "Positions match"), t("Passung unsicher", "Uncertain fit"),
      t("Lage weicht ab", "Positions differ"), t("Kein Vergleich", "No comparison")),
    dimension("geology", t("Geologie", "Geology"),
      t("Geologisch ungewöhnlich", "Geologically unusual"), t("Natürliche Erklärung offen", "Natural explanation still possible"),
      t("Natürliche Erklärung passt", "Natural explanation fits"), t("Keine Einordnung", "Not assessed")),
    dimension("reverse", t("Gegenblick", "Opposite look"),
      t("Stützt das Muster", "Supports the pattern"), t("Uneindeutig", "Inconclusive"),
      t("Spricht dagegen", "Weighs against it"), t("Nicht auswertbar", "Unavailable"))
  ];
  return (priority, verdict, kind) => {
    panel.hidden = !priority;
    // Keep the image and its controls together, with the full interpretation below them.
    const anchor = kind === "radar" ? $("radar-method") :
      kind === "cross" || kind === "pair" ? $("cross-caption") :
      kind === "visual" ? $("research-panel").querySelector(".stats") : $("nearby");
    if (panel.nextElementSibling !== anchor) anchor.before(panel);
    if (!priority) return;
    status.hidden = !verdict;
    status.textContent = verdict || "";
    reason.textContent = priority.reason[lang];
    scope.hidden = priority.window !== "V194-106" || priority.automaticGrade !== "green";
    geo.textContent = priority.geo[lang];
    test.textContent = priority.test[lang];
    dimensions.forEach(show => show(priority.evidence));
  };
}

// Both metric outlines use the same local tangent plane and scale.
function positionChart(single, pair, joint, lang) {
  const rad=Math.PI/180, km=6051*rad;
  const dx=km*((pair.lon-single.lon+540)%360-180)*Math.cos((pair.lat+single.lat)*rad/2);
  const dy=km*(single.lat-pair.lat), distance=Math.hypot(dx,dy);
  const margin=2*Math.max(single.side,pair.side);
  const figure=document.createElement("figure"), plot=document.createElement("canvas");
  figure.className="position-key";
  plot.width=800;plot.height=244;
  plot.setAttribute("aria-hidden","true");
  const c=plot.getContext("2d"),scale=Math.min(680/(Math.abs(dx)+margin),205/(Math.abs(dy)+margin));
  c.fillStyle="#101e29";c.fillRect(0,0,800,244);
  c.strokeStyle="#99c7dc22";c.lineWidth=1;
  for(let i=0;i<800;i+=40){c.beginPath();c.moveTo(i,0);c.lineTo(i,244);c.stroke()}
  for(let i=2;i<244;i+=40){c.beginPath();c.moveTo(0,i);c.lineTo(800,i);c.stroke()}
  c.translate(400,122);
  const x=dx*scale/2,y=dy*scale/2;
  c.lineWidth=2;c.strokeStyle="#cecdbe";c.setLineDash([6,8]);
  c.beginPath();c.moveTo(-x,-y);c.lineTo(x,y);c.stroke();c.setLineDash([]);
  [single,pair].forEach((p,i)=>{
    const a=p.side*scale;
    c.save();c.translate(i?x:-x,i?y:-y);
    c.strokeStyle=c.fillStyle=i?"#8ce4e0":"#ffc597";
    if(i===Number(joint)){c.beginPath();c.arc(0,0,.76*a+9,0,Math.PI*2);c.stroke()}
    c.rotate(p.deg*rad);c.fillRect(-a/2,-a/2,a,a);c.restore();
  });
  c.font="22px monospace";c.fillStyle="#b7c1c6";c.fillText("N ↑",-378,-82);
  const caption=document.createElement("figcaption");
  caption.textContent=(lang==="de"?"Lageskizze · Abstand ≈ ":"Relative positions · separation ≈ ")+distance.toLocaleString(lang,{maximumFractionDigits:2})+" km";
  figure.append(plot,caption);
  return figure;
}
