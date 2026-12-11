"""The game clock: a fixed one-day tick counted from launch."""

from __future__ import annotations

from dataclasses import dataclass

from .units import DAY_S, YEAR_DAYS


@dataclass
class Clock:
    """Counts whole days since the ship's launch (day 0)."""

    day: int = 0

    def advance(self, days: int = 1) -> None:
        if days < 0:
            raise ValueError("the clock cannot run backwards")
        self.day += days

    @property
    def seconds(self) -> float:
        """Simulation time in seconds since launch."""
        return self.day * DAY_S

    @property
    def year(self) -> int:
        """Ship year, starting at 1."""
        return self.day // YEAR_DAYS + 1

    @property
    def day_of_year(self) -> int:
        """Day within the ship year, starting at 1."""
        return self.day % YEAR_DAYS + 1

    def label(self) -> str:
        return f"Year {self.year}, day {self.day_of_year}"
