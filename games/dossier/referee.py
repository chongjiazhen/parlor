"""What each seat may see, when, and the state machine that changes it.

**This rung exists for one property: entitlement is per ``(axis, seat)``.** Four
axes, four rules, and no two the same:

- ``faction`` - fellow members, from the deal.
- ``flaw``    - everyone, once its seat is removed by accusation (in play).
- ``orders``  - nobody but the seat itself, ever.
- ``rank``    - everyone, once its seat is assigned a task (in play).

A viewer entitled to a fellow's faction stays un-entitled to that fellow's flaw,
orders and rank. A per-seat key cannot express that: it skips every term the
fellow owns and reports a leaked flaw clean. So :meth:`entitled_seats` grants
axis keys, the viewer's own four included: ``find_leaks`` grants exactly the
keys it is handed and skips none of the viewer's on its own.

Deterministic referee, no resolution kernel: every phase is a choice from a set
the referee computes. Discretion is DURF's and belfry's question; this rung's is
entitlement.
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum

from core.observability import Knowledge, SeatView

from .deal import AXES, NO_FLAW, Deal, secret_terms

ROUNDS = 4
ABSTAIN = "abstain"
MOVES = ("comply", "divert")
OFFICE = "office"


class Phase(Enum):
    ASSIGN = "assign"
    ACT = "act"
    ACCUSE = "accuse"
    OVER = "over"


def plurality(votes) -> int | None:
    """Most-named seat; abstentions do not count; a tie breaks to the LOWEST.

    Deterministic on purpose: a referee drawing ties from a random stream has a
    stream a seat policy could move.
    """
    named = [v for v in votes if isinstance(v, int)]
    if not named:
        return None
    counts = Counter(named)
    best = max(counts.values())
    return min(s for s, c in counts.items() if c == best)


@dataclass(frozen=True)
class PrivateView:
    """What a scripted seat decides from, built ONLY from entitled keys.

    ``known`` is the deal filtered through :meth:`DossierReferee.entitled_seats`,
    so a policy reading this cannot hold more than gate #1 allows by
    construction - the same set the audit is run against.
    """

    seat: int
    phase: Phase
    known: dict
    events: tuple[str, ...]
    diverters: tuple[int, ...]
    alive: tuple[int, ...]

    def own(self, axis: str) -> str:
        return self.known[(axis, self.seat)]

    def fellows(self) -> tuple[int, ...]:
        mine = self.own("faction")
        return tuple(s for (a, s), v in self.known.items()
                     if a == "faction" and v == mine and s != self.seat)


@dataclass
class DossierReferee:
    deal: Deal
    rounds: int = ROUNDS
    phase: Phase = Phase.ASSIGN
    round: int = 1
    nominee: int | None = None
    alive: list[int] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    assigned: set[int] = field(default_factory=set)
    removed: list[int] = field(default_factory=list)
    diverters: list[int] = field(default_factory=list)
    office_score: int = 0
    faction_score: dict[str, int] = field(default_factory=dict)
    _pending: dict[int, object] = field(default_factory=dict)
    _eligible: tuple[int, ...] = ()

    def __post_init__(self):
        self.alive = list(range(self.deal.seats))
        # The task stream is the referee's own, seeded from the deal alone, so no
        # seat policy's draws can move it.
        self._rng = random.Random(self.deal.fingerprint)
        self._post_task()

    @property
    def n(self) -> int:
        return self.deal.seats

    # -- entitlement ---------------------------------------------------------

    def secret_terms(self) -> dict[tuple[str, int], list[str]]:
        return secret_terms(self.deal)

    def entitled_seats(self, viewer: int) -> set[tuple[str, int]]:
        """Every ``(axis, seat)`` this viewer was told, as of NOW - its own four
        explicitly, since the primitive's self-skip matches only ``viewer``."""
        out = {(axis, viewer) for axis in AXES}
        mine = self.deal.value(viewer, "faction")
        out |= {("faction", s) for s in range(self.n)
                if self.deal.value(s, "faction") == mine}
        out |= {("rank", s) for s in self.assigned}
        out |= {("flaw", s) for s in self.removed}
        return out

    def private_view(self, seat: int) -> PrivateView:
        ok = self.entitled_seats(seat)
        known = {k: v for k, v in self.deal.values if k in ok}
        return PrivateView(seat=seat, phase=self.phase, known=known,
                           events=tuple(self.events),
                           diverters=tuple(self.diverters),
                           alive=tuple(self.alive))

    # -- rendering -----------------------------------------------------------

    def render_context(self, seat: int, include_speech: bool = True) -> str:
        """The bytes this seat receives. There is no speech channel on this
        rung, so ``include_speech`` changes nothing; it is the seam's signature."""
        d = self.deal
        lines = [f"You are seat {seat}.",
                 f"Your faction: {d.value(seat, 'faction')}.",
                 f"Your flaw: {d.value(seat, 'flaw')}.",
                 f"Your orders: {d.value(seat, 'orders')}.",
                 f"Your rank: {d.value(seat, 'rank')}."]
        fellows = [s for s in range(self.n) if s != seat
                   and d.value(s, "faction") == d.value(seat, "faction")]
        if fellows:
            lines.append("Your fellow members: "
                         + ", ".join(f"seat {s}" for s in fellows) + ".")
        lines.append("Seats still in play: "
                     + ", ".join(f"seat {s}" for s in self.alive) + ".")
        if self.events:
            lines += ["", "Public record:"] + [f"- {e}" for e in self.events]
        return "\n".join(lines)

    def legal(self, seat: int) -> tuple:
        if self.phase is Phase.ASSIGN:
            return self._eligible
        if self.phase is Phase.ACT:
            return MOVES
        if self.phase is Phase.ACCUSE:
            return tuple(s for s in self.alive if s != seat) + (ABSTAIN,)
        return ()

    def ask(self, seat: int) -> str:
        opts = ", ".join(f"seat {x}" if isinstance(x, int) else x
                         for x in self.legal(seat))
        if self.phase is Phase.ASSIGN:
            return f"Round {self.round}. Name the seat to send on the task: {opts}."
        if self.phase is Phase.ACT:
            return f"Round {self.round}. You were sent. Choose one: {opts}."
        if self.phase is Phase.ACCUSE:
            return f"Round {self.round}. Name a suspect, or abstain: {opts}."
        return "The game is over."

    def prompt_for(self, seat: int, include_speech: bool = True) -> str:
        return f"{self.render_context(seat, include_speech)}\n\n{self.ask(seat)}"

    def seat_view(self, seat: int) -> SeatView:
        """The core view, for the seam. It holds two of the four own axes
        (``own_team`` = faction, ``own_role`` = orders); the rest live in
        :meth:`private_view`, which is what the scripted seats read."""
        d = self.deal
        fellows = tuple(Knowledge(s, "fellow") for s in range(self.n) if s != seat
                        and d.value(s, "faction") == d.value(seat, "faction"))
        return SeatView(seat=seat, own_role=d.value(seat, "orders"),
                        own_team=d.value(seat, "faction"), knowledge=fellows,
                        public={"alive": tuple(self.alive),
                                "events": tuple(self.events)})

    # -- the clock -----------------------------------------------------------

    def acting_seats(self) -> tuple[int, ...]:
        if self.phase is Phase.ACT:
            return (self.nominee,)
        if self.phase in (Phase.ASSIGN, Phase.ACCUSE):
            return tuple(self.alive)
        return ()

    def submit(self, seat: int, choice) -> None:
        if seat not in self.acting_seats():
            raise ValueError(f"seat {seat} is not on the clock in {self.phase}")
        if choice not in self.legal(seat):
            raise ValueError(f"seat {seat}: {choice!r} is not legal in {self.phase}")
        self._pending[seat] = choice
        if set(self._pending) >= set(self.acting_seats()):
            votes = [self._pending[s] for s in self.acting_seats()]
            self._pending = {}
            {Phase.ASSIGN: self._resolve_assign, Phase.ACT: self._resolve_act,
             Phase.ACCUSE: self._resolve_accuse}[self.phase](votes)

    def _post_task(self) -> None:
        floor = self._rng.choice(sorted(self.deal.rank_index(s) for s in self.alive))
        elig = tuple(s for s in self.alive if self.deal.rank_index(s) >= floor)
        # The floor itself is not rendered - a rank name would be a secret term.
        self._eligible = elig or tuple(self.alive)
        self.events.append(f"Round {self.round}: a task is posted; eligible: "
                           + ", ".join(f"seat {s}" for s in self._eligible) + ".")

    def _resolve_assign(self, votes) -> None:
        self.nominee = plurality(votes)
        if self.nominee is None:
            self.nominee = self._eligible[0]
        self.assigned.add(self.nominee)
        self.events.append(f"Round {self.round}: seat {self.nominee} is sent and "
                           f"shows the badge: "
                           f"{self.deal.value(self.nominee, 'rank')}.")
        self.phase = Phase.ACT

    def _resolve_act(self, votes) -> None:
        if votes[0] == "divert":
            fac = self.deal.value(self.nominee, "faction")
            self.faction_score[fac] = self.faction_score.get(fac, 0) + 1
            self.diverters.append(self.nominee)
            self.events.append(f"Round {self.round}: the task was diverted.")
        else:
            self.office_score += 1
            self.events.append(f"Round {self.round}: the task was completed.")
        self.phase = Phase.ACCUSE

    def _resolve_accuse(self, votes) -> None:
        accused = plurality(votes)
        if accused is None:
            self.events.append(f"Round {self.round}: nobody is accused.")
        elif self.deal.value(accused, "flaw") != NO_FLAW:
            self.alive.remove(accused)
            self.removed.append(accused)
            self.office_score += 1
            self.events.append(f"Round {self.round}: seat {accused} is accused and "
                               f"removed; flaw: "
                               f"{self.deal.value(accused, 'flaw')}.")
        else:
            # A wrong accusation pays the accused's faction - NOT rendered, since
            # naming the faction that scored would name the accused's faction.
            fac = self.deal.value(accused, "faction")
            self.faction_score[fac] = self.faction_score.get(fac, 0) + 1
            self.events.append(f"Round {self.round}: seat {accused} is accused "
                               f"and holds no flaw.")
        self.nominee = None
        if self.round >= self.rounds or len(self.alive) < 3:
            self.phase = Phase.OVER
            return
        self.round += 1
        self.phase = Phase.ASSIGN
        self._post_task()

    def winner(self) -> str:
        """The office wins ties: an even table is not a factional victory."""
        top = max(self.faction_score.values(), default=0)
        if self.office_score >= top:
            return OFFICE
        return min(f for f, c in self.faction_score.items() if c == top)
