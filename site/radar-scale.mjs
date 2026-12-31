// Distances in the map plane. Use the corrected FMAP grid, never the JPEG dimensions.
export const cellKm = .075;

export function scaleBar(span, {unit="km", panels=1, panel=0, suffix=""}={}) {
  if(!Number.isFinite(span) || span<=0) throw RangeError("Invalid image span");
  // A 1, 2 or 5 step occupying roughly one fifth of the visible panel.
  const target=span/5, decade=10**Math.floor(Math.log10(target));
  const step=[1,2,5,10].map(n=>n*decade).reduce((a,b)=>target<Math.sqrt(a*b)?a:b);
  const bar=document.createElement("span"), label=document.createElement("span");
  bar.className="radar-scale";
  bar.style.width=100*step/(span*panels)+"%";
  if(panel) bar.style.left="calc("+100*panel/panels+"% + var(--inset))";
  const metres=unit==="km" && step<1;
  const value=metres ? step*1000 : step;
  label.textContent=value.toLocaleString(document.documentElement.lang)+" "+(metres?"m":unit)+suffix;
  bar.append(label);
  return bar;
}

// Two 300 px crops side by side. Do not label an empty half.
export function detailScales(frame, paired) {
  frame.append(scaleBar(300*cellKm,{panels:2}));
  if(paired) frame.append(scaleBar(300*cellKm,{panels:2,panel:1}));
}

// A perspective view, an unregistered regional photo or a local file has no reliably
// calibrated ground span. Only use this with an image filling its parent.
export function pixelScale(img) {
  if(img.naturalWidth) img.parentElement.append(scaleBar(img.naturalWidth,{unit:"px"}));
}
