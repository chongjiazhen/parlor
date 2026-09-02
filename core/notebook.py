"""A per-seat private notebook - the third channel, shared by every game.

Not an event (the referee did not author it), not speech (the table never reads
it): the only text a seat writes that it will read again. Built for ``cabal``
2026-08-26 and promoted here when ``changeling`` needed it (S20), per the
``core/`` invariant - a second game is the evidence.

The referee that owns the notebook decides the STAMP (cabal dates a line to the
mission it was written on, changeling to the round) and whether the notebook is
on at all. What lives here is the part both agree on: the caps, the filing rule,
the render and the ask clause.

A notebook line is player-authored text, the same class as speech, and it leaves
the gate #1 audit view with speech: ``find_leaks`` is naive substring matching by
design, so a seat writing down a correct GUESS would otherwise score as a leak the
referee never made. The gate is unweakened by that, because the only writer of
seat N's notebook is seat N, working from bytes the referee had already given it,
and the only reader is seat N.
"""

from __future__ import annotations

#: Hard cap on one notebook line, and how many lines a seat's notebook keeps.
#:
#: The notebook is not ``think``. ``think`` is written once and dropped, so it
#: costs one reply; a notebook line is re-sent to its author on EVERY later call,
#: so the caps are a per-call payload budget, not a style preference.
MAX_NOTE_CHARS = 160
MAX_NOTEBOOK_LINES = 6

HEADING = "Your private notebook (you wrote this; only you read it):"


def file_note(notes: dict[int, list[str]], seat: int, text: str,
              stamp: str) -> str | None:
    """File one line in ``seat``'s notebook. Returns the stored line, or ``None``
    if there was nothing to store.

    No refusal, unlike ``speak()``. A seat owes the referee a move every turn; it
    owes it nothing at all in the notebook, so an empty note is a seat choosing
    not to write, not an illegal action. Truncation is silent for the same
    reason: a rambling note costs its author context and nobody else, so
    refusing the whole decision over it would burn a retry on bookkeeping.
    """
    said = " ".join(str(text).split())[:MAX_NOTE_CHARS]
    if not said:
        return None
    line = f"[{stamp}] {said}"
    kept = notes.setdefault(seat, [])
    kept.append(line)
    del kept[:-MAX_NOTEBOOK_LINES]
    return line


def render_notebook(notes: dict[int, list[str]], seat: int) -> list[str]:
    """The lines a render appends for ``seat`` - empty when it has written
    nothing, so a seat that never writes pays nothing."""
    if not notes.get(seat):
        return []
    return [HEADING] + [f"  {text}" for text in notes[seat]]


def ask_clause(field: str = "note") -> str:
    """The sentence the ask adds when the notebook is on. Names no seat, so it
    cannot carry one; a test in each game holds the ask seat-invariant."""
    return (f' You also keep a private notebook. Whatever you put in "{field}" is '
            "filed under your seat and shown back to you, and only you, on every "
            "later turn - the table never reads it. Write down the read you want "
            "to still have next round: who you doubt and what they did to earn "
            f"it, who you have decided to trust. Keep it under {MAX_NOTE_CHARS} "
            f"characters; the notebook shows your most recent "
            f"{MAX_NOTEBOOK_LINES} lines.")
