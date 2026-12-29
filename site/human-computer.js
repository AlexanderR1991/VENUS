const t = (de,en) => document.documentElement.lang === "de" ? de : en;
const byId = id => document.getElementById(id);

const doors = [...document.querySelectorAll("[data-doors]")];
function setDoors(button) {
  const open = button.dataset.doors === "2";
  for (const option of doors) option.setAttribute("aria-pressed",String(button === option));
  byId("sealed").style.display = open ? "none" : "inline";
  byId("paths").style.display = open ? "" : "none";
  byId("door-result").value = open ?
    t("2 direkte Wege durch die Mauer.","2 direct routes through the wall.") :
    t("0 direkte Wege an dieser Stelle. Andere Zugänge bleiben möglich.","0 direct routes here. Other entrances are possible.");
}
for (const door of doors) door.onclick = () => setDoors(door);
setDoors(doors[0]);
document.querySelector(".switch-row").hidden = false;
