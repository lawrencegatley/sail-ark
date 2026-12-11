# Sail Ark

A generational colony game set aboard a ship pushed only by a solar sail. The ship travels between the planets, moons and asteroids of one star system over hundreds of years. Its crew of 20–150 people grow up, learn skills, train apprentices and grow old.

This repository is at the **seed** stage: the engine skeleton, the made-up Kestrel star system, the server and a system view are in place. The game systems themselves are the milestones below.

## Running it

Python 3.12 and Node 22.

```bash
# engine and server
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest

# front end (builds into web/dist, which the server then serves)
cd web && npm install && npm run build && cd ..
python -m sailark serve            # open http://127.0.0.1:8000
```

While working on the front end, run `npm run dev` in `web/` (port 5173), with the server running on port 8000. Vite forwards `/api` and `/ws` to the server.

Headless run (no browser): `python -m sailark run --days 36500 --seed 1 --save end.save.json`

## How it fits together

```
sailark/            Python engine; the only place the game is simulated
  units.py          constants (km, kg, s; one tick = one day)
  clock.py          fixed one-day tick, ship calendar
  rng.py            named random streams from one seed (stream per subsystem)
  system.py         star, bodies, circular orbits, validation (Hill spheres etc.)
  data/kestrel.json the made-up Kestrel system: 5 planets, 7 moons, 4 asteroids
  ship.py           the ark: where it is docked, crew count, stores (placeholders)
  world.py          everything that changes; step(days), snapshot()
  save.py           JSON saves with atomic writes
  server.py         FastAPI: REST + WebSocket; runs the world in its event loop
  __main__.py       command line: serve / run
tests/              pytest: clock, random streams, orbits, determinism, saves, server
web/                Vite + TypeScript + Three.js: top-down system view, time controls
```

Rules the code keeps to:

- **The engine is separate from drawing.** The browser never simulates anything. It draws snapshots that the server streams to it.
- **Fixed tick.** One day per step, whatever the play speed. Speed only changes how many steps happen per frame.
- **Deterministic.** The same seed and the same steps give the same world. Each subsystem draws from its own named random stream, so adding draws in one subsystem never changes another.
- **Saves are complete.** A loaded save continues exactly like the original world. Tests check this over 10 years.

### Server API

| Method | Path | |
|---|---|---|
| GET | `/api/system` | the star system, with every phase and period resolved |
| GET | `/api/state` | the current snapshot and the play state |
| POST | `/api/step` | `{"days": n}`, only while paused |
| POST | `/api/control` | `{"running": bool, "speed": 1 \| 7 \| 30 \| 120}` (days per frame, 20 frames/s) |
| POST | `/api/save` | `{"name": "slot_1"}` writes `saves/slot_1.save.json` |
| WS | `/ws` | sends a snapshot when you connect, then one per frame while playing |

## What the seed does not do yet

- **Orbits:** circular and in one plane. There are no eccentric orbits and no ship flight; the ship stays docked at Verdance.
- **Stores:** a fixed list. Nothing is consumed, recycled or conserved.
- **Crew:** a single number. There are no people.
- **Bodies:** no resources.

## Milestones

1. Mass ledger, with recyclers and stores. Mass is conserved, with input and output metrics for each resource.
2. Sail physics and orbits. The wider star system is designed and working, with planets, moons and asteroids, each with its own resource metrics.
3. Crew agents with age, skills and apprentices, plus a population model.
4. Interactions between the ship and bodies: mining and collecting resources.
5. The ship's internal economy and engineering chain, from raw materials to finished products.
6. Skill tree and unlocks.
7. The first hostile interactions: enemy ships start to pursue.

## Licence

MIT; see [LICENSE](LICENSE).
