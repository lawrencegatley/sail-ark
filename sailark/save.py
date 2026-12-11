"""Save files: the whole world as one JSON document.

The resolved star system is stored in the save (not just its name), so a save
still loads the same way if the system file changes later.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .clock import Clock
from .rng import RngStreams
from .ship import Ship
from .system import StarSystem
from .world import World

FORMAT = "sail-ark-save"
VERSION = 1


class SaveError(ValueError):
    pass


def world_to_dict(world: World) -> dict[str, Any]:
    return {
        "format": FORMAT,
        "version": VERSION,
        "day": world.clock.day,
        "rng": world.rng.state(),
        "system": world.system.to_dict(),
        "ship": world.ship.to_dict(),
    }


def world_from_dict(data: dict[str, Any]) -> World:
    if data.get("format") != FORMAT:
        raise SaveError("not a Sail Ark save")
    if data.get("version") != VERSION:
        raise SaveError(f"unsupported save version {data.get('version')!r}")
    system = StarSystem.from_dict(data["system"])
    return World(
        system=system,
        ship=Ship.from_dict(data["ship"]),
        clock=Clock(day=int(data["day"])),
        rng=RngStreams.from_state(data["rng"]),
    )


def save(world: World, path: str | Path) -> None:
    """Write atomically: a crash mid-save leaves the old file intact."""
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(world_to_dict(world), indent=1), encoding="utf-8")
    os.replace(tmp, path)


def load(path: str | Path) -> World:
    return world_from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
