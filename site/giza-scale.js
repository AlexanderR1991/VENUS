import {elevations, forms} from "./plateau-data.js";

// Same local frame as plateau.js. Pixel (0,0) is a centre, not a corner.
const dx = 96506.43 / 3600, dz = 110852.09 / 3600;
const west = (31.1 - 31.134204) * 96506.43 - dx / 2;
const north = (29.979180 - 30) * 110852.09 - dz / 2;
const x0 = -1365, z0 = -375, width = 2100, height = 1500;
const steps = [30, 75, 150, 300];

// Weight partially covered source cells by their area, so 75 m needs no
// intermediate upsampling. Every level is made directly from SRTM.
function overlaps(first, step, start, span, spacing) {
  const end = first + step;
  const cells = [];
  for (let k = Math.floor((first-start)/spacing); start+k*spacing < end; k++) {
    if (k < 0 || k >= span) throw RangeError("Map exceeds the Giza tile");
    const a = start + k*spacing;
    cells.push([k, Math.min(end, a+spacing) - Math.max(first, a)]);
  }
  return cells;
}

export function gizaGrid(step) {
  if (!steps.includes(step) || elevations.length !== 180*180) throw RangeError("Giza grid");
  const cols = width/step, rows = height/step;
  const xs = Array.from({length:cols}, (_, i) => overlaps(x0+i*step, step, west, 180, dx));
  const ys = Array.from({length:rows}, (_, i) => overlaps(z0+i*step, step, north, 180, dz));
  const cells = new Float64Array(rows * cols);
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      let sum = 0;
      for (const [y, h] of ys[j]) {
        for (const [x, w] of xs[i]) sum += (elevations[y*180+x]-2) * w*h;
      }
      cells[j*cols+i] = sum/(step*step);
    }
  }
  const centres = forms.map(({x,z}) => ({x:x-x0, y:z-z0}));
  return {cols, rows, cells, centres, peak:Math.max(...cells)};
}

const ramp = [[9,28,45], [27,64,78], [66,100,103], [166,119,78], [225,164,101], [255,238,188]];
function paint(canvas, grid) {
  canvas.width = grid.cols;
  canvas.height = grid.rows;
  const ctx = canvas.getContext("2d");
  const frame = ctx.createImageData(grid.cols,grid.rows);
  grid.cells.forEach((value,k) => {
    const level = Math.max(0, Math.min(5,value/25));
    const i = Math.min(4, Math.floor(level));
    for (let c=0;c<3;c++) {
      frame.data[4*k+c] = ramp[i][c] + (ramp[i+1][c]-ramp[i][c]) * (level-i);
    }
    frame.data[4*k+3] = 255;
  });
  ctx.putImageData(frame,0,0);
}

if (typeof customElements !== "undefined") customElements.define("giza-scale", class extends HTMLElement {
  connectedCallback() {
    if (this.querySelector("canvas")) return;
    const en = document.documentElement.lang === "en";
    const t = (de,english) => en ? english : de;
    const names = en ? ["Khufu","Khafre","Menkaure"] : ["Cheops","Chephren","Mykerinos"];
    const fmt = new Intl.NumberFormat(en ? "en" : "de", {maximumFractionDigits:1,minimumFractionDigits:1});
    const first = gizaGrid(30);
    const pins = first.centres.map(({x,y},i) =>
      `<span class="gs-pin" style="left:${100*x/width}%;top:${100*y/height}%"><span>${names[i]}</span></span>`
    ).join("");
    this.innerHTML = `
      <div class="gs-title">
        <span>${t("Gizeh · Höhen","Giza · Elevation")}</span>
        <label><input type="checkbox" data-centres checked>${t("Orte zeigen","Show sites")}</label>
      </div>
      <div class="gs-map">
        <canvas role="img"></canvas>
        <div class="gs-sites">${pins}</div>
        <span class="gs-peak" aria-hidden="true"></span>
        <span class="gs-north" aria-hidden="true">↑ N</span>
        <span class="gs-bar">300 m</span>
      </div>
      <div class="gs-key"><span>0 m</span><i></i><span>125 m</span></div>
      <div class="gs-steps" role="group" aria-label="${t("Rasterweite","Cell size")}">
        ${steps.map(step=>`<button type="button" data-step="${step}">${step} m</button>`).join("")}
      </div>
      <output aria-live="polite" aria-atomic="true"></output>
      <div class="gs-sources">
        <a href="https://github.com/AlexanderR1991/TERRA/blob/d4664b13128ec53aa19c280144ac277a9d69dae6/research/gizeh-01.md">SRTM · TERRA ↗</a>
        <a href="https://github.com/AlexanderR1991/GIZA/blob/ecc25fe55aafa3cad1526bc1f2bb54aa1efa0ba4/data/scales.v1.json">GIZA 07 ↗</a>
        <a href="https://github.com/AlexanderR1991/VENUS/tree/main/research/earth">${t("Rechenweg","Method")} ↗</a>
      </div>`;
    const get = selector => this.querySelector(selector);
    get(".gs-key i").style.background = "linear-gradient(to right,"+ramp.map(rgb => "rgb("+rgb.join(",")+")").join(",")+")";
    const buttons = this.querySelectorAll("button[data-step]");
    const centres = get("[data-centres]");
    const render = step => {
      const grid = step === 30 ? first : gizaGrid(step);
      const canvas = get("canvas");
      paint(canvas,grid);
      const ix = grid.cells.indexOf(grid.peak);
      const col = ix%grid.cols, row = Math.floor(ix/grid.cols);
      const peak = get(".gs-peak");
      peak.style.left = 100*(col+.5)/grid.cols + "%";
      peak.style.top = 100*(row+.5)/grid.rows + "%";
      get(".gs-sites").hidden = !centres.checked;
      const title = t("SRTM-Höhen von Gizeh, Norden oben. ","SRTM elevations of Giza, north up. ");
      const position = t(`Höchste Zelle in Spalte ${col+1}, Zeile ${row+1}.`,
                         `Highest cell at column ${col+1}, row ${row+1}.`);
      canvas.setAttribute("aria-label", title + step + " m. " + position +
        (centres.checked ? " " + names.join(", ") + "." : ""));
      for (const button of buttons) button.setAttribute("aria-pressed", String(+button.dataset.step===step));
      const count = grid.cols+" × "+grid.rows+t(" Zellen"," cells");
      const value = t("Höchste Zelle ","Highest cell ") + fmt.format(grid.peak) + " m";
      get("output").innerHTML = `<span>${count}</span><b>${value}</b>`;
    };
    let step = 30;
    for (const button of buttons) button.onclick = () => render(step = +button.dataset.step);
    centres.onchange = () => render(step);
    render(step);
  }
});
