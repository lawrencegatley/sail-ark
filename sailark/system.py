"""The star system: one star, and the planets, moons and asteroids around it.

For now every body moves on a circular orbit in a single plane (the ecliptic),
so a body's position is a closed-form function of time. Planets and asteroids
orbit the star; moons orbit a planet and move with it.

System files live in ``sailark/data/<name>.json``. Distances are given as
``a_au`` for bodies around the star and ``a_km`` for moons; masses in kg,
radii in km. A body with no ``phase_deg`` gets a random starting angle from
the world's "system" random stream.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from importlib import resources
from typing import Any

import numpy as np

from .units import AU_KM, DAY_S, G_KM3, SOLAR_LUMINOSITY_W, SOLAR_MASS_KG, SOLAR_RADIUS_KM

BODY_KINDS = ("rocky", "ocean", "gas_giant", "ice_giant", "moon", "asteroid")


class SystemFileError(ValueError):
    """A star system file that does not describe a valid system."""


@dataclass
class Star:
    name: str
    mass_kg: float
    luminosity_w: float
    radius_km: float

    @property
    def mu(self) -> float:
        """Gravitational parameter G*M, km^3/s^2."""
        return G_KM3 * self.mass_kg


@dataclass
class Body:
    name: str
    kind: str
    parent: str            # the star's name, or a planet's name for moons
    a_km: float            # orbit radius
    mass_kg: float
    radius_km: float
    phase_deg: float       # angle at day 0, degrees from the +x axis
    period_s: float = field(default=0.0)

    @property
    def period_days(self) -> float:
        return self.period_s / DAY_S


class StarSystem:
    def __init__(self, name: str, star: Star, bodies: list[Body]) -> None:
        self.name = name
        self.star = star
        # Parents always come before their moons, so positions can be resolved in order.
        self.bodies = sorted(bodies, key=lambda b: (b.parent != star.name, b.a_km if b.parent == star.name else 0.0))
        self._by_name = {b.name: b for b in self.bodies}
        self._validate()
        for body in self.bodies:
            body.period_s = self._period(body)

    # ----- loading -------------------------------------------------------

    @classmethod
    def load(cls, name: str, rng: np.random.Generator | None = None) -> "StarSystem":
        text = resources.files("sailark.data").joinpath(f"{name}.json").read_text(encoding="utf-8")
        return cls.from_dict(json.loads(text), rng)

    @classmethod
    def from_dict(cls, data: dict[str, Any], rng: np.random.Generator | None = None) -> "StarSystem":
        s = data["star"]
        star = Star(
            name=s["name"],
            mass_kg=s.get("mass_kg", s.get("mass_solar", 1.0) * SOLAR_MASS_KG),
            luminosity_w=s.get("luminosity_w", s.get("luminosity_solar", 1.0) * SOLAR_LUMINOSITY_W),
            radius_km=s.get("radius_km", s.get("radius_solar", 1.0) * SOLAR_RADIUS_KM),
        )
        bodies = []
        for b in data["bodies"]:
            if ("a_au" in b) == ("a_km" in b):
                raise SystemFileError(f"{b['name']}: give exactly one of a_au or a_km")
            a_km = b["a_km"] if "a_km" in b else b["a_au"] * AU_KM
            phase = b.get("phase_deg")
            if phase is None:
                if rng is None:
                    raise SystemFileError(f"{b['name']}: no phase_deg and no random stream to draw one")
                phase = float(rng.uniform(0.0, 360.0))
            bodies.append(Body(
                name=b["name"], kind=b["kind"], parent=b.get("parent", star.name),
                a_km=float(a_km), mass_kg=float(b["mass_kg"]), radius_km=float(b["radius_km"]),
                phase_deg=float(phase),
            ))
        return cls(data["name"], star, bodies)

    def to_dict(self) -> dict[str, Any]:
        """The resolved system (every phase filled in), for saves and the client."""
        return {
            "name": self.name,
            "star": asdict(self.star),
            "bodies": [
                {"name": b.name, "kind": b.kind, "parent": b.parent, "a_km": b.a_km,
                 "mass_kg": b.mass_kg, "radius_km": b.radius_km, "phase_deg": b.phase_deg,
                 "period_days": b.period_days}
                for b in self.bodies
            ],
        }

    # ----- checks --------------------------------------------------------

    def _validate(self) -> None:
        names = [b.name for b in self.bodies]
        if len(set(names)) != len(names) or self.star.name in names:
            raise SystemFileError("body names must be unique and differ from the star's")
        for b in self.bodies:
            if b.kind not in BODY_KINDS:
                raise SystemFileError(f"{b.name}: unknown kind {b.kind!r}")
            if b.a_km <= 0 or b.mass_kg <= 0 or b.radius_km <= 0:
                raise SystemFileError(f"{b.name}: orbit, mass and radius must be positive")
            if b.parent == self.star.name:
                if b.kind == "moon":
                    raise SystemFileError(f"{b.name}: a moon must orbit a planet")
                if b.a_km <= self.star.radius_km:
                    raise SystemFileError(f"{b.name}: orbit lies inside the star")
                continue
            parent = self._by_name.get(b.parent)
            if parent is None:
                raise SystemFileError(f"{b.name}: unknown parent {b.parent!r}")
            if parent.parent != self.star.name:
                raise SystemFileError(f"{b.name}: moons of moons are not supported")
            if b.a_km <= parent.radius_km:
                raise SystemFileError(f"{b.name}: orbit lies inside {parent.name}")
            if b.a_km >= self.hill_radius_km(parent):
                raise SystemFileError(f"{b.name}: orbit lies outside {parent.name}'s Hill sphere")

    def hill_radius_km(self, body: Body) -> float:
        """Radius of the region where the body's gravity dominates the star's."""
        return body.a_km * (body.mass_kg / (3.0 * self.star.mass_kg)) ** (1.0 / 3.0)

    # ----- orbits --------------------------------------------------------

    def _parent_mass(self, body: Body) -> float:
        if body.parent == self.star.name:
            return self.star.mass_kg
        return self._by_name[body.parent].mass_kg

    def _period(self, body: Body) -> float:
        """Kepler's third law for a circular orbit, seconds."""
        mu = G_KM3 * (self._parent_mass(body) + body.mass_kg)
        return 2.0 * math.pi * math.sqrt(body.a_km ** 3 / mu)

    def body(self, name: str) -> Body:
        return self._by_name[name]

    def angle_rad(self, body: Body, t_s: float) -> float:
        return math.radians(body.phase_deg) + 2.0 * math.pi * (t_s / body.period_s)

    def positions(self, t_s: float) -> dict[str, tuple[float, float]]:
        """Every body's position (km, star at the origin) at time t_s."""
        out: dict[str, tuple[float, float]] = {self.star.name: (0.0, 0.0)}
        for b in self.bodies:
            px, py = out[b.parent]
            th = self.angle_rad(b, t_s)
            out[b.name] = (px + b.a_km * math.cos(th), py + b.a_km * math.sin(th))
        return out

    def position(self, name: str, t_s: float) -> tuple[float, float]:
        if name == self.star.name:
            return (0.0, 0.0)
        b = self._by_name[name]
        px, py = self.position(b.parent, t_s)
        th = self.angle_rad(b, t_s)
        return (px + b.a_km * math.cos(th), py + b.a_km * math.sin(th))

    def moons_of(self, name: str) -> list[Body]:
        return [b for b in self.bodies if b.parent == name]
