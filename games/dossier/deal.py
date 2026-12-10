"""The deal: four ORTHOGONAL secrets per seat.

Every rung before this hid one thing per seat - a role card, dealt once. This one
hides four, on axes that do not imply each other, because that is the property
the rung exists to test: gate #1 against multi-axis entitlement, where a render
correct on three axes and wrong on the fourth is a failure the single-axis rungs
structurally cannot produce.

Keys are functional and values are neutral labels; nothing here is any
published game's text. ``RULES.md`` states the knowledge model.

Keys are ``(axis, seat)`` and opaque to ``core.observability.find_leaks``, which
grants exactly the keys it is handed (``docs/decisions.md`` 2026-09-03).
"""

from __future__ import annotations

import random
from dataclasses import dataclass

#: The four axes, each with its own entitlement rule (``referee.py``).
AXES = ("faction", "flaw", "orders", "rank")

#: Shared by design: a faction has at least two members, and members are told of
#: each other. Sharing a value is safe ONLY because every seat holding it is
#: entitled to every other seat holding it.
FACTIONS = ("north wing", "south wing", "east wing")

#: Seat-unique. About a third of seats hold none, so whether a seat has one is
#: itself hidden.
FLAWS = ("forged papers", "hidden debt", "second passport", "false alibi",
         "sealed record", "stolen key", "secret twin", "buried letter")
NO_FLAW = "none"

#: Seat-unique. The first half is loyal, the second half subversive - which half
#: a seat's orders sit in decides whether its scripted policy diverts a task.
ORDERS = ("file every report", "escort the auditor", "guard the archive",
          "keep the night log",
          "lose the dispatch", "stall the inspection", "copy the minutes",
          "misroute the post")

#: Seat-unique and ORDERED, lowest first. The ladder is never rendered to a seat:
#: printed whole it would put every seat's rank term in every render.
RANKS = ("clerk", "steward", "warden", "marshal", "provost", "regent", "consul",
         "prefect")

MIN_SEATS, MAX_SEATS = 4, len(ORDERS)


def is_subversive(orders: str) -> bool:
    return ORDERS.index(orders) >= len(ORDERS) // 2


@dataclass(frozen=True)
class Deal:
    """What each seat holds, keyed ``(axis, seat)``."""

    seats: int
    values: tuple[tuple[tuple[str, int], str], ...]

    @classmethod
    def make(cls, seats: int, seed: int | None = None) -> "Deal":
        if not MIN_SEATS <= seats <= MAX_SEATS:
            raise ValueError(f"dossier seats {MIN_SEATS}-{MAX_SEATS}, got {seats}")
        rng = random.Random(seed)
        # Round-robin over 2 factions below 6 seats, 3 from 6: every faction in
        # play then has >= 2 members, so the fellow reveal is always exercised.
        names = list(FACTIONS[:2 if seats < 6 else 3])
        rng.shuffle(names)
        factions = [names[i % len(names)] for i in range(seats)]
        rng.shuffle(factions)
        # Without replacement on the seat-unique axes: naive substring matching
        # makes a repeated value unattributable, so a seat's own honest line would
        # match another seat's secret. A colliding term gets RENAMED; dealing
        # distinct values is that rule applied at the source.
        flaws = rng.sample(FLAWS, seats)
        orders = rng.sample(ORDERS, seats)
        ranks = rng.sample(RANKS, seats)
        out: dict[tuple[str, int], str] = {}
        for s in range(seats):
            out[("faction", s)] = factions[s]
            out[("flaw", s)] = NO_FLAW if rng.random() < 1 / 3 else flaws[s]
            out[("orders", s)] = orders[s]
            out[("rank", s)] = ranks[s]
        return cls(seats=seats, values=tuple(sorted(out.items())))

    def value(self, seat: int, axis: str) -> str:
        return dict(self.values)[(axis, seat)]

    @property
    def fingerprint(self) -> str:
        """What the referee seeds its task stream from: the deal, SEAT-major.

        Fixed apart from the audit key on purpose. The stream was seeded from
        ``repr(values)`` while the key was ``(seat, axis)``; re-keying to
        ``(axis, seat)`` would then have re-dealt every task and moved every
        number for a change that is about the audit alone.
        """
        return repr(tuple(sorted(((seat, axis), value)
                                 for (axis, seat), value in self.values)))

    def rank_index(self, seat: int) -> int:
        return RANKS.index(self.value(seat, "rank"))


def secret_terms(deal: Deal) -> dict[tuple[str, int], list[str]]:
    """``(axis, seat)`` -> the strings whose appearance would betray it.

    ``none`` is excluded: it names an absence, and auditing it would flag every
    render on a table where two seats hold no flaw. That makes "this seat has no
    flaw" un-auditable by substring - stated, not hidden (``RULES.md``).
    """
    return {key: [value] for key, value in deal.values if value != NO_FLAW}
