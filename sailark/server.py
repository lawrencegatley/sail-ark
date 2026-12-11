"""HTTP and WebSocket server between the engine and the browser.

The engine runs inside the server's event loop: while the game is playing, a
background task steps the world `speed` days per frame and pushes a snapshot
to every connected WebSocket. The browser only draws; it never simulates.

Endpoints
- GET  /api/system   the resolved star system (static for a game)
- GET  /api/state    the current snapshot plus play state
- POST /api/step     {"days": n} step while paused
- POST /api/control  {"running": bool, "speed": int}
- POST /api/save     write the world to saves/<name>.save.json
- WS   /ws           a snapshot on connect, then one per frame while playing
"""

from __future__ import annotations

import asyncio
import contextlib
import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import save as savefile
from .world import World

SPEEDS = (1, 7, 30, 120)        # days per frame
FRAME_S = 1 / 20                # 20 frames per second
MAX_STEP_DAYS = 365 * 50
ROOT = Path(__file__).resolve().parent.parent
WEB_DIST = ROOT / "web" / "dist"
SAVE_DIR = ROOT / "saves"


class StepRequest(BaseModel):
    days: int = Field(1, ge=1, le=MAX_STEP_DAYS)


class ControlRequest(BaseModel):
    running: bool | None = None
    speed: int | None = None


class SaveRequest(BaseModel):
    name: str = Field("quicksave", pattern=r"^[A-Za-z0-9_-]{1,40}$")


class Game:
    """The world plus its play state and connected clients."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.running = False
        self.speed = SPEEDS[0]
        self.clients: set[WebSocket] = set()

    def state(self) -> dict[str, Any]:
        return {**self.world.snapshot(), "running": self.running, "speed": self.speed,
                "speeds": list(SPEEDS)}

    async def broadcast(self) -> None:
        if not self.clients:
            return
        message = self.state()
        dead = []
        for ws in self.clients:
            try:
                await ws.send_json(message)
            except Exception:  # a client that has gone away
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)

    async def run(self) -> None:
        while True:
            if self.running:
                self.world.step(self.speed)
                await self.broadcast()
            await asyncio.sleep(FRAME_S)


def create_app(world: World | None = None, run_loop: bool = True,
               save_dir: Path = SAVE_DIR) -> FastAPI:
    game = Game(world or World.new())

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(game.run()) if run_loop else None
        yield
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    app = FastAPI(title="Sail Ark", lifespan=lifespan)
    app.state.game = game

    @app.get("/api/system")
    def get_system() -> dict[str, Any]:
        return game.world.system.to_dict()

    @app.get("/api/state")
    def get_state() -> dict[str, Any]:
        return game.state()

    @app.post("/api/step")
    async def post_step(req: StepRequest) -> dict[str, Any]:
        if game.running:
            raise HTTPException(409, "pause the game before stepping")
        game.world.step(req.days)
        await game.broadcast()
        return game.state()

    @app.post("/api/control")
    async def post_control(req: ControlRequest) -> dict[str, Any]:
        if req.speed is not None:
            if req.speed not in SPEEDS:
                raise HTTPException(422, f"speed must be one of {list(SPEEDS)}")
            game.speed = req.speed
        if req.running is not None:
            game.running = req.running
        await game.broadcast()
        return game.state()

    @app.post("/api/save")
    def post_save(req: SaveRequest) -> dict[str, Any]:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", req.name):
            raise HTTPException(422, "bad save name")
        save_dir.mkdir(parents=True, exist_ok=True)
        path = save_dir / f"{req.name}.save.json"
        savefile.save(game.world, path)
        return {"saved": path.name, "day": game.world.clock.day}

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket) -> None:
        await ws.accept()
        game.clients.add(ws)
        try:
            await ws.send_json(game.state())
            while True:
                await ws.receive_text()  # the client sends nothing yet; this waits for disconnect
        except WebSocketDisconnect:
            pass
        finally:
            game.clients.discard(ws)

    if WEB_DIST.is_dir():
        app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")

    return app
