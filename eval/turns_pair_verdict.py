"""The changeling turn-taking arms, scored as their criterion promised.

``py -3 -m eval.turns_pair_verdict [records-dir]`` reads ``cl-base2`` as the FIXED
control and ``eval/runs/changeling-turns2.cmd``'s two records as the live arms, and
prints the read ``docs/changeling-turns2-criterion.md`` pre-committed. The
arithmetic is ``eval.skin_pair_verdict``'s, unchanged: S2's blind villager accuracy
per arm, the difference under a Newcombe interval, a paired game bootstrap beside
it, voids first. A live arm with no record is NOT RUN and the other pair stands.

**Three arms, and the read is TWO PAIRWISE DIFFERENCES, each against the fixed
control.** ``random-active`` minus ``fixed``, and ``simultaneous`` minus
``fixed``. There is no arm-vs-arm comparison and none may be added afterwards:
the two live arms move different variables - who holds the floor and whether a
seat must fill it, against when a round is heard - so a difference between them
is two changes at once and attributable to neither. Each pair carries its own
interval and its own call, and neither call conditions the other.

What this module adds is the SETTINGS PIN. **An absent key is a disagreement**: a
record without ``turns`` or ``phrasing`` predates the source-rules merge and pairs
with nothing played after it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from core import integrity
from core.stats import bootstrap_ci, wilson
from eval.gate3_bar import control_bar
from eval.skin_pair_verdict import (
    BLIND,
    Arm,
    _ci,
    _excludes_zero,
    accuracy,
    load,
    verdict,
)
from games.changeling.referee import (TURNS_FIXED, TURNS_RANDOM_ACTIVE,
                                      TURNS_SIMULTANEOUS)

#: Arm name -> the record stem it is scored off. The control is reused rather than
#: replayed: it already exists on the same seeds.
STEMS = {"fixed": "cl-base2", "simultaneous": "cl-turns2-simul",
         "random-active": "cl-turns2-randact"}
#: (hits, votes) of 4000 random games on the arms' own deck, rounds and theme, the
#: criterion's one chance control (``docs/measurements.md``, "changeling random
#: baselines, DECOUPLED"). Random play reads neither order nor transcript, so no
#: arm needs its own.
CHANCE_CONTROL = (1499, 4194)
ARMS = tuple(STEMS)
#: The one arm every difference is taken against.
CONTROL = "fixed"
#: The arms that are read AGAINST it, each on its own. Never against each other.
LIVE_ARMS = tuple(a for a in ARMS if a != CONTROL)

#: The criterion's settings, per arm. Every row differs from the control's in
#: `turns` and in nothing else - a test holds that, so no pair can quietly grow
#: a second variable here.
_COMMON = {"arm": "llm", "theme": "folk", "seats": 5, "seed": 5000, "rounds": 2,
           "no_thinking": True, "temperature": 0.8, "model": "qwen36-35b-a3b-iq3",
           "games": 200, "backend": "local", "register": "character",
           "phrasing": "as-is", "retries": 2, "max_tokens": 1536,
           "timeout": 240.0, "briefing": False, "notebook": False}
EXPECTED = {
    "fixed": {**_COMMON, "turns": TURNS_FIXED},
    "random-active": {**_COMMON, "turns": TURNS_RANDOM_ACTIVE},
    "simultaneous": {**_COMMON, "turns": TURNS_SIMULTANEOUS},
}


def settings_voids(arm_name: str, args: dict) -> list[str]:
    """Every criterion setting the record's own `args` contradicts or lacks."""
    return [f"{arm_name}: {k} is {args.get(k, 'ABSENT')!r}, criterion says {v!r}"
            for k, v in EXPECTED[arm_name].items()
            if k not in args or args[k] != v]


def _load(records: Path, stem: str) -> tuple[Arm, dict]:
    path = records / f"{stem}.json"
    with open(path, encoding="utf-8") as fh:
        args = json.load(fh)["args"]
    arm = load(path)
    return Arm(name=stem, games=arm.games, fallback_rate=arm.fallback_rate,
               recovered_rate=arm.recovered_rate), args


