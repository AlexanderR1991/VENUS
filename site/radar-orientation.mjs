// North-up orthographic view centred on the mapped site. Unit axes are
// screen right (east), down (south), and toward the viewer. The arrow shows
// only the approximate horizontal look direction, never an incidence angle.
// https://www.jpl.nasa.gov/images/pia00267-venus-cycle-1-2-and-3-images-of-imdr-region/
const rad = Math.PI / 180;
const fixed = x => +x.toFixed(3);

// A great circle with unit normal (x,y,z) projects to an ellipse. Its major
// axis lies on the horizon. The sign of z chooses the front half of the ring.
function arc(x,y,z) {
  const h = Math.hypot(x,y);
  if (h < 1e-6) return ""; // coincides with the limb
  const dx = fixed(35*y/h), dy = fixed(-35*x/h);
  const angle = fixed(Math.atan2(-x,y)/rad);
  return `M${dx} ${dy}A35 ${fixed(35*Math.abs(z))} ${angle} 0 ${z<0?1:0} ${-dx} ${-dy}`;
}

function globe(lat,lon,side) {
  const s = Math.sin(lat*rad), c = Math.cos(lat*rad);
  const meridians = [0,45,90,135].map(deg => {
    const d = (deg-lon)*rad;
    return arc(Math.cos(d), -s*Math.sin(d), -c*Math.sin(d));
  }).join("");
  const equator = arc(0,-c,s);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -56 100 100" fill="none">
    <circle r="35" stroke="#d4e6ed" stroke-width="1.8"/>
    <path d="${meridians}" stroke="#9bb6c5" stroke-width="1.6" opacity=".8"/>
    <path d="${equator}" stroke="#ffc275" stroke-width="3.6"/>
    <path d="M-5 -38V-50L5 -38V-50" stroke="white" stroke-width="3.6" stroke-linejoin="round"/>
    <path transform="scale(${side==="Left"?1:-1} 1)" d="M-44 -3H-24V-11L-8 0L-24 11V3H-44Z"
      fill="#79fff2" stroke="#03151f" stroke-width="2.2" stroke-linejoin="round"/>
    <circle r="5.6" fill="white" stroke="#041320" stroke-width="2.5"/>
  </svg>`;
}

export function orientation(frame, {centre,side,point,shape}, panel) {
  if (!Array.isArray(centre) || centre.length!==2 || !centre.every(Number.isFinite) ||
      Math.abs(centre[0])>90 || !["Left","Right"].includes(side)) return;
  const [lat,lon] = centre, de = document.documentElement.lang==="de";
  const indicator = document.createElement("span");
  indicator.className = "radar-gyro";
  indicator.dataset.look = side;
  indicator.setAttribute("role","img");
  const bearing = side==="Left" ? (de?"West nach Ost":"west to east") : (de?"Ost nach West":"east to west");
  const degrees = value => Math.abs(value).toLocaleString(de?"de":"en",{maximumFractionDigits:2})+"°";
  const site = degrees(lat)+(lat<0?" S":" N")+" · "+degrees((lon%360+360)%360)+(de?" O":" E");
  indicator.setAttribute("aria-label",(de?"Bildgebiet ":"Image area ")+site+(de?" · Norden oben · Radar etwa von ":" · North up · Radar roughly ")+bearing);
  // Keep the marker and the middle of paired close-ups clear.
  if (panel===0 || (panel==null && point?.[0]>700 && point[1]<550)) indicator.classList.add("gyro-left");
  if (shape && shape[1]>3*shape[0] && panel==null) indicator.classList.add("gyro-wide");
  if (panel!=null) indicator.classList.add("gyro-pair");
  // A background keeps the orientation out of the image and measurement layers.
  indicator.style.backgroundImage = 'url("data:image/svg+xml,'+encodeURIComponent(globe(lat,lon,side))+'")';
  frame.append(indicator);
}
