"""The ark itself.

For now the ship can only be docked at a body (it shares that body's position)
and carries a flat list of stores. The stores are placeholders: nothing is
consumed, produced or recycled yet, and nothing checks that mass is conserved.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

DEFAULT_STORES_KG = {
    "water": 120_000,
    "oxygen": 8_000,
    "food": 30_000,
    "metals": 50_000,
}


@dataclass
class Ship:
    name: str = "Sail Ark"
    docked_at: str = "Verdance"
    crew: int = 40
    stores_kg: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_STORES_KG))

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "docked_at": self.docked_at,
            "crew": self.crew,
            "stores_kg": dict(self.stores_kg),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Ship":
        return cls(
            name=data["name"],
            docked_at=data["docked_at"],
            crew=int(data["crew"]),
            stores_kg={k: int(v) for k, v in data["stores_kg"].items()},
        )
