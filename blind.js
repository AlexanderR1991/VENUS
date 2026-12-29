/* One version per background. No answers leave this page. */
(() => {
  const host = document.getElementById("blindtest");
  if (!host) return;
  const en = document.documentElement.lang === "en";
  const t = (de, english) => en ? english : de;
  const find = selector => host.querySelector(selector);
  host.innerHTML = `
    <div class="bt-intro">
      <div class="folio">${t("Blindtest · 7 Bilder","Blind test · 7 images")}</div>
      <h2>${t("Siehst du das Muster?", "Can you spot the pattern?")}</h2>
      <p>${t("In einige Radarbilder der Venus haben wir ein Quadrat aus vier hellen und dunklen Dreiecken eingesetzt. Haben wir dieses Bild verändert?",
        "We added a square of four light and dark triangles to some radar images of Venus. Is there one in this image?")}</p>
    </div>
    <figure>
      <div class="bt-film">
        <div class="bt-stage">
          <img width="144" height="144" alt="" hidden>
          <svg viewBox="0 0 144 144" aria-hidden="true">
            <path fill="none" stroke="currentColor" vector-effect="non-scaling-stroke" stroke-width="2"></path>
          </svg>
        </div>
      </div>
      <figcaption>
        <span data-location>Magellan · USGS</span>
        <span class="bt-scale">${t("10,8 km breit","10.8 km wide")}</span>
      </figcaption>
    </figure>
    <div class="bt-lab">
      <div class="bt-status"><span data-round></span><span class="bt-strip" aria-hidden="true"></span></div>
      <div class="bt-choices" hidden>
        <button type="button" data-choice="yes">${t("Ja, eingesetzt","Yes, added")}</button>
        <button type="button" data-choice="no">${t("Nein, unverändert","No, unchanged")}</button>
      </div>
      <div data-blind-result role="status" aria-atomic="true"></div>
      <div class="bt-actions" hidden>
        <button type="button" data-action="next">${t("Nächstes Bild","Next image")} →</button>
        <button type="button" data-action="restart">${t("Neue Runde","Play again")} ↻</button>
        <button type="button" data-action="original"></button>
      </div>
      <small>${t("Deine Antworten bleiben auf dieser Seite.","Your answers stay on this page.")}
        <a href="https://github.com/AlexanderR1991/VENUS/tree/main/research/blind">${t("Versuch & Quellen","Method & sources")} ↗</a>
      </small>
    </div>`;
  const image = find("img"), mark = find("path"), status = find("[data-blind-result]");
  const choices = find(".bt-choices"), actions = find(".bt-actions");
  const next = find('[data-action="next"]'), restart = find('[data-action="restart"]');
  const original = find('[data-action="original"]'), strip = find(".bt-strip");
  let deck, index, correct, machine, strict, answered, showingOriginal;
  const uri = view => "data:image/png;base64," + view.png;
  function shuffle(items) {
    for (let i = items.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [items[i],items[j]] = [items[j],items[i]];
    }
    return items;
  }
  function start(cases, focus = false) {
    // Randomise order and membership separately to avoid a predictable sequence.
    const n = Math.random() < .5 ? 3 : 4;
    deck = shuffle(shuffle([...cases]).map((sample, i) => ({
      sample, added: i < n, view: i < n ? (i%2 ? sample.added : sample.adjacent) : sample.base
    })));
    index = correct = machine = strict = 0;
    strip.replaceChildren(...deck.map(() => document.createElement("i")));
    show(focus);
  }
  function failure() {
    choices.hidden = actions.hidden = image.hidden = true;
    mark.removeAttribute("d");
    status.textContent = t("Die Testbilder konnten nicht geladen werden.","The test images could not be loaded.");
  }
  async function show(focus) {
    const {sample, view} = deck[index];
    answered = showingOriginal = false;
    actions.hidden = choices.hidden = image.hidden = true;
    mark.removeAttribute("d");
    host.dataset.trial = String(index + 1);
    strip.children[index].className = "current";
    find("[data-round]").textContent = t("Bild ","Image ") + (index + 1) + " / " + deck.length;
    find("[data-location]").textContent = sample.name + " · Magellan";
    image.alt = t("Radarbild von ","Radar image of ") + sample.name;
    image.src = uri(view);
    status.textContent = "";
    try {
      await image.decode();
      image.hidden = choices.hidden = false;
      if (focus) find("[data-choice]").focus({preventScroll:true});
    } catch { failure(); }
  }
  function compare() {
    const {sample, view} = deck[index];
    const {x,y,side_px,deg} = sample.pose;
    image.src = uri(showingOriginal ? sample.base : view);
    image.alt = sample.name + (showingOriginal ? t(" · Ausgangsbild"," · Base image") :
      t(" · Eingesetztes Quadrat in Türkis"," · Added square outlined in turquoise"));
    original.textContent = showingOriginal ? t("Muster zeigen","Show pattern") : t("Ausgangsbild","Show original");
    const r = side_px/2;
    mark.setAttribute("transform", `translate(${x+.5} ${y+.5}) rotate(${deg})`);
    mark.setAttribute("d", showingOriginal ? "" : `M-${r} -${r}H${r}V${r}H-${r}Z`);
  }
  function decide(yes) {
    if (answered || choices.hidden) return;
    answered = true;
    const {sample, added, view} = deck[index];
    const right = yes === added, last = index === deck.length-1;
    correct += Number(right);
    strict += Number(view.strict === added);
    machine += Number(view.detected === added);
    strip.children[index].className = right ? "hit" : "miss";
    choices.hidden = true;
    const side = (sample.pose.side_px * .075).toLocaleString(en ? "en" : "de");
    const verdict = document.createElement("strong");
    verdict.textContent = right ? t("Richtig.","Correct.") : t("Diesmal nicht.","Not this time.");
    const fact = added ? t(` Quadrat eingesetzt · ${side} km Seitenlänge.`,` Square added · ${side} km per side.`) :
      t(" Wir haben nichts eingesetzt."," We added nothing.");
    const algorithm = document.createElement("span");
    const decision = hit => hit ? t("Ja","Yes") : t("Nein","No");
    algorithm.textContent = t("Bisheriger Filter · ","Original filter · ")+decision(view.detected)+
      t(" / Mit Zusatzprüfung · "," / With extra check · ")+decision(view.strict);
    status.replaceChildren(verdict, fact, algorithm);
    if (last) {
      const total = document.createElement("b");
      total.textContent = t(`Richtig entschieden · Du ${correct}/7 · Bisher ${machine}/7 · Neu ${strict}/7`,
        `Correct · You ${correct}/7 · Original ${machine}/7 · New ${strict}/7`);
      status.append(total);
    }
    actions.hidden = false;
    next.hidden = last;
    restart.hidden = !last;
    original.hidden = !added;
    if (added) compare();
    (last ? restart : next).focus({preventScroll:true});
  }
  find('[data-choice="yes"]').onclick = () => decide(true);
  find('[data-choice="no"]').onclick = () => decide(false);
  original.onclick = () => {showingOriginal = !showingOriginal; compare()};
  next.onclick = () => {index++; show(true)};
  async function load() {
    status.textContent = t("Radarbilder werden geladen …", "Loading radar images …");
    try {
      const response = await fetch("media/radar/blind.json");
      if (!response.ok) throw Error();
      const data = await response.json();
      if (data.version !== 2 || data.cases.length !== 7 || data.size !== 144 || data.spacing_m !== 75) throw Error();
      restart.onclick = () => start(data.cases, true);
      start(data.cases);
    } catch { failure(); }
  }
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      if (!entries.some(entry => entry.isIntersecting)) return;
      observer.disconnect();
      load();
    }, {rootMargin:"600px"});
    observer.observe(host);
  } else load();
})();
