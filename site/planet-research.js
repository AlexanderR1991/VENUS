/* Measurements without a Vera rating. Only the focused record creates DOM nodes. */
function researchRecords(data, lang, images) {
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

  for (const row of data.pyramid || []) {
    const {id, look, score, opposite, side, source} = row;
    const north = id.startsWith("LN");
    const area = north ? t("Lada Nord", "Lada North") :
      id.startsWith("LADA-") ? "Lada Terra" :
      /^T\d/.test(id) ? "Tellus" : /^A\d/.test(id) ? "Artemis" :
      regions.get(id) || regions.get(id.split("-")[0]) || "FMAP";
    const method = north ? "layers/lada-north" : source.startsWith("research/paired/") ? "paired" : "layers";
    const hit = score >= 0.65;
    add("pyramid", row, area + " · " + id,
      t("Pyramidensuche Schablone ", "Pyramid search template ") + (hit ? t("Schwelle", "threshold") : ""),
      box => {
        const left = t("Linksblick", "Left look"), right = t("Rechtsblick", "Right look");
        const values = [fmt(score), opposite == null ? "—" : fmt(opposite)];
        if (look === "Right") values.reverse();
        box.append(stats([values[0], left], [values[1], right]));
        box.append(node("p", t("Die quadratische Schablone hat eine Seitenlänge von ", "The square template has a side length of ") + fmt(side) + " km. " +
          (hit ? t("Der Formwert erreicht die Schwelle von 0,65.", "The shape score reaches the 0.65 threshold.") :
            t("Der höchste Formwert bleibt unter 0,65.", "The highest shape score is below 0.65."))));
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
        box.append(links([method + "/README.md", t("Methode und Gegenproben", "Method and checks")],
          [source.slice("research/".length), t("Messwerte", "Measurements")]));
      });
  }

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
      const note = node("p", t("Die Zone bezieht sich auf die Rasterzelle in der Mitte des 19,2 km breiten Feldes.",
        "The model assigns a zone to the central grid cell of this 19.2 km field."), "quiet");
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
  return result;
}
