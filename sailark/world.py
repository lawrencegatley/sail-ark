"""The world: everything that changes as the game runs, stepped one day at a time.

A world is fully determined by its seed and the number of days stepped, so two
worlds created with the same seed and stepped the same way give identical
snapshots. Saving and loading a world must not change that.
"""

from __future__ import annotations

from typing import Any

from .clock import Clock
from .rng import RngStreams
from .ship import Ship
from .system import StarSystem
from .units import AU_KM


class World:
    def __init__(self, system: StarSystem, ship: Ship, clock: Clock, rng: RngStreams) -> None:
        self.system = system
        self.ship = ship
        self.clock = clock
        self.rng = rng
        if ship.docked_at not in system.positions(0.0):
            raise ValueError(f"ship is docked at unknown body {ship.docked_at!r}")

    @classmethod
    def new(cls, seed: int = 1, system_name: str = "kestrel") -> "World":
        rng = RngStreams(seed)
        system = StarSystem.load(system_name, rng.stream("system"))
        return cls(system, Ship(), Clock(), rng)

    @property
    def seed(self) -> int:
        return self.rng.seed

    def step(self, days: int = 1) -> None:
        """Advance the world by whole days."""
        for _ in range(days):
            self.clock.advance(1)

    def ship_position(self) -> tuple[float, float]:
        return self.system.position(self.ship.docked_at, self.clock.seconds)

    def snapshot(self) -> dict[str, Any]:
        """The state a client needs to draw one frame. Positions are in AU."""
        t = self.clock.seconds
        positions = {
            name: (x / AU_KM, y / AU_KM) for name, (x, y) in self.system.positions(t).items()
        }
        sx, sy = self.ship_position()
        return {
            "day": self.clock.day,
            "date": self.clock.label(),
            "positions_au": positions,
            "ship": {**self.ship.to_dict(), "position_au": (sx / AU_KM, sy / AU_KM)},
        }
