// Top-down view of the star system, drawn with Three.js.
//
// Real distances span 0.4 to 12 AU, and moons sit a few thousand times closer
// to their planets than planets to the star, so the view can't be to scale:
// - "compressed" places bodies at sqrt(distance), "linear" at distance;
// - moons are drawn on rings just outside their planet, in their true direction.

import * as THREE from "three";
import type { Body, GameState, SystemData } from "./api";

export type Scale = "compressed" | "linear";

const KIND_STYLE: Record<Body["kind"], { size: number; color: number }> = {
  rocky: { size: 0.45, color: 0xc08a5a },
  ocean: { size: 0.5, color: 0x4fa3e0 },
  gas_giant: { size: 0.95, color: 0xd9b37c },
  ice_giant: { size: 0.75, color: 0x8fd6d6 },
  moon: { size: 0.2, color: 0xbbbbbb },
  asteroid: { size: 0.15, color: 0x8a8070 },
};

const ORBIT_COLOR = 0x2c3a52;
const SHIP_COLOR = 0xffe066;
const VIEW_HALF_HEIGHT = 40;

interface Drawn {
  body: Body;
  mesh: THREE.Mesh;
  label: HTMLDivElement;
  ring?: THREE.LineLoop; // moons: their ring moves with the parent
  moonIndex: number;
}

function circle(radius: number, color: number): THREE.LineLoop {
  const pts: THREE.Vector3[] = [];
  const n = 128;
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2;
    pts.push(new THREE.Vector3(Math.cos(t) * radius, Math.sin(t) * radius, 0));
  }
  return new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(pts),
    new THREE.LineBasicMaterial({ color }),
  );
}

export class SystemView {
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera: THREE.OrthographicCamera;
  private drawn = new Map<string, Drawn>();
  private orbitRings: THREE.LineLoop[] = [];
  private ship: THREE.Mesh;
  private shipLabel: HTMLDivElement;
  private raycaster = new THREE.Raycaster();
  private state: GameState | null = null;
  scale: Scale = "compressed";
  onSelect: (body: Body | null) => void = () => {};

