// Types and calls for the Python server (see sailark/server.py).

export interface Body {
  name: string;
  kind: "rocky" | "ocean" | "gas_giant" | "ice_giant" | "moon" | "asteroid";
  parent: string;
  a_km: number;
  mass_kg: number;
  radius_km: number;
  phase_deg: number;
  period_days: number;
}

export interface SystemData {
  name: string;
  star: { name: string; mass_kg: number; luminosity_w: number; radius_km: number };
  bodies: Body[];
}

export interface ShipState {
  name: string;
  docked_at: string;
  crew: number;
  stores_kg: Record<string, number>;
  position_au: [number, number];
}

export interface GameState {
  day: number;
  date: string;
  positions_au: Record<string, [number, number]>;
  ship: ShipState;
  running: boolean;
  speed: number;
  speeds: number[];
}

async function call<T>(method: "GET" | "POST", path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`${method} ${path}: ${res.status} ${detail}`);
  }
  return (await res.json()) as T;
}

export const getSystem = () => call<SystemData>("GET", "/api/system");
export const getState = () => call<GameState>("GET", "/api/state");
export const step = (days: number) => call<GameState>("POST", "/api/step", { days });
export const control = (c: { running?: boolean; speed?: number }) =>
  call<GameState>("POST", "/api/control", c);
export const saveGame = (name: string) =>
  call<{ saved: string; day: number }>("POST", "/api/save", { name });

/** Opens the state stream and reconnects if it drops. */
export function streamState(
  onState: (s: GameState) => void,
  onStatus: (connected: boolean) => void,
): void {
  const url = `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`;
  const open = () => {
    const ws = new WebSocket(url);
    ws.onopen = () => onStatus(true);
    ws.onmessage = (ev) => onState(JSON.parse(ev.data) as GameState);
    ws.onclose = () => {
      onStatus(false);
      setTimeout(open, 1000);
    };
  };
  open();
}
