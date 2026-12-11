import "./style.css";
import * as api from "./api";
import { SystemView } from "./view";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

function fmtKg(kg: number): string {
  return kg >= 1e6 ? `${(kg / 1e6).toFixed(kg >= 1e7 ? 0 : 1)} kt` : `${(kg / 1e3).toFixed(1)} t`;
}

function bodyInfo(b: api.Body): string {
  const orbit = b.kind === "moon"
    ? `${Math.round(b.a_km).toLocaleString()} km from ${b.parent}`
    : `${(b.a_km / 149_597_870.7).toFixed(2)} AU from ${b.parent}`;
  const period = b.period_days > 730
    ? `${(b.period_days / 365).toFixed(1)} years`
    : `${b.period_days.toFixed(1)} days`;
  return `
    <h2>${b.name}</h2>
    <dl>
      <dt>Kind</dt><dd>${b.kind.replace("_", " ")}</dd>
      <dt>Orbit</dt><dd>${orbit}</dd>
      <dt>Period</dt><dd>${period}</dd>
      <dt>Mass</dt><dd>${b.mass_kg.toExponential(2)} kg</dd>
      <dt>Radius</dt><dd>${Math.round(b.radius_km).toLocaleString()} km</dd>
    </dl>`;
}

function shipInfo(s: api.ShipState): string {
  const rows = Object.entries(s.stores_kg)
    .map(([k, v]) => `<dt>${k}</dt><dd>${fmtKg(v)}</dd>`).join("");
  return `<h2>${s.name}</h2><p>Docked at ${s.docked_at} · crew ${s.crew}</p><dl>${rows}</dl>`;
}

async function start(): Promise<void> {
  const system = await api.getSystem();
  const view = new SystemView($("view"), $("labels"), system);
  const info = $<HTMLElement>("info");
  let state = await api.getState();
  let selected: api.Body | null = null;

  const showInfo = () => {
    info.hidden = false;
    info.innerHTML = selected ? bodyInfo(selected) : shipInfo(state.ship);
  };
  view.onSelect = (b) => {
    selected = b;
    showInfo();
  };

  const speeds = $("speeds");
  const render = (s: api.GameState) => {
    state = s;
    $("date").textContent = s.date;
    $("play").textContent = s.running ? "Pause" : "Play";
    ($("step") as HTMLButtonElement).disabled = s.running;
    for (const btn of speeds.querySelectorAll("button")) {
      btn.classList.toggle("active", Number(btn.dataset.speed) === s.speed);
    }
    view.update(s);
    if (!info.hidden && !selected) showInfo();
  };

  for (const sp of state.speeds) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.dataset.speed = String(sp);
    btn.textContent = sp === 1 ? "1 day/frame" : `${sp} days`;
    btn.onclick = () => api.control({ speed: sp }).then(render);
    speeds.appendChild(btn);
  }

  $("play").onclick = () => api.control({ running: !state.running }).then(render);
  $("step").onclick = () => api.step(1).then(render);
  $("scale").onclick = () => {
    view.setScale(view.scale === "compressed" ? "linear" : "compressed");
    $("scale").textContent = `Scale: ${view.scale}`;
  };
  $("save").onclick = () =>
    api.saveGame("quicksave").then((r) => ($("status").textContent = `saved ${r.saved}`));

  render(state);
  api.streamState(render, (ok) => {
    $("status").textContent = ok ? "" : "disconnected, retrying…";
  });

  const frame = () => {
    view.render();
    requestAnimationFrame(frame);
  };
  frame();
  // Exposed for browser tests and debugging in the console.
  (window as unknown as { sailArk: unknown }).sailArk = { view, getState: () => state };
}

start().catch((err) => {
  $("date").textContent = `Could not reach the game server: ${err}`;
});
