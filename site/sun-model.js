// Hans Jelitto, P5 (March 2025), §§3.4.3, 3.4.11–12, tables 3–4.
// The projection and endpoint-constrained triangle fit below are our own.
const source = "https://pyramiden-jelitto.de/p5-manual-03-2025.pdf";
const radians = Math.PI / 180;
const subtract = (a,b) => a.map((v,i) => v-b[i]);
const dot = (a,b) => a.reduce((s,v,i) => s+v*b[i],0);
const norm = v => Math.hypot(...v);

// Local metres in P5 chamber coordinates (north, up, east).
const centreSun = [-21.78,-17.38,-8.76];
const eastSun = [-21.76,-17.44,2.68];
export function sunProjection(deg) {
  if (!Number.isFinite(deg) || deg < 0 || deg > 90) throw RangeError("Projection angle");
  const [north,up,east] = subtract(eastSun,centreSun);
  // North remains up on screen. Rotate around north from section to plan.
  const x = east*Math.sin(deg*radians) - up*Math.cos(deg*radians);
  return {x,y:north,projected:Math.hypot(x,north),spatial:Math.hypot(north,up,east)};
}

// Mercury, Venus, Earth in AU at the two model dates in 3088.
const april = [[-.022641,.305891,.020564],[-.708259,-.122694,.041627],[-.881019,-.470443,-.000002]];
const may = [[.034394,-.464467,-.031224],[-.120230,-.715090,.004569],[-.328133,-.955359,.000001]];
// Architectural vectors use north, west, up. Chamber axis uses east-wall centres.
const chamberAxis = [-5.59,0,74.40];
const plateauHeights = [[17.07,7.683],[-2.57,-12.68],[75.99,68.77]];
const axis = t => subtract(t[2],t[0]);
const angle = (a,b) => Math.acos(Math.max(-1,Math.min(1,dot(a,b)/norm(a)/norm(b)))) / radians;
function shape(t) {
  const a = subtract(t[1],t[0]), b = axis(t), bb = dot(b,b);
  const u = dot(a,b)/bb;
  return [u,Math.sqrt(Math.max(0,dot(a,a)/bb-u*u))];
}
export function plateauFit(choice) {
  if (!Number.isInteger(choice) || !plateauHeights[choice]) throw RangeError("Reference point");
  const [khafre,khufu] = plateauHeights[choice];
  const geometry = [[0,0,0],[385.33,-240.04,khafre],[739.19,-574.45,khufu]];
  return {
    miss: norm(subtract(shape(geometry),shape(may))) * norm(axis(geometry)),
    skyAngle: angle(axis(april),axis(may)),
    siteAngle: angle(chamberAxis,axis(geometry))
  };
}

function ray(deg) {
  const a = deg*radians, c = Math.cos(a), s = Math.sin(a);
  return `<svg viewBox="0 0 94 61" aria-hidden="true">
    <path d="M25 51H87" stroke="#718896"/>
    <path d="M25 51l${44*c} ${-44*s} M46 51A21 21 0 0 0 ${25+21*c} ${51-21*s}" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="25" cy="51" r="2.6" fill="currentColor"/></svg>`;
}

