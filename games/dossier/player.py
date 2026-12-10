"""Scripted seats and the driver. CPU only: no model sits at this rung yet.

**Gate #1 is the driver's guarantee.** Every prompt is audited through
``core.seam.audit_render`` - the exact bytes, at the moment they would leave -
and a leak RAISES. There is no flag to turn it off.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from core.seam import audit_render

from .deal import is_subversive
from .referee import ABSTAIN, DossierReferee, Phase, PrivateView


class Leak(Exception):
    """A prompt carried a secret its seat was not entitled to."""


class RandomSeat:
    """The random legal policy - what a fallback plays, made explicit as a seat."""

    def __init__(self, seed: int = 0):
        self.seed = seed
        self._rng = None

    def choose(self, view: PrivateView, prompt: str, legal: tuple):
        if self._rng is None:
            self._rng = random.Random(f"dossier-seat:{view.seat}:{self.seed}")
        return self._rng.choice(list(legal))


class HeuristicSeat:
    """Hand rules over the seat's OWN view, nothing else.

    - assign: a fellow if one is eligible, else the lowest eligible seat;
    - act: divert exactly when the seat's own orders are subversive;
    - accuse: the latest living diverter who is not a known fellow, else abstain.
    """

    def choose(self, view: PrivateView, prompt: str, legal: tuple):
        if "divert" in legal:
            return "divert" if is_subversive(view.own("orders")) else "comply"
        fellows = set(view.fellows())
        if ABSTAIN in legal:
            for s in reversed(view.diverters):
                if s in legal and s not in fellows:
                    return s
            return ABSTAIN
        pick = [s for s in legal if s in fellows or s == view.seat]
        return pick[0] if pick else legal[0]


@dataclass
class GameRecord:
    seats: int
    winner: str = ""
    office_score: int = 0
    faction_score: dict = field(default_factory=dict)
    removed: list = field(default_factory=list)
    events: list = field(default_factory=list)
    decisions: int = 0
    fallbacks: int = 0
    audited: int = 0

    @property
    def fallback_rate(self) -> float:
        return self.fallbacks / self.decisions if self.decisions else 0.0


def play_game(ref: DossierReferee, policies: dict, seed: int = 0) -> GameRecord:
    """Run one game to its end. Audited before every decision; a leak raises."""
    rec = GameRecord(seats=ref.n)
    fallback = random.Random(f"dossier-fallback:{seed}")
    while ref.phase is not Phase.OVER:
        for seat in ref.acting_seats():
            prompt = ref.prompt_for(seat)
            leaks = audit_render(ref, seat, prompt)
            rec.audited += 1
            if leaks:
                raise Leak(f"seat {seat}, round {ref.round}, {ref.phase.value}: "
                           f"{leaks}")
            legal = ref.legal(seat)
            choice = policies[seat].choose(ref.private_view(seat), prompt, legal)
            rec.decisions += 1
            if choice not in legal:
                rec.fallbacks += 1
                choice = fallback.choice(list(legal))
            ref.submit(seat, choice)
    rec.winner = ref.winner()
    rec.office_score = ref.office_score
    rec.faction_score = dict(ref.faction_score)
    rec.removed = list(ref.removed)
    rec.events = list(ref.events)
    return rec
