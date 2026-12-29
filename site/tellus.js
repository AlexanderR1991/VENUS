/* Two different radar looks at the same 80 × 80 T13 cells.
   Reuse the measurements and the exact template in the published comparison. */
const source = "media/radar/T13.svg";

function view(sheet, id, label) {
  const panel = sheet.getElementById(id);
  const copy = panel.nextElementSibling;
  const lines = copy.nextElementSibling;
  const png = panel.getAttributeNS("http://www.w3.org/1999/xlink", "href");
  const score = lines.nextElementSibling.textContent.match(/Formwert\s+(0,\d+)/)?.[1];
  if (panel.previousElementSibling.textContent !== label || !score ||
      !png?.startsWith("data:image/png;base64,") || lines.localName !== "g") {
    throw Error("T13 sheet layout changed");
  }
  const image = new Image(80, 80);
  image.alt = "";
  image.src = png;
  // The annotated copy is below the unmarked image on the source sheet.
  const box = [panel.getAttribute("x"), Number(panel.getAttribute("y")) + Number(copy.getAttribute("y")),
    panel.getAttribute("width"), panel.getAttribute("height")];
  return {image, score, box, lines};
}

class TellusComparison extends HTMLElement {
  async connectedCallback() {
    if (this.querySelector(".t13-field")) return;
    const en = document.documentElement.lang === "en";
    const t = (de, english) => en ? english : de;
    const score = s => en ? s.replace(",", ".") : s;
    const caption = t("Formwert", "Shape score");
    try {
      const response = await fetch(source);
      if (!response.ok) throw Error(response.statusText);
      const sheet = new DOMParser().parseFromString(await response.text(), "image/svg+xml");
      const left = view(sheet, "p1", "Linksblick");
      const right = view(sheet, "p0", "Rechtsblick");
      await Promise.all([left.image.decode(), right.image.decode()]);
      this.innerHTML = `
        <div class="t13-sides">
          <span>${t("Linksblick","Left look")}<small>${caption} ${score(left.score)}</small></span>
          <span>${t("Rechtsblick","Right look")}<small>${caption} ${score(right.score)}</small></span>
        </div>
        <div class="t13-field">
          <svg class="t13-template" aria-hidden="true" hidden></svg>
          <span class="t13-rule" aria-hidden="true"></span>
          <span class="t13-grip" aria-hidden="true">↔</span>
          <input type="range" min="0" max="100" step="1" value="50"
            aria-label="${t("T13 · Trennlinie zwischen den Radaransichten","T13 · Divider between radar views")}">
        </div>
        <div class="t13-controls">
          <a href="${source}" aria-label="${t("T13 · Drei Radaransichten öffnen","T13 · Open all three radar views (German)")}">T13 · 6 × 6 km ↗</a>
          <button type="button" aria-pressed="false">${t("Schablone","Template")}</button>
        </div>`;
      const field = this.querySelector(".t13-field");
      const slider = this.querySelector("input");
      const overlay = this.querySelector(".t13-template");
      const toggle = this.querySelector("button");
      left.image.className = "t13-left";
      field.prepend(right.image, left.image);
      overlay.setAttribute("viewBox", left.box.join(" "));
      overlay.append(document.importNode(left.lines, true));
      toggle.onclick = () => {
        const show = overlay.hasAttribute("hidden");
        overlay.toggleAttribute("hidden", !show);
        toggle.setAttribute("aria-pressed", String(show));
      };
      slider.oninput = () => {
        const n = slider.valueAsNumber;
        field.style.setProperty("--split", n + "%");
        slider.setAttribute("aria-valuetext", t(
          `${n} % Linksblick, ${100-n} % Rechtsblick`,
          `${n}% left look, ${100-n}% right look`
        ));
      };
      slider.oninput();
    } catch (error) {
      // Preserve the plain link in the page if the sheet cannot be decoded.
      console.warn("T13 comparison unavailable", error);
    }
  }
}

customElements.define("tellus-comparison", TellusComparison);
