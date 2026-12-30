const t = (de,en) => document.documentElement.lang === "de" ? de : en;
const byId = id => document.getElementById(id);

// Keep the current selection and let the native anchor handle scrolling and history.
document.querySelector(".return-globe").addEventListener("click",event => {
  if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
  const globe = byId("globe-view");
  if (globe.getAttribute("aria-pressed") === "false") globe.click();
});

// Bookmarks swap only the reading area below the atlas. Keep the globe, the
// reader's current trial and the two independent water sliders mounted.
const main = document.querySelector("main");
const notebook = byId("notebook");
const climate = byId("hypothese");

const trials = [...document.querySelectorAll(".trials-nav a")];
function activate(link) {
  for (const tab of trials) {
    byId(tab.hash.slice(1)).hidden = tab !== link;
    if (tab === link) tab.setAttribute("aria-current","true");
    else tab.removeAttribute("aria-current");
  }
}
function route(initial = false) {
  const target = byId(location.hash.slice(1));
  const swapped = main.classList.contains("reading") !== notebook.contains(target);
  main.classList.toggle("reading",notebook.contains(target));
  if (target !== climate && climate.contains(target)) climate.open = true;
  const panel = target?.closest(".panels > section");
  const match = trials.find(tab => tab.hash.slice(1) === panel?.id);
  if (match || initial || location.hash === "#versuche") activate(match || trials[0]);
  if (target?.matches(".source-note")) target.open = true;
  if (!initial && target && (swapped || match || climate.contains(target))) {
    const destination = target === panel ? match.closest("nav") : target;
    destination.scrollIntoView({block:"start"});
  }
}
route(true);
addEventListener("hashchange",() => route());
// The atlas handles its own record links via pushState, without a hashchange.
document.addEventListener("click",() => {
  if (main.classList.contains("reading") && !notebook.contains(byId(location.hash.slice(1))))
    main.classList.remove("reading");
});
// An already selected fragment does not emit another hashchange.
for (const tab of trials) tab.addEventListener("click",event => {
  if (tab.hash !== location.hash || event.ctrlKey || event.metaKey || event.shiftKey) return;
  event.preventDefault();
  route();
});

const ratio = byId("ratio");
function decode() {
  const width = ratio.valueAsNumber;
  const shape = width === 100 ? t("Kreis","Circle") : t("Ellipse","Ellipse");
  byId("receive").setAttribute("rx",34*width/100);
  byId("decoded").value = width+"% · "+shape;
}
ratio.oninput = decode;
decode();

