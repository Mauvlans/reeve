"""Clock-independent match boundaries and explicit elapsed-time estimates.

Shared by live recording and offline reports. No screen capture or OCR here.
"""
from __future__ import annotations

from dataclasses import dataclass

HIDDEN_END_S = 120
START_POP = 12
RESET_FROM_POP = 25


def starting_pop(values: dict) -> bool:
    pop = values.get("pop")
    return bool(pop and 0 < pop[0] <= START_POP and pop[0] <= pop[1])


@dataclass
class MatchClock:
    start: float | None = None
    last_wall: float | None = None
    last_clock: int | None = None
    peak_pop: int = 0
    estimated: bool = False
    pending: tuple[int, float] | None = None
    origin: tuple[float, int] | None = None

    def boundary(self, values: dict, wall: float) -> bool:
        """A starting population after an established economy or long absence.

        A long pause alone is not a new game if the returning HUD still shows
        an established economy. 0/0 end screens never start a match.
        """
        return (self.last_wall is not None and starting_pop(values)
                and (self.peak_pop > RESET_FROM_POP or wall - self.last_wall >= HIDDEN_END_S))

    def update(self, values: dict, wall: float) -> int | None:
        if self.last_wall is None and starting_pop(values):
            self.start = wall
        raw = values.get("clock")
        clock = None
        if raw is not None:
            if (self.last_clock is None or self.last_wall is None
                    or 0 <= raw - self.last_clock <= wall - self.last_wall + 3):
                clock = raw
            elif self.pending is not None and 0 <= raw - self.pending[0] <= wall - self.pending[1] + 3:
                clock = raw
            else:
                self.pending = (raw, wall)
        if clock is None:
            if self.origin is not None:
                clock = self.origin[1] + max(0, int(wall - self.origin[0]))
            elif self.start is not None:
                self.origin = (self.start, 0)
                clock = max(0, int(wall - self.start))
            self.estimated |= clock is not None
        else:
            self.origin = (wall, clock)
            self.pending = None
        pop = values.get("pop")
        if pop and 0 < pop[0] <= pop[1]:
            self.peak_pop = max(self.peak_pop, pop[0])
        self.last_clock, self.last_wall = clock, wall
        return clock


def split_matches(lines: list[dict]) -> list[list[dict]]:
    """Partition without altering source logs; build events stay with their match."""
    from .replay import _wall_seconds

    groups, group = [], []
    clock = MatchClock()
    for row in lines:
        if "values" in row:
            wall = _wall_seconds(row)
            if clock.boundary(row["values"], wall):
                groups.append(group)
                group, clock = [], MatchClock()
            clock.update(row["values"], wall)
        group.append(row)
    if group:
        groups.append(group)
    return groups
