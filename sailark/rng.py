"""Named, independent random streams derived from one world seed.

Each part of the game draws from its own stream ("system", "crew", ...), so
adding random draws in one part never changes the results of another. The
stream for a name depends only on the world seed and the name.
"""

from __future__ import annotations

import zlib
from typing import Any

import numpy as np


class RngStreams:
    def __init__(self, seed: int) -> None:
        self.seed = int(seed)
        self._streams: dict[str, np.random.Generator] = {}

    def stream(self, name: str) -> np.random.Generator:
        gen = self._streams.get(name)
        if gen is None:
            key = zlib.crc32(name.encode("utf-8"))
            seq = np.random.SeedSequence(self.seed, spawn_key=(key,))
            gen = np.random.Generator(np.random.PCG64(seq))
            self._streams[name] = gen
        return gen

    def state(self) -> dict[str, Any]:
        """Every stream's state, as JSON-safe data."""
        return {
            "seed": self.seed,
            "streams": {name: gen.bit_generator.state for name, gen in self._streams.items()},
        }

    @classmethod
    def from_state(cls, data: dict[str, Any]) -> "RngStreams":
        rng = cls(data["seed"])
        for name, state in data["streams"].items():
            rng.stream(name).bit_generator.state = state
        return rng