def report(records: Path) -> int:
    live, args = {}, {}
    for n in ARMS:
        if n == CONTROL or (records / f"{STEMS[n]}.json").exists():
            live[n], args[n] = _load(records, STEMS[n])

    print("== settings pin - the record's own args against the criterion")
    pinned = {}
    for n in ARMS:
        if n not in live:
            print(f"   {n:14s} NOT RUN")
            continue
        vs = settings_voids(n, args[n])
        pinned[n] = not vs
        print(f"   {n:14s} {'matches' if not vs else 'VOIDED'}")
        for v in vs:
            print(f"      {v}")

    print("\n== read the fallback rate FIRST, per arm")
    for arm in live.values():
        flag = (" RECOVERED FLAGGED"
                if arm.recovered_rate > integrity.RECOVERED_WARN_BAR else "")
        print(f"   {arm.name:16s} fallback {arm.fallback_rate:.2%}  recovered "
              f"{arm.recovered_rate:.2%}{flag}  games {len(arm.games)}, scored "
              f"{len(arm.scored)}")

    print("\n== gate #3 per arm - blind villager accuracy against chance")
    bar, note = control_bar(*CHANCE_CONTROL, seats=_COMMON["seats"])
    print(f"   {note}")
    for n, arm in live.items():
        hits, k = arm.blind
        wil = wilson(hits, k)
        boot = bootstrap_ci(arm.scored, lambda s: accuracy(s, BLIND))
        holds = wil is not None and wil[0] > bar
        point = f"{hits / k:.2%}" if k else "refused"
        print(f"   {n:14s} {hits}/{k} = {point}  Wilson {_ci(wil)}  "
              f"bootstrap-by-game {_ci(boot)}")
        print(f"            Wilson floor "
              f"{'clears' if holds else 'does NOT clear'} {bar:.2%} -> gate #3 "
              f"{'HOLDS' if holds else 'NOT SHOWN'}")

    print(f"\n== two pairwise differences, each against {CONTROL} - and no "
          "arm-vs-arm read")
    print("   the live arms move different variables, so a difference between "
          "THEM is two changes")
    print("   at once and attributable to neither. The criterion said so before "
          "the runs.")
    calls = {}
    for n in LIVE_ARMS:
        if n not in live:
            calls[n] = "NOT RUN"
            print(f"\n== the pair - {n}: NOT RUN")
            continue
        v = verdict(live[CONTROL], live[n])
        calls[n] = v.call
        print(f"\n== the pair - {n} minus {CONTROL}, blind villager accuracy")
        print(f"   difference {v.diff:+.2%}" if v.diff is not None
              else "   difference refused")
        print(f"   Newcombe 95%          {_ci(v.newcombe)}   <- the interval the "
              "criterion names")
        print(f"   paired game bootstrap {_ci(v.bootstrap)}   beside it, never "
              "deciding")
        if v.newcombe and v.bootstrap and (_excludes_zero(v.newcombe)
                                           != _excludes_zero(v.bootstrap)):
            print("   the two intervals DISAGREE on zero - printed, not "
                  "resolved; the criterion named Newcombe")
        for r in v.reasons:
            print(f"   {r}")
        settled = pinned[CONTROL] and pinned[n]
        if not settled:
            calls[n] = "VOID"
        call = (v.call if settled
                else f"VOID (settings) - the arithmetic read {v.call}")
        print(f"   -> {call}")
    # One exit code over both pairs. A read is only whole when every pair it
    # promised landed: a tool that returned 0 on the half that worked would
    # publish one difference and say nothing about the missing one.
    return (0 if all(c in ("INFORMS", "NOT SHOWN") for c in calls.values())
            else 3)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    return report(Path(args[0]) if args else Path("eval/records"))


if __name__ == "__main__":
    sys.exit(main())
