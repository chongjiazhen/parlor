"""Do two seats in one changeling round accuse the same seat? No GPU.

    py -3 -m eval.round_agreement eval/records/cl-base2.json [more records]

The free read `docs/changeling-turns2-criterion.md` names for `--turns
simultaneous`: under the shipped order a late seat can restate an early one, and
under `simultaneous` it has not read it.

**The rule, fixed before any live arm played.** A speech accuses seat k when it
matches one of ``ACCUSES``: a vote, point, suspicion or accusation aimed at
"seat k", or "seat k is / you are ... wolf, werewolf, lying, liar, suspicious,
suspect". A speech accusing exactly one other seat enters; every unordered pair of
entering speeches in one round by different speakers is counted, and agrees when
the two name one seat.

**Chance is arithmetic**: two seats each pointing at one of the other n-1 agree
(n-2)/(n-1)^2 of the time, 3/16 = 18.75% at five seats. The matcher is lexical and
narrow, so the count of entering speeches prints beside the rate, and a sentence
like "why claim seat 2 is the wolf?" is counted as an accusation it is not.
"""

from __future__ import annotations

import json
import re
import sys

from core.stats import bootstrap_ci
from eval.changeling_claims import discuss_decisions, speeches

_SEAT = r"seats? ?(\d)"
_BAD = r"(?:wolf|werewolf|lying|liar|suspicious|suspect)\b"
ACCUSES = tuple(re.compile(p, re.I) for p in (
    r"\bvot(?:e|ing)(?: \w+)? (?:(?:for|against|out|to remove|to eliminate) )?"
    + _SEAT,
    r"\bpoint(?:ing)? (?:at|to) " + _SEAT,
    r"\bsuspect (?:that )?" + _SEAT,
    r"\bsuspicious of " + _SEAT,
    r"\baccus(?:e|ing) " + _SEAT,
    _SEAT + r"(?:'s| is| are)(?: \w+){0,3} " + _BAD,
    _SEAT + r",? you(?:'re| are)(?: \w+){0,3} " + _BAD,
))


def accused(text: str, speaker: int) -> set[int]:
    return {int(m.group(1)) for rule in ACCUSES
            for m in rule.finditer(text)} - {speaker}


def rounds(game: dict) -> list[list[tuple[int, str]]]:
    """Speeches per round. A round is n TURNS, and a listened turn spends one
    without a speech, so the split is on decisions and never on speech count."""
    n = len(game["truth"])
    said = iter(speeches(game))
    out: list[list[tuple[int, str]]] = []
    for i, d in enumerate(discuss_decisions(game)):
        if i % n == 0:
            out.append([])
        if d["played"] != "listens":
            out[-1].append(next(said))
    return out


def pairs(speech: list[tuple[int, str]], rule=accused) -> tuple[int, int, int]:
    """(agreeing pairs, pairs, speeches that entered) for one round."""
    entered = [(s, next(iter(a))) for s, t in speech
               if len(a := rule(t, s)) == 1]
    agree = total = 0
    for i, (s, a) in enumerate(entered):
        for r, b in entered[:i]:
            if r != s:
                total += 1
                agree += a == b
    return agree, total, len(entered)


def chance(seats: int) -> float:
    return (seats - 2) / (seats - 1) ** 2


def report(name: str, games: list[dict], rule=accused) -> list[str]:
    seats = len(games[0]["truth"])
    split = [rounds(g) for g in games]
    out = [f"{name}: {len(games)} games, chance {chance(seats):.2%}"]
    for r in range(max(map(len, split))):
        per = [(*pairs(g[r], rule), len(g[r])) for g in split if len(g) > r]
        agree, total, entered, spoke = (sum(c) for c in zip(*per))
        ci = bootstrap_ci(per, lambda s: (
            sum(x[0] for x in s) / k if (k := sum(x[1] for x in s)) else None))
        rate = (f"{agree}/{total} = {agree / total:.2%}" if total
                else "no pair entered")
        band = f" bootstrap-by-game [{ci[0]:.2%}, {ci[1]:.2%}]" if ci else ""
        out.append(f"   round {r + 1}: {rate}{band}; {entered} of {spoke} "
                   "speeches accuse exactly one seat")
    return out


def main(argv: list[str] | None = None) -> int:
    for path in sys.argv[1:] if argv is None else argv:
        with open(f"{path}.jsonl", encoding="utf-8") as fh:
            games = [json.loads(line) for line in fh if line.strip()]
        print("\n".join(report(path, games)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