  constructor(
    private host: HTMLElement,
    private labels: HTMLElement,
    private system: SystemData,
  ) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(window.devicePixelRatio);
    host.appendChild(this.renderer.domElement);
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -10, 10);
    this.scene.background = new THREE.Color(0x05070d);

    const star = new THREE.Mesh(
      new THREE.CircleGeometry(1.3, 48),
      new THREE.MeshBasicMaterial({ color: 0xffd27a }),
    );
    this.scene.add(star);
    this.addLabel(system.star.name, "star");

    const moonCount = new Map<string, number>();
    for (const body of system.bodies) {
      const style = KIND_STYLE[body.kind];
      const mesh = new THREE.Mesh(
        new THREE.CircleGeometry(style.size, 32),
        new THREE.MeshBasicMaterial({ color: style.color }),
      );
      mesh.userData.body = body.name;
      mesh.position.z = 0.1;
      this.scene.add(mesh);
      const idx = moonCount.get(body.parent) ?? 0;
      if (body.kind === "moon") moonCount.set(body.parent, idx + 1);
      const d: Drawn = { body, mesh, label: this.addLabel(body.name, body.kind), moonIndex: idx };
      if (body.kind === "moon") {
        d.ring = circle(this.moonRadius(d), ORBIT_COLOR);
        this.scene.add(d.ring);
      }
      this.drawn.set(body.name, d);
    }

    const shipShape = new THREE.Shape();
    shipShape.moveTo(0, 0.55);
    shipShape.lineTo(-0.35, -0.35);
    shipShape.lineTo(0.35, -0.35);
    shipShape.closePath();
    this.ship = new THREE.Mesh(
      new THREE.ShapeGeometry(shipShape),
      new THREE.MeshBasicMaterial({ color: SHIP_COLOR }),
    );
    this.ship.position.z = 0.2;
    this.scene.add(this.ship);
    this.shipLabel = this.addLabel("", "ship");

    this.buildOrbitRings();
    this.installControls();
    window.addEventListener("resize", () => this.resize());
    this.resize();
  }

  private addLabel(text: string, kind: string): HTMLDivElement {
    const el = document.createElement("div");
    el.className = `label label-${kind}`;
    el.textContent = text;
    this.labels.appendChild(el);
    return el;
  }

  /** Display distance for a body orbiting the star. */
  private radial(au: number): number {
    return this.scale === "compressed" ? Math.sqrt(au) * 10 : au * 3;
  }

  private moonRadius(d: Drawn): number {
    const parent = this.system.bodies.find((b) => b.name === d.body.parent)!;
    return KIND_STYLE[parent.kind].size * 1.6 + 0.45 * (d.moonIndex + 1);
  }

  private buildOrbitRings(): void {
    for (const r of this.orbitRings) this.scene.remove(r);
    this.orbitRings = [];
    for (const d of this.drawn.values()) {
      if (d.body.kind === "moon") continue;
      const ring = circle(this.radial(d.body.a_km / 149_597_870.7), ORBIT_COLOR);
      this.orbitRings.push(ring);
      this.scene.add(ring);
    }
  }

  setScale(scale: Scale): void {
    this.scale = scale;
    this.buildOrbitRings();
    if (this.state) this.update(this.state);
  }

  /** Where a body is drawn, from its true position in AU. */
  private place(name: string, pos: Record<string, [number, number]>): THREE.Vector2 {
    if (name === this.system.star.name) return new THREE.Vector2(0, 0);
    const d = this.drawn.get(name)!;
    const [x, y] = pos[name];
    if (d.body.kind !== "moon") {
      const r = Math.hypot(x, y);
      const k = r > 0 ? this.radial(r) / r : 0;
      return new THREE.Vector2(x * k, y * k);
    }
    const parent = this.place(d.body.parent, pos);
    const [px, py] = pos[d.body.parent];
    const ang = Math.atan2(y - py, x - px);
    const rr = this.moonRadius(d);
    return new THREE.Vector2(parent.x + Math.cos(ang) * rr, parent.y + Math.sin(ang) * rr);
  }

  update(state: GameState): void {
    this.state = state;
    const pos = state.positions_au;
    for (const d of this.drawn.values()) {
      const p = this.place(d.body.name, pos);
      d.mesh.position.set(p.x, p.y, 0.1);
      if (d.ring) {
        const parent = this.place(d.body.parent, pos);
        d.ring.position.set(parent.x, parent.y, 0);
      }
    }
    // The ship sits just beside the body it is docked at.
    const dock = this.place(state.ship.docked_at, pos);
    this.ship.position.set(dock.x + 0.8, dock.y + 0.8, 0.2);
    this.shipLabel.textContent = `${state.ship.name} (crew ${state.ship.crew})`;
  }

  // ----- camera: wheel to zoom, drag to pan, click to select -----

  private installControls(): void {
    const el = this.renderer.domElement;
    let dragging = false;
    let moved = false;
    let last = { x: 0, y: 0 };
    el.addEventListener("wheel", (ev) => {
      ev.preventDefault();
      const z = this.camera.zoom * (ev.deltaY < 0 ? 1.15 : 1 / 1.15);
      this.camera.zoom = Math.min(200, Math.max(0.5, z));
      this.camera.updateProjectionMatrix();
    }, { passive: false });
    el.addEventListener("pointerdown", (ev) => {
      dragging = true;
      moved = false;
      last = { x: ev.clientX, y: ev.clientY };
    });
    window.addEventListener("pointermove", (ev) => {
      if (!dragging) return;
      const dx = ev.clientX - last.x;
      const dy = ev.clientY - last.y;
      if (Math.abs(dx) + Math.abs(dy) > 2) moved = true;
      const perPx = (2 * VIEW_HALF_HEIGHT) / (el.clientHeight * this.camera.zoom);
      this.camera.position.x -= dx * perPx;
      this.camera.position.y += dy * perPx;
      last = { x: ev.clientX, y: ev.clientY };
    });
    window.addEventListener("pointerup", (ev) => {
      if (dragging && !moved) this.pick(ev);
      dragging = false;
    });
  }

  private pick(ev: PointerEvent): void {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((ev.clientX - rect.left) / rect.width) * 2 - 1,
      -((ev.clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(ndc, this.camera);
    const meshes = [...this.drawn.values()].map((d) => d.mesh);
    const hit = this.raycaster.intersectObjects(meshes)[0];
    const name = hit?.object.userData.body as string | undefined;
    this.onSelect(name ? this.drawn.get(name)!.body : null);
  }

  private resize(): void {
    const w = this.host.clientWidth;
    const h = this.host.clientHeight;
    this.renderer.setSize(w, h);
    const aspect = w / h;
    this.camera.left = -VIEW_HALF_HEIGHT * aspect;
    this.camera.right = VIEW_HALF_HEIGHT * aspect;
    this.camera.top = VIEW_HALF_HEIGHT;
    this.camera.bottom = -VIEW_HALF_HEIGHT;
    this.camera.updateProjectionMatrix();
  }

  private placeLabel(el: HTMLDivElement, world: THREE.Vector3, show: boolean): void {
    if (!show) {
      el.style.display = "none";
      return;
    }
    const v = world.clone().project(this.camera);
    const x = (v.x * 0.5 + 0.5) * this.host.clientWidth;
    const y = (-v.y * 0.5 + 0.5) * this.host.clientHeight;
    el.style.display = "block";
    el.style.transform = `translate(${x + 8}px, ${y - 8}px)`;
  }

  render(): void {
    const labels = [...this.labels.children] as HTMLDivElement[];
    this.placeLabel(labels[0], new THREE.Vector3(0, 0, 0), true);
    for (const d of this.drawn.values()) {
      // Moon and asteroid names only once zoomed in enough to tell them apart.
      const show = d.body.kind === "moon" ? this.camera.zoom > 4 :
        d.body.kind === "asteroid" ? this.camera.zoom > 1.5 : true;
      this.placeLabel(d.label, d.mesh.position, show);
    }
    this.placeLabel(this.shipLabel, this.ship.position, this.state !== null);
    this.renderer.render(this.scene, this.camera);
  }
}
