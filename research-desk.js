// The original addresses still work as bookmarks and without JavaScript.
if (window === window.top && typeof HTMLDialogElement !== "undefined" &&
    HTMLDialogElement.prototype.showModal) {
  const en = document.documentElement.lang === "en";
  const t = (de, english) => en ? english : de;
  const local = file => new URL(file, import.meta.url);
  const pages = new Map([
    ["plateau.html", "plateau"], ["plateau-en.html", "plateau"],
    ["jelitto.html", "jelitto"], ["jelitto-en.html", "jelitto"],
    ["human-computer.html", "human"], ["human-computer-en.html", "human"],
    ["zawyet/viewer.html", "vat"]
  ].map(([file,kind]) => [local(file).pathname,kind]));
  const titles = {plateau:t("Gizeh in 3D","Giza in 3D"),jelitto:"Hans Jelitto",human:"The Human Computer",vat:"Zawyet el-Aryan"};
  const desk = document.createElement("dialog");
  desk.id = "research-desk";
  desk.setAttribute("aria-labelledby","desk-title");
  desk.innerHTML = `
    <div class="desk-top">
      <button type="button" data-desk-back hidden aria-label="${t("Zum Modell","Back to model")}">←</button>
      <h2 id="desk-title"></h2>
      <a data-desk-page target="_blank" rel="noopener" aria-label="${t("In neuem Tab öffnen","Open in new tab")}"><span>${t("Eigene Seite","Full page")}</span><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M3 13 13 3M4 3h9v9"/></svg></a>
      <button type="button" data-desk-close autofocus aria-label="${t("Schließen","Close")}">×</button>
    </div>
    <div class="desk-pane"><p role="status"></p></div>`;
  const pane = desk.querySelector(".desk-pane"), status = pane.querySelector("p");
  const full = desk.querySelector("[data-desk-page]"), back = desk.querySelector("[data-desk-back]");
  const close = desk.querySelector("[data-desk-close]");
  let frame, trigger, previous;
  document.body.append(desk);

  function page(url) {
    if (url.origin !== location.origin) return;
    const kind = pages.get(url.pathname);
    if (kind === "plateau" && url.hash && !/^#(welt|gizeh|nil|zawyet|cheops|form|planeten|terra)(\/[-a-z0-9]+)?$/.test(url.hash)) return;
    return kind;
  }
  function plainLink(event) {
    if (event.defaultPrevented || event.button || event.altKey || event.ctrlKey ||
        event.metaKey || event.shiftKey) return;
    const a = event.target.closest?.("a[href]");
    return typeof a?.href === "string" && (!a.target || a.target === "_self") && !a.hasAttribute("download") ? a : null;
  }

  // Inside the frame, keep native scene controls, links and search intact.
  // Never load the home page or off-site content into the same frame.
  function follow(event, win) {
    const link = plainLink(event);
    if (!link) return;
    const url = new URL(link.href);
    const current = new URL(win.location.href);
    if (!["http:","https:","file:"].includes(url.protocol)) return;
    event.preventDefault();
    if (page(url)) {
      if (url.pathname === current.pathname && url.search === current.search) {
        win.location.replace(url.href);
      } else {
        openPage(url, page(current) === "vat" ? null : current);
      }
    } else if (page(current) === "vat" && link.id === "back") {
      openPage(previous || local(t("plateau.html#zawyet/vessel","plateau-en.html#zawyet/vessel")));
    } else if (url.origin === location.origin && url.pathname === local(t("index.html","en.html")).pathname &&
               !url.search && document.getElementById(url.hash.slice(1))) {
      desk.close();
      if (location.hash !== url.hash) location.hash = url.hash;
      else document.getElementById(url.hash.slice(1)).scrollIntoView();
    } else {
      location.assign(url.href);
    }
  }

  function catalogue(doc) {
    const nav = doc.createElement("nav");
    nav.className = "desk-chapters";
    nav.setAttribute("aria-label",t("Hans Jelitto · Kapitel","Hans Jelitto · Sections"));
    const sections = [...doc.querySelectorAll("main > section")];
    const tabs = sections.map(section => {
      const link = doc.createElement("a");
      link.textContent = section.dataset.tab || section.querySelector("h1,h2").textContent;
      link.href = "#" + (section.id || section.getAttribute("aria-labelledby"));
      nav.append(link);
      return link;
    });
    doc.querySelector("main").prepend(nav);
    return () => {
      const target = doc.getElementById(doc.location.hash.slice(1))?.closest("section") || sections[0];
      sections.forEach((section,i) => {
        section.hidden = target !== section;
        if (section.hidden) tabs[i].removeAttribute("aria-current");
        else tabs[i].setAttribute("aria-current","page");
      });
      doc.defaultView.scrollTo(0,0);
    };
  }

  function mount(el) {
    const doc = el.contentDocument;
    const kind = doc && page(new URL(doc.URL));
    if (!kind || !doc.querySelector({plateau:"#model",jelitto:"#werk",human:"#evidence",vat:"#wanne"}[kind])) {
      status.textContent = t("Die Ansicht fehlt. Öffne die eigene Seite oben.","View unavailable. Open the full page above.");
      return;
    }
    const win = doc.defaultView;
    doc.body.dataset.deskPanel = kind;
    doc.addEventListener("click", event => follow(event,win));
    doc.addEventListener("keydown", event => {
      if (event.key !== "Escape" || event.defaultPrevented || event.isComposing ||
          doc.querySelector("dialog[open]") || doc.fullscreenElement) return;
      event.preventDefault();
      // The scene handles its own enlarged view and the pit's measurement tools.
      if (kind !== "vat" && !doc.body.classList.contains("big")) desk.close();
    });
    const update = kind === "jelitto" ? catalogue(doc) : () => {};
    function sync() {
      full.href = win.location.href;
      update();
    }
    win.addEventListener("hashchange",sync);
    const sheet = doc.createElement("link");
    sheet.rel = "stylesheet";
    sheet.href = document.querySelector('link[href^="research-desk.css"]')?.href || local("research-desk.css").href;
    sheet.onload = sheet.onerror = () => {
      if (frame !== el) return;
      sync();
      win.scrollTo(0,0);
      status.textContent = "";
      el.removeAttribute("aria-busy");
    };
    doc.head.append(sheet);
  }

  function openPage(url, parent = null) {
    const kind = page(url);
    previous = parent;
    back.hidden = !previous;
    if (previous) back.setAttribute("aria-label",page(previous) === "jelitto" ?
      t("Zurück zu Hans Jelitto","Back to Hans Jelitto") : page(previous) === "human" ?
      t("Zurück zur Beweislage","Back to the evidence") : t("Zum Modell","Back to model"));
    full.href = url.href;
    desk.querySelector("#desk-title").textContent = titles[kind];
    status.textContent = t("Ansicht wird geladen …","Loading view …");
    frame?.remove();
    const el = document.createElement("iframe");
    frame = el;
    el.setAttribute("aria-busy","true");
    el.title = titles[kind];
    el.addEventListener("load", () => {if (frame === el) mount(el)});
    el.src = url.href;
    pane.append(el);
    if (!desk.open) desk.showModal();
    close.focus({preventScroll:true});
  }
  back.onclick = () => openPage(previous);
  close.onclick = () => desk.close();
  desk.addEventListener("close", () => {
    if (desk.open) return;
    frame?.remove();
    frame = previous = null;
    trigger?.focus({preventScroll:true});
    trigger = null;
  });
  desk.addEventListener("click",event => {
    if (event.target !== desk) return;
    const r = desk.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) desk.close();
  });
  window.addEventListener("message",event => {
    if (frame && event.source === frame.contentWindow && event.origin === location.origin &&
        event.data === "vera:zawyet:close") desk.close();
  });
  document.addEventListener("click",event => {
    const a = plainLink(event);
    if (!a || desk.open || desk.contains(a)) return;
    const url = new URL(a.href);
    if (!page(url)) return;
    event.preventDefault();
    trigger = a;
    openPage(url);
  });
}
