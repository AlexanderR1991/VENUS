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
  button.setAttribute("aria-expanded", "false");
  percent.before(button);

  const key = document.createElement("div");
  key.id = "survey-key";
  key.innerHTML = `
    <label><input id="survey-visible" type="checkbox" checked aria-controls="survey-overlay">
      ${t("Auf Karte zeigen", "Show on map")}</label>
    <span>${t("Ein Blick", "One look")}</span>
    <span>${t("Beide Blicke", "Both looks")}</span>`;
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
            <clipPath id="survey-clip"><use href="#survey-interior"/></clipPath>
          </defs>
          <rect fill="url(#survey-edge)" stroke="#ffd4ad" id="survey-outline"/>
          <rect id="survey-interior"/>
          <g clip-path="url(#survey-clip)"><g id="survey-cells"/></g>
          <circle r="3" fill="white" stroke="#091219" stroke-width="1.25" id="survey-position"/>
        </svg>
        <div><span id="survey-name"></span><span id="survey-margin"></span></div>
      </div>
    </div>
    <p id="survey-note" role="status"></p>`;
  percent.closest(".scan-heading").after(key, panel);
  const layer = byId("survey-visible");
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
  const cols = 24, rows = 12;
  const gold = "#ffd4ad", aqua = "#8ff9fb";
  const colours = [null, gold+"80", gold, aqua+"80", aqua];
  let data, pending = false, size, lastExample = "";

  // Merge identical horizontal runs vertically once, before the globe rotates.
  // A partial overlap takes the lighter two-look colour. No sub-cell positions
  // can be inferred. A requested but empty second look contributes no colour.
  function blocks(w) {
    if (![w.mask, w.both].every(m => m?.length === cols*rows && /^[012]+$/.test(m))) {
      throw Error("Invalid FMAP masks");
    }
    const result = [], above = [];
    for (let y = 0; y < rows; y++) {
      const start = y*cols;
      for (let x = 0; x < cols;) {
        const i = start+x, one = +w.mask[i], both = +w.both[i];
        if (both > one) throw Error("Invalid FMAP overlap");
        const tone = both ? 2+both : one;
        const left = x++;
        while (x < cols && w.mask[start+x] === w.mask[i] && w.both[start+x] === w.both[i]) x++;
        if (!tone) continue;
        const previous = above[left];
        if (previous?.bottom === y && previous.right === x && previous.tone === tone) {
          previous.bottom++;
        } else {
          const block = {left, top:y, right:x, bottom:y+1, tone};
          result.push(block);
          above[left] = block;
        }
      }
    }
    return result;
  }

  function report() {
    size = data.sizes.find(s => s.side === +select.value);
    const stats = size || data;
    const metric = n => (size ? "≤ " : "≈ ")+number(n)+" km²";
    byId("survey-all").textContent = metric(stats.areaKm2);
    byId("survey-double").textContent = metric(stats.pairedAreaKm2);
    note.textContent = size ?
      t("Obergrenze für mögliche Mittelpunkte. Am schraffierten Rand fehlt Platz für die Prüfung. Datenlücken können die Fläche weiter verkleinern.",
        "Upper bound for possible centres. The hatched margin leaves too little room for the test. Data gaps can reduce the area further.") :
      t("Gold zeigt einen Blick, Türkis beide. Blasse Felder sind teilweise belegt, Lücken bleiben frei. Das Raster zeigt 24 × 12 Felder je Fenster. Die Karte verbreitert feine Linien. Zur Fläche zählen nur gültige Pixel.",
        "Gold shows one look, turquoise both. Faint cells indicate partial coverage. Gaps are blank. Each window has 24 × 12 cells. The map widens fine lines. Only valid pixels count towards area.");
    byId("survey-figures").hidden = false;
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
      for (const w of result.windows) w.blocks = blocks(w);
      data = result;
    } catch (error) {
      note.textContent = t("Flächen nicht verfügbar. Zum erneuten Laden schließen und öffnen.",
                           "Footprints unavailable. Close and reopen to retry.");
      console.warn("FMAP footprints", error);
    } finally {
      pending = false;
    }
    if (layer.checked && data) {
      canvas.hidden = false;
      if (!panel.hidden) report();
      redraw();
    }
  }

  function restore(value) {
    const open = value != null && values.includes(String(value));
    panel.hidden = !open;
    layer.checked = value !== "off";
    canvas.hidden = !layer.checked || !data;
    button.setAttribute("aria-pressed", String(open));
    button.setAttribute("aria-expanded", String(open));
    if (open) select.value = String(value);
    if (open && data) {
      report();
    } else {
      projection.classList.remove("survey-active");
      size = undefined;
      byId("survey-figures").hidden = true;
      if (layer.checked && !data) {
        note.textContent = t("Lade Radarfenster …", "Loading radar windows …");
        load();
      }
    }
    redraw();
  }
  button.onclick = () => restore(panel.hidden ? select.value : null);
  select.onchange = () => restore(select.value);
  layer.onchange = () => restore(layer.checked ? null : "off");

  // The inset shows the same coarse mask at the corrected grid aspect ratio.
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
    const cells = byId("survey-cells");
    cells.setAttribute("transform", "scale("+width/cols+" "+height/rows+")");
    cells.replaceChildren(...w.blocks.map(({left, top, right, bottom, tone}) => {
      const path = document.createElementNS(inset.namespaceURI, "path");
      path.setAttribute("fill", colours[tone]);
      path.setAttribute("d", `M${left} ${top}H${right}V${bottom}H${left}Z`);
      return path;
    }));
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
    if (canvas.hidden || !data) return;
    if (!panel.hidden) example(active);
    const width = projection.clientWidth, height = projection.clientHeight;
    if (!width || !height || !ctx) return;
    const dpr = Math.min(3, Math.max(2, window.devicePixelRatio || 1));
    const W = Math.round(width*dpr), H = Math.round(height*dpr);
    if (canvas.width !== W) canvas.width = W;
    if (canvas.height !== H) canvas.height = H;
    ctx.setTransform(W/width, 0, 0, H/height, 0, 0);
    ctx.clearRect(0, 0, width, height);

    const paths = colours.map(() => new Path2D());
    const selected = !panel.hidden && active?.id ? colours.map(() => new Path2D()) : null;
    function add(path, west, east, north, south) {
      if (west >= east || south >= north) return;
      if (flat && west < 180 && east >= 180) {
        add(path, west, 180-1e-9, north, south);
        add(path, 180, east, north, south);
        return;
      }
      const points = [project({lon:west,lat:north}), project({lon:east,lat:north}),
                      project({lon:east,lat:south}), project({lon:west,lat:south})];
      // Never connect through the back hemisphere or across the flat map seam.
      if (points.some(p => !p) || (flat && Math.abs(points[1][0]-points[0][0]) > .5)) return;
      path.moveTo(points[0][0]*width, points[0][1]*height);
      for (let i=1; i<4; i++) path.lineTo(points[i][0]*width, points[i][1]*height);
      path.closePath();
    }
    const border = size?.border || 0;
    for (const w of data.windows) {
      const target = selected && active.id === w.id ? selected : paths;
      const dx = w.east-w.west, dy = w.north-w.south;
      const bx = border/w.width, by = border/w.height;
      if (size) add(paths[0], w.west, w.east, w.north, w.south);
      for (const b of w.blocks) {
        add(target[b.tone], w.west+dx*Math.max(bx, b.left/cols), w.west+dx*Math.min(1-bx, b.right/cols),
            w.north-dy*Math.max(by, b.top/rows), w.north-dy*Math.min(1-by, b.bottom/rows));
      }
    }
    ctx.lineJoin = "round";
    if (size) {
      ctx.strokeStyle = "#ffffff66";
      ctx.lineWidth = .55;
      ctx.stroke(paths[0]);
    }
    function paint(group, weight) {
      ctx.lineWidth = weight;
      for (let i=1; i<group.length; i++) {
        ctx.fillStyle = ctx.strokeStyle = colours[i];
        ctx.fill(group[i]);
        ctx.stroke(group[i]);
      }
    }
    paint(paths, panel.hidden ? .85 : 1.15);
    if (selected) paint(selected, 1.7);
  }
  const ready=load();
  const windowFor=async id=>{await ready;return data?.windows.find(w=>w.id===id)};
  return {draw, windowFor, value: () => !layer.checked ? "off" : panel.hidden ? null : select.value, restore};
}