if (typeof customElements !== "undefined" && !customElements.get("sun-model")) {
  customElements.define("sun-model",class extends HTMLElement {
    connectedCallback() {
      if (this.querySelector(".sm-plot")) return;
      const en = document.documentElement.lang.startsWith("en");
      const t = (de,english) => en ? english : de;
      const number = (v,places=2) => v.toFixed(places).replace(".",en ? "." : ",");
      const metre = v => number(v)+" m";
      const $ = sel => this.querySelector(sel);
      const points = t(["Schwerpunkte","Basismitten","Spitzen"],["Centroids","Base centres","Apexes"]);
      const grid = Array.from({length:15},(_,i) => `M${18+24*i} 12v120`).join("");
      this.innerHTML = `
        <div class="sm-caption">${t("Zwei Orte für die Sonne","Two positions for the Sun")}</div>
        <div class="sm-intro">${t("Jelitto berechnete die Position der Sonne im Modell der Cheops-Pyramide zweimal. Einmal nahm er die Raummitten als Bezug, einmal die Mitten der Ostwände.","Jelitto calculated the Sun’s position in his model of the Great Pyramid twice, using the chamber centres and then the centres of their east walls.")}</div>
        <div class="sm-plot">
          <div class="sm-values">
            <span>${t("Im Bild","In view")}<output data-distance></output></span>
            <span>${t("Im Raum","In space")}<b>${metre(sunProjection(0).spatial)}</b></span>
          </div>
          <svg viewBox="0 0 372 148" role="img" aria-label="${t("Zwei berechnete Sonnenpositionen. Norden ist oben. Der Maßstab bleibt gleich.","Two modelled Sun positions. North is up. The scale stays fixed.")}">
            <path d="${grid} M18 24H354M18 48H354M18 72H354M18 96H354M18 120H354" stroke="#94b7c51c"/>
            <path d="M18 72H354M186 10V134" stroke="#86afb567" stroke-dasharray="2 5"/>
            <path data-span stroke="#e9f2f3" stroke-width="1.25"/>
            <g data-first class="sm-first">
              <path d="M-7 -8l-11 -15h-17" stroke="currentColor" fill="none"/>
              <text x="-18" y="-29" text-anchor="end">S₁</text>
              <circle r="16" stroke="currentColor" stroke-opacity=".33" fill="none"/>
              <circle r="10" stroke="currentColor" stroke-width="2" fill="#060b10"/>
            </g>
            <g data-second class="sm-second">
              <path d="M6 -7l12 -16h17" stroke="currentColor" fill="none"/>
              <text x="18" y="-29">S₂</text>
              <circle r="14" opacity=".12" fill="currentColor"/>
              <circle r="5.6" fill="currentColor"/>
            </g>
            <path d="M20 118v5h48v-5M330 128v-19m-4 5 4-6 4 6" fill="none" stroke="#c3d6e0"/>
            <text x="76" y="128">2 m</text><text x="339" y="125">N</text>
            <text data-degree x="186" y="126" text-anchor="middle"></text>
          </svg>
          <div class="sm-legend"><span class="sm-first">S₁ · ${t("Raummitten","Chamber centres")}</span><span class="sm-second">S₂ · ${t("Ostwände","East walls")}</span></div>
        </div>
        <div class="sm-controls">
          <button type="button" data-view="0">${t("Schnitt","Section")}</button>
          <input type="range" min="0" max="90" value="0" step="1" aria-label="${t("Vom Nord-Süd-Schnitt zum Grundriss drehen","Rotate from north–south section to plan")}">
          <button type="button" data-view="90">${t("Grundriss","Plan")}</button>
        </div>
        <div class="sm-note">${t("Der Schnitt blendet die Ost-West-Richtung aus. Die rund 6 cm liegen innerhalb der Modellunsicherheit. Beide Punkte sind berechnet. Ein Hohlraum ist damit nicht belegt.","The section hides the east–west separation. The remaining 6 cm fall within model uncertainty. Both points are calculated and neither establishes a hidden chamber.")}</div>
        <details>
          <summary>${t("Wie gut passt das Planetendreieck?","How well does the planetary triangle fit?")}</summary>
          <div class="sm-intro">${t("Wir legen Merkur auf Mykerinos und die Erde auf Cheops. Dann drehen wir das Dreieck um diese Achse, bis Venus Chephren am nächsten kommt. Wähle die Bezugspunkte aller drei Pyramiden.","Align Mercury with Menkaure and Earth with Khufu. Rotate around this axis to bring Venus as close as possible to Khafre. Choose the reference points on all three pyramids.")}</div>
          <div class="sm-points">${points.map((label,i) => `<button type="button" data-point="${i}">${label}</button>`).join("")}</div>
          <div class="sm-result">${t("Abstand Venus–Chephren","Venus–Khafre gap")}<output data-miss></output></div>
          <div class="sm-note">${t("Passen die Kammern und das Plateau auch mit derselben Drehung? Vergleiche die Merkur–Erde-Achse am 17. April und 31. Mai 3088 mit den zugeordneten Achsen in Gizeh.","Can one rotation fit both the chambers and the plateau? Compare the Mercury–Earth axis on 17 April and 31 May 3088 with the corresponding axes at Giza.")}</div>
          <div class="sm-angles">
            <span class="sm-second" data-sky></span><span class="sm-first" data-site></span>
          </div>
          <div class="sm-note">${t("Eine gemeinsame Drehung müsste den Winkel erhalten. Innen gelten die Ostwandmitten der unterirdischen Kammer und der Königskammer. Die Termine gehören zum Modell. Der Abstand ist unsere eigene Rechnung mit angepasstem Maßstab.","A single rotation would preserve this angle. Inside we use the east-wall centres of the subterranean and King’s chambers. The dates belong to the model. The gap is our own calculation after fitting the scale.")}</div>
        </details>
        <a class="sm-source" href="${source}#page=108">${t("Jelitto · P5 · Abb. 23 und 25","Jelitto · P5 · Figs. 23 and 25")} ↗</a>`;
      const slider = $("input");
      const project = deg => {
        slider.value = String(deg);
        const {x,y,projected} = sunProjection(deg);
        const first = [186-x*12,72+y*12], second = [186+x*12,72-y*12];
        const distance = projected < 1 ? number(projected*100,1)+" cm" : metre(projected);
        $("[data-first]").setAttribute("transform",`translate(${first})`);
        $("[data-second]").setAttribute("transform",`translate(${second})`);
        $("[data-span]").setAttribute("d",`M${first}L${second}`);
        $("[data-distance]").textContent = distance;
        $("[data-degree]").textContent = deg+"°";
        slider.setAttribute("aria-valuetext",deg+"° · "+distance);
        for (const b of this.querySelectorAll("[data-view]")) b.setAttribute("aria-pressed",+b.dataset.view===deg);
      };
      const compare = choice => {
        const {miss,skyAngle,siteAngle} = plateauFit(choice);
        $("[data-miss]").textContent = metre(miss);
        $("[data-sky]").innerHTML = ray(skyAngle)+t("Planeten","Planets")+" · "+number(skyAngle,1)+"°";
        $("[data-site]").innerHTML = ray(siteAngle)+t("Gizeh","Giza")+" · "+number(siteAngle,1)+"°";
        for (const b of this.querySelectorAll("[data-point]")) b.setAttribute("aria-pressed",+b.dataset.point===choice);
      };
      slider.oninput = () => project(+slider.value);
      for (const b of this.querySelectorAll("[data-view]")) b.onclick = () => project(+b.dataset.view);
      for (const b of this.querySelectorAll("[data-point]")) b.onclick = () => compare(+b.dataset.point);
      project(0);
      compare(0);
    }
  });
}
