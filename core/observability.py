"""Partial observability primitives - the spine of every game in the arena.

A player/agent may see exactly one thing: its own ``SeatView``. Anything not
reachable from that view must be underivable from it. That property (no seat can
learn another seat's secret role beyond its entitled reveals) is gate #1, and
``find_leaks`` is the mechanical check on the outgoing model payload - the same
job a prompt inspector does: audit the exact bytes that leave for the model.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Hashable

#: A viewer that owns nothing. Facts about the world have no owner, so the
#: self-skip below must never fire over them; this sentinel is not equal to any
#: key a caller can build. DURF passed ``-1`` for the same job, which worked only
#: because it numbered its facts from zero - a fragile coincidence rather than a
#: guarantee, so the sentinel is an object now.
NO_VIEWER: Hashable = object()
from typing import Hashable

#: A viewer that owns nothing. Facts about the world have no owner, so the
#: self-skip below must never fire over them; this sentinel is not equal to any
#: key a caller can build. DURF passed ``-1`` for the same job, which worked only
#: because it numbered its facts from zero - a fragile coincidence rather than a
#: guarantee, so the sentinel is an object now.
NO_VIEWER: Hashable = object()


@dataclass(frozen=True)
class Knowledge:
    """One entitled reveal: what ``seat`` is, expressed as a fiction-safe label.

    The label is the whole reveal ("evil", "fellow-evil", "magic"), never the
    other seat's exact role. The seer learning a seat is "evil" must not also tell
    it which evil role that seat holds; the watcher's two "magic" seats must be
    indistinguishable from each other. Labels enforce that.
    """

    seat: int
    label: str


@dataclass
class SeatView:
    """Everything one seat may see, and nothing else. The only private channel.

    ``knowledge`` holds only entitled reveals. ``public`` is identical for every
    seat. If a fact is in neither, no correct render may expose it.
    """

    seat: int
    own_role: str
    own_team: str
    knowledge: tuple[Knowledge, ...]
    public: dict


def find_leaks(
    rendered: str,
    secret_terms: dict[Hashable, list[str]],
    entitled: set[Hashable],
    viewer: Hashable,
    self_is_secret: bool = False,
) -> list[tuple[Hashable, str]]:
    """Scan one seat's rendered context for a secret it is not entitled to.

    Returns ``(key, term)`` for every non-entitled key whose secret term appears
    in ``viewer``'s outgoing context. Empty list means gate #1 holds for this seat.
    ``secret_terms`` maps a KEY -> the strings that would betray it (canonical key
    and themed display name), so a leak is caught in either skin.

    **The key is any hashable, and that is the whole generalisation.** It was a
    seat number, because the first two games hid secrets that belong to seats.
    Two later rungs each needed something else and neither is a seat:

    - a WORLD fact nobody owns - ``("hidden", "R2")`` - which DURF adapted to by
      numbering its facts and mapping the answers back;
    - one seat's several ORTHOGONAL secrets - ``("faction", 5)`` beside
      ``("flaw", 5)`` - where entitlement is per axis. Keyed on the seat this
      is not merely coarse, it is a FALSE NEGATIVE: a viewer entitled to seat 5's
      faction skips every term seat 5 owns, so a leaked flaw reports clean,
      which is the direction this module's invariant forbids.

    Both are the same widening, so the key is opaque here and the games name it.
    **The primitive reads nothing inside a key.** Entitlement is set membership
    of the exact key and the self-skip is ``key == viewer``; there is no rule
    that a bare seat covers every axis of it, or that a viewer's own axes are
    skipped. Both were silent skips (``docs/decisions.md`` 2026-09-03), so a game
    keying axes grants each axis it means, the viewer's own included.

    ``self_is_secret`` decides whether the VIEWER'S OWN secret is audited against
    its own render, and it defaults to off because the first game in this arena
    could not need it: there a seat's role is a fact it holds from the deal to the
    end, so its own term appears in its own context by design and auditing it would
    report a leak on every call.

    That was an assumption, and the second game found it. Where a seat's belief
    about itself can diverge from what it holds - a card moved while it slept - the
    seat is no longer entitled to its own truth, and a referee leaking that truth
    back to it is a gate #1 failure of exactly the kind this function exists to
    catch. Such a caller passes ``self_is_secret=True`` and puts the viewer in
    ``entitled`` for the games where the two still agree.

    The flag is here rather than in the caller because the skip it removes was
    here: a game cannot opt out of a rule the primitive applies before it is asked.
    """
    leaks: list[tuple[Hashable, str]] = []
    low = rendered.lower()
    for key, terms in secret_terms.items():
        if key in entitled:
            continue
        if key == viewer and not self_is_secret:
            continue
        for term in terms:
            if term and term.lower() in low:
                leaks.append((key, term))
    return leaks