const plates = {
  edfu:[t("Horustempel · Edfu","Temple of Horus · Edfu"),
    t("Vom Tor unten führt eine gerade Achse durch den Hof bis zum Heiligtum. Die Punkte stehen für Säulen.",
      "A central axis leads from the gate at the bottom through the court to the sanctuary. Dots mark columns.")+
    " E. A. Wallis Budge · The Nile, 1893 · Internet Archive Book Images"],
  tl072:["ST TL072 · ZeptoBars",
    t("Die beiden Hälften liegen fast spiegelbildlich nebeneinander. Der Chip enthält zwei Operationsverstärker.",
      "The two halves are almost mirror images. This chip contains two operational amplifiers.")+
    " © ZeptoBars · CC BY 3.0"],
  dendera:[t("Tempelbezirk · Dendera","Temple complex · Dendera"),
    t("Das Licht zeichnet die Umrisse der Säulen vor dem dunklen Innenraum nach.",
      "The columns stand out against the dark interior.")+" © LBM1948 · 1999 · CC BY-SA 4.0"],
  uln2003:["ULN2003 · ZeptoBars",
    t("Was wie eine Säulenreihe aussieht, sind sieben nebeneinanderliegende Schaltstufen.",
      "What looks like a colonnade is a row of seven switching stages.")+" © Zeptobars.ru · CC BY 3.0"],
  light:[t("Gizeh","Giza")+" · Pléiades", t("Die Schatten lassen die Höhe der drei Bauwerke erahnen. Die Aufnahme entstand am 3. November 2021.",
    "Shadows give a sense of the height of the three buildings. Acquired on 3 November 2021.")+
    " © CNES (2021), Distribution AIRBUS DS [2021], contains Pleiades data processed by Sentinel Hub · CC BY 2.0"],
  echo:[t("Gizeh","Giza")+" · SIR-C/X-SAR", t("Zwei benachbarte Seiten jeder Pyramide werfen das Radarsignal stark zurück. Deshalb erscheinen die drei Pyramiden als helle Dreiecke. Das ganze Bild zeigt die Lage westlich des Nils.",
    "Two adjoining faces of each pyramid reflect the radar signal strongly. This makes the three pyramids appear as bright triangles. The full frame shows their location west of the Nile.")+
    " NASA/JPL · 1994 · PIA01793"],
  mons:["Maxwell Montes · A3", t("Die Pfeile zeigen, in welchen Richtungen sich Helligkeitsmuster im gesamten Feld A3 wiederholen.",
    "The arrows show the directions in which brightness patterns recur across the entire A3 field.")+
    " Magellan · NASA/JPL · USGS · PIA00149-A3"],
  sketch:["Hans Jelitto · P5", t("Im oberen Schnitt steht „Earth“ unter der Königskammer und „Venus“ unter der Königinnenkammer. Die Zuordnung stammt von Hans Jelitto.",
    "In the top drawing, Hans Jelitto placed “Earth” below the King’s Chamber and “Venus” below the Queen’s Chamber.")+
    " © Hans Jelitto · CC BY-NC-SA 4.0"]
};
const box = byId("lightbox"), picture = byId("picture"), reframe = byId("reframe");
let trigger;
function present() {
  const key = trigger.dataset.plate;
  const film = trigger.querySelector(".film");
  const frame = picture.classList.contains("detail") && film ? film : trigger.querySelector("img");
  const copy = frame.cloneNode(true);
  if (copy.tagName === "IMG") copy.loading = "eager";
  picture.replaceChildren(copy);
  const showPatterns = key === "mons" && frame === film && typeof mountMaxwell === "function";
  picture.onscroll = null;
  byId("mx-switch")?.remove();
  if (key === "mons") {
    byId("picture-title").textContent = showPatterns ? t("Maxwell Montes · A3 und Umgebung","Maxwell Montes · A3 and surroundings") : plates.mons[0];
    byId("picture-note").textContent = showPatterns ?
      t("Die Maßklammer zeigt die linke Kante des kleinen dunklen Dreiecks. Wähle einen der drei Rahmen, um die Stelle zu vergrößern.",
        "The bracket marks the left edge of the small dark triangle. Choose one of the three frames to inspect it up close.") +
      " Magellan · NASA/JPL · USGS · PIA00149" : plates.mons[1];
  }
  picture.classList.toggle("mx-comparison", showPatterns);
  if (showPatterns) {
    const study = document.createElement("div");
    picture.append(study);
    mountMaxwell(study);
    const jump = document.createElement("button");
    jump.id = "mx-switch";
    jump.type = "button";
    const atFilm = () => picture.scrollTop > (picture.scrollHeight-picture.clientHeight)/2;
    const update = () => {
      jump.textContent = atFilm() ? t("Muster ↑","Patterns ↑") : "A3 ↓";
    };
    jump.onclick = () => { picture.scrollTop = atFilm() ? 0 : picture.scrollHeight; };
    picture.onscroll = update;
    reframe.before(jump);
    requestAnimationFrame(update);
  }
  picture.scrollTop = picture.scrollLeft = 0;
  reframe.hidden = false;
  reframe.textContent = key === "echo" || key === "mons" ?
    (frame === film ? t("Gesamtbild","Full image") : t("Ausschnitt","Detail")) :
    (picture.classList.contains("zoom") ? t("Einpassen","Fit") : t("Vergrößern","Enlarge"));
}
for (const link of document.querySelectorAll("a[data-plate]")) {
  link.addEventListener("click",event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey || !box.showModal) return;
    event.preventDefault();
    trigger = link;
    const key = link.dataset.plate;
    const [title,note] = plates[key === "full" ? "mons" : key];
    byId("picture-title").textContent = title;
    byId("picture-note").textContent = note;
    byId("original").href = link.href;
    picture.className = key === "echo" || key === "mons" ? "detail" : "";
    present();
    box.showModal();
  });
}
reframe.onclick = () => {
  picture.classList.toggle(["echo","mons"].includes(trigger.dataset.plate) ? "detail" : "zoom");
  present();
};
box.onclose = () => { picture.onscroll = null; picture.replaceChildren(); };
