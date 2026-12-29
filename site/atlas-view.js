/* FMAP window extents and bounds for the original, separate-window pyramid scan. */
function scanView(lang, redraw) {
  "use strict";
  const t = (de, en) => lang === "de" ? de : en;
  const number = new Intl.NumberFormat(lang, {maximumFractionDigits: 1}).format;
  const byId = id => document.getElementById(id);
  const projection = byId("projection"), percent = byId("scan-percent");
  const values = ["0", "1.5", "3", "6", "12"];
  const button = document.createElement("button");
  button.type = "button";
  button.id = "show-survey";
  button.textContent = t("Flächen", "Footprints");
  button.setAttribute("aria-controls", "survey");
  button.setAttribute("aria-pressed", "false");
  percent.before(button);

  const panel = document.createElement("div");
  panel.id = "survey";
  panel.hidden = true;
  panel.innerHTML = `
    <div class="survey-choice">
      <label for="survey-size">${t("Pyramidenbasis", "Pyramid base")}</label>
      <select id="survey-size" aria-describedby="survey-note"></select>
    </div>
    <div id="survey-figures">
      <div class="survey-numbers" aria-live="polite" aria-atomic="true">
        <div>${t("Gesamt", "Total")}<strong id="survey-all"></strong></div>
        <div>${t("Davon beidseitig", "Both looks")}<strong id="survey-double"></strong></div>
      </div>
      <div class="survey-example">
        <svg id="survey-inset" xmlns="http://www.w3.org/2000/svg" role="img">
          <defs>
            <pattern id="survey-edge" width="7" height="7" patternUnits="userSpaceOnUse">
              <path d="M-1 1L1 -1M0 7L7 0M6 8L8 6" stroke="#ffd4ad" stroke-opacity=".46"/>
            </pattern>
          </defs>
          <rect fill="url(#survey-edge)" stroke="#ffd4ad" id="survey-outline"/>
          <rect id="survey-interior"/>
          <circle r="3" fill="white" stroke="#091219" stroke-width="1.25" id="survey-position"/>
        </svg>
        <div><span id="survey-name"></span><span id="survey-margin"></span></div>
      </div>
    </div>
    <p id="survey-note" role="status"></p>`;
  percent.closest(".scan-heading").after(panel);
  const select = byId("survey-size"), note = byId("survey-note");
  for (const value of values) {
    select.add(new Option(value === "0" ? t("Ganze Fenster", "Full windows") : number(+value)+" km", value));
  }
  const canvas = document.createElement("canvas");
  canvas.id = "survey-overlay";
  canvas.hidden = true;
  canvas.setAttribute("aria-hidden", "true");
  projection.append(canvas);
  const ctx = canvas.getContext("2d");
  const gold = "#ffd4ad", aqua = "#8ff9fb";
  let data, pending = false, size, lastExample = "";

  function report() {
    size = data.sizes.find(s => s.side === +select.value);
    const stats = size || data;
    const metric = n => (size ? "≤ " : "≈ ")+number(n)+" km²";
    byId("survey-all").textContent = metric(stats.areaKm2);
    byId("survey-double").textContent = metric(stats.pairedAreaKm2);
    note.textContent = size ?
      t("Obergrenze für mögliche Mittelpunkte. Am schraffierten Rand fehlt Platz für die Prüfung. Datenlücken können die Fläche weiter verkleinern.",
        "Upper bound for possible centres. The hatched margin leaves too little room for the test. Data gaps can reduce the area further.") :
      t("Türkis zeigt Fenster, die wir aus beiden Richtungen durchsucht haben. In die Fläche gehen nur gültige Bildpunkte ein. Wähle eine Seitenlänge, um den Randabzug zu sehen.",
        "Turquoise marks windows searched in both directions. Totals count valid pixels only. Choose a side length to see how much the edges exclude.");
    byId("survey-figures").hidden = false;
    canvas.hidden = false;
    projection.classList.add("survey-active");
  }

  async function load() {
    if (pending) return;
    pending = true;
    try {
      const response = await fetch("media/radar/footprints.json", {cache:"no-cache"});
      if (!response.ok) throw Error("FMAP "+response.status);
      const result = await response.json();
      if (!result.windows?.length || !values.slice(1).every(v => result.sizes?.some(s => s.side === +v))) {
        throw Error("Incomplete FMAP footprints");
      }
      data = result;
    } catch (error) {
      note.textContent = t("Flächen nicht verfügbar. Zum erneuten Laden schließen und öffnen.",
                           "Footprints unavailable. Close and reopen to retry.");
      console.warn("FMAP footprints", error);
    } finally {
      pending = false;
    }
    if (!panel.hidden && data) {
      report();
      redraw();
    }
  }

  function restore(value) {
    const open = value != null && values.includes(String(value));
    panel.hidden = !open;
    button.setAttribute("aria-pressed", String(open));
    if (open) select.value = String(value);
    if (open && data) {
      report();
    } else {
      projection.classList.remove("survey-active");
      byId("survey-figures").hidden = canvas.hidden = true;
      if (open) {
        note.textContent = t("Lade Radarfenster …", "Loading radar windows …");
        load();
      }
    }
    redraw();
  }
  button.onclick = () => restore(panel.hidden ? select.value : null);
  select.onchange = () => restore(select.value);

  // The inset preserves the aspect ratio of the corrected grid. It contains
  // no invented image pixels and no inferred positions for internal voids.
  function example(active) {
    const key = [active?.id, active?.lat, active?.lon, select.value].join("/");
    if (key === lastExample) return;
    lastExample = key;
    const dx = w => (active?.lon - w.west + 360) % 360;
    const contains = w => active?.lat <= w.north && active?.lat >= w.south && dx(w) < w.east-w.west;
    const match = data.windows.find(w => w.id === active?.id) || data.windows.find(contains);
    const w = match || data.windows.find(w => w.id === "A10") || data.windows[0];
    const border = size?.border || 0;
    const scale = Math.min(196/w.width, 98/w.height);
    const width = w.width*scale, height = w.height*scale, margin = border*scale;
    const inset = byId("survey-inset");
    inset.setAttribute("viewBox", "-4 -4 "+(width+8)+" "+(height+8));
    function rect(id, d) {
      const r = byId(id);
      r.setAttribute("x", d);
      r.setAttribute("y", d);
      r.setAttribute("width", Math.max(0, width-2*d));
      r.setAttribute("height", Math.max(0, height-2*d));
    }
    rect("survey-outline", 0);
    rect("survey-interior", margin);
    byId("survey-interior").setAttribute("stroke", w.paired ? aqua : gold);
    const marker = byId("survey-position");
    const visible = contains(w);
    marker.style.display = visible ? "" : "none";
    if (visible) {
      marker.setAttribute("cx", width * dx(w)/(w.east-w.west));
      marker.setAttribute("cy", height * (w.north-active.lat)/(w.north-w.south));
    }
    const label = (match ? t("Fenster ", "Window ") : t("Beispiel ", "Example "))+w.id;
    const info = border ? t("Rand je Seite · ", "Margin per side · ")+border+" px" :
                           number(w.width)+" × "+number(w.height)+" px";
    byId("survey-name").textContent = label;
    byId("survey-margin").textContent = info;
    inset.setAttribute("aria-label", label+" · "+info+(visible ? t(" · Auswahl in Weiß", " · Selection in white") : ""));
  }

  function draw(project, flat, active) {
    if (panel.hidden || !data) return;
    example(active);
    const width = projection.clientWidth, height = projection.clientHeight;
    if (!width || !height || !ctx) return;
    const dpr = Math.min(3, Math.max(2, window.devicePixelRatio || 1));
    const W = Math.round(width*dpr), H = Math.round(height*dpr);
    if (canvas.width !== W) canvas.width = W;
    if (canvas.height !== H) canvas.height = H;
    ctx.setTransform(W/width, 0, 0, H/height, 0, 0);
    ctx.clearRect(0, 0, width, height);

    function outline(w, border, colour, weight, fill) {
      const dx = (w.east-w.west)*border/w.width, dy = (w.north-w.south)*border/w.height;
      const west = w.west+dx, east = w.east-dx, north = w.north-dy, south = w.south+dy;
      if (west >= east || south >= north) return;
      const points = [project({lon:west,lat:north}), project({lon:east,lat:north}),
                      project({lon:east,lat:south}), project({lon:west,lat:south})];
      // Never connect through the back hemisphere or across the flat map seam.
      if (points.some(p => !p) || (flat && Math.abs(points[1][0]-points[0][0]) > .5)) return;
      ctx.beginPath();
      for (const [x,y] of points) ctx.lineTo(x*width, y*height);
      ctx.closePath();
      if (fill) {
        ctx.fillStyle = colour+"88";
        ctx.fill();
      }
      ctx.strokeStyle = colour;
      ctx.lineWidth = weight;
      ctx.stroke();
    }
    for (const w of data.windows) {
      const weight = active?.id === w.id ? 1.7 : 1;
      if (size) outline(w, 0, gold+"8c", .6, false);
      outline(w, size?.border || 0, w.paired ? aqua : gold, weight, true);
    }
  }
  return {draw, value: () => panel.hidden ? null : select.value, restore};
}
