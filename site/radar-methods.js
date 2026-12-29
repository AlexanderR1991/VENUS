(() => {
  "use strict";
  const lang = document.documentElement.lang;
  const de = lang === "de";
  const find = selector => document.querySelector(selector);
  const number = new Intl.NumberFormat(lang).format;
  const percent = new Intl.NumberFormat(lang, {minimumFractionDigits:4, maximumFractionDigits:4}).format;
  async function load(name, draw) {
    try {
      const response = await fetch("media/radar/"+name+".json", {cache:"no-cache"});
      if (!response.ok) throw Error(response.status);
      draw(await response.json());
    } catch (error) {
      // Keep the images and article usable. A missing measurement must not read as zero.
      console.warn(name, error);
    }
  }

  function svg(tag, attributes) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k,v] of Object.entries(attributes)) node.setAttribute(k, v);
    return node;
  }
  function annotate(scene, ...shapes) {
    const overlay = svg("svg", {viewBox:"0 0 1024 512", fill:"none", "aria-hidden":"true"});
    overlay.append(...shapes);
    find(scene+" .plate-raster").append(overlay);
    const button = find(scene+" button");
    button.hidden = false;
    button.addEventListener("click", () => {
      const on = button.getAttribute("aria-pressed") !== "true";
      button.setAttribute("aria-pressed", String(on));
      overlay.toggleAttribute("hidden", !on);
    });
  }
  const gold = "#ffcf80";
  const grid = svg("path", {d:"M256 0V512 M512 0V512 M768 0V512 M0 256H1024",
    stroke:"#fff", "stroke-opacity":.66, "stroke-dasharray":"4 5"});
  const box = svg("rect", {x:512, y:0, width:256, height:256, stroke:gold, "stroke-width":2.5});
  const label = svg("text", {x:529, y:48, fill:gold, stroke:"#152029", "stroke-width":3,
    "paint-order":"stroke", "font-size":38, "font-family":"monospace", "font-weight":"bold"});
  label.textContent = "A3";
  annotate("#maxwell", grid, box, label);

  load("lines", lines => {
    // USGS OFR 98-104, table 1: 40.082 N, 331.527 E, radius 9.7 km.
    // Project into the published PIA00472 footprint (1537 × 768 cells at 75 m).
    const rim = svg("ellipse", {
      cx:(331.527-330.68762751)/(332.11221023-330.68762751)*1024,
      cy:(40.27290707-40.082)/(40.27290707-39.72750352)*512,
      rx:9.7/.075*1024/1537, ry:9.7/.075*512/768,
      stroke:"#9ff9f3", "stroke-width":1.8, "stroke-dasharray":"6 5"
    });
    const segments = lines.PIA00472.map(s => svg("line", {
      x1:s.x1*1024, y1:s.y1*512, x2:s.x2*1024, y2:s.y2*512,
      stroke:gold, "stroke-width":3.4, "stroke-linecap":"round"
    }));
    annotate("#jeanne", rim, ...segments);
  });

  load("scan-progress", scan => {
    const values = {percent:scan.percent, areaKm2:scan.areaKm2, windows:scan.windows, views:scan.visual?.views};
    for (const [key,value] of Object.entries(values)) {
      if (!Number.isFinite(value)) continue;
      find('[data-count="'+key+'"]').textContent = key === "percent" ?
        percent(value)+(de ? " %" : "%") : number(value)+(key === "areaKm2" ? " km²" : "");
    }
  });
  load("priorities", ({scale, counts, records}) => {
    for (const colour of scale) {
      const row = find('#method-grades [data-grade="'+colour.key+'"]');
      if (!row) continue;
      row.style.setProperty("--tone", colour.hex);
      row.querySelector("dt").textContent = colour[lang];
      row.querySelector(".grade-count").textContent = number(counts[colour.key]);
    }
    for (const article of document.querySelectorAll("[data-scene]")) {
      const record = records["radar:"+article.dataset.scene];
      const grade = scale.find(c => c.key === record?.grade);
      if (!grade) continue;
      const badge = article.querySelector(".scene-grade");
      badge.style.setProperty("--tone", grade.hex);
      badge.textContent = grade[lang];
      badge.hidden = false;
    }
    const field = scale.find(c => c.key === records["direction:PIA00149-A3"]?.grade);
    if(field) {
      find("#field-grade").textContent = " · "+field[lang];
      find("#field-grade").style.color = field.hex;
    }
    const total = number(Object.keys(records).length);
    find("#method-total").textContent = de ?
      "Die "+total+" Bewertungen betreffen teils denselben Ort." :
      "The counts cover "+total+" entries. Several can refer to the same location.";
  });
  function followSection() {
    const hash = location.hash;
    if (hash === "#layers") find("#layers").open = true;
    find(".guide-nav [hreflang]").hash = document.getElementById(hash.slice(1)) ? hash : "";
  }
  followSection();
  window.addEventListener("hashchange", followSection);
})();
