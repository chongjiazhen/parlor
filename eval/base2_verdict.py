"""The post-merge two-round control, scored as its criterion promised.

``py -3 -m eval.base2_verdict [records-dir]`` reads the one live record
``eval/runs/changeling-base2.cmd`` writes (``cl-base2.json``) and its own random
control (``cl-base2-random.json``), and prints the read
``docs/changeling-base2-control-criterion.md`` pre-committed. There is no pair:
this record IS the control every later changeling successor criterion names,
recorded under the merged night rules on the same seeds S22's ``cl-rounds2``
played under the old ones. The arithmetic is ``eval.skin_pair_verdict``'s and
the bar is ``eval.gate3_bar``'s, both unchanged.

The SETTINGS PIN is the point. A control with one measured flag left on is a
second variable in every pair built on it, so every such flag is pinned to its
off value and an ABSENT key is a void, not an excuse - a record with no ``turns``
key is a pre-merge record, which is exactly what this run exists to replace.

A refused or void record is still AUDITED: the arithmetic prints below the
refusal and the exit code is 3, never an early return.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from core import integrity
from core.stats import bootstrap_ci, wilson
from eval.skin_pair_verdict import BLIND, Arm, _ci, accuracy, load, own_bar, seats_in

RECORD = "cl-base2"
CONTROL = "cl-base2-random"
#: The pre-merge record this control replaces. Printed beside the read as a
#: FREE read only - different rules, so no interval and no verdict.
PREDECESSOR = "cl-rounds2"
#: The blind stratum size below which the criterion REFUSES the read.
MIN_BLIND = 150
#: Every flag the driver marks "a MEASURED change", pinned to its off value.
MEASURED_FLAGS = {"notebook": False, "briefing": False, "turns": "fixed",
                  "phrasing": "as-is"}
EXPECTED = {"arm": "llm", "games": 200, "theme": "folk", "seats": 5, "seed": 5000,
            "rounds": 2, "no_thinking": True, "temperature": 0.8,
            "model": "qwen36-35b-a3b-iq3", "register": "character", "retries": 2,
            "max_tokens": 1536, "timeout": 240.0, **MEASURED_FLAGS}
_ABSENT = object()


def settings_voids(args: dict) -> list[str]:
    """Every criterion setting the record's own `args` contradicts or lacks."""
    out = []
    for k, v in EXPECTED.items():
        got = args.get(k, _ABSENT)
        if got is _ABSENT:
            out.append(f"{k} is ABSENT from args (a pre-flag record), criterion "
                       f"says {v!r}")
        elif got != v:
            out.append(f"{k} is {got!r}, criterion says {v!r}")
    return out


def call(*, pinned: bool, fallback: float, blind: int, holds: bool) -> str:
    """The verdict line, voids first, in the criterion's own order."""
    if not pinned:
        return "VOID (settings)"
    if fallback > integrity.VOID_BAR:
        return f"VOID (fallback {fallback:.2%} over {integrity.VOID_BAR:.0%})"
    if blind < MIN_BLIND:
        return f"REFUSED (blind stratum {blind} under {MIN_BLIND})"
    return "HOLDS" if holds else "NOT SHOWN"


def _load(records: Path, stem: str) -> tuple[Arm, dict]:
    path = records / f"{stem}.json"
    with open(path, encoding="utf-8") as fh:
        args = json.load(fh)["args"]
    arm = load(path)
    return Arm(name=stem, games=arm.games, fallback_rate=arm.fallback_rate,
               recovered_rate=arm.recovered_rate), args


def village_wins(arm: Arm) -> tuple[int, int]:
    scored = arm.scored
    return sum(1 for g in scored if g.get("winner") == "village"), len(scored)


def report(records: Path) -> int:
    arm, args = _load(records, RECORD)
    ctrl = _load(records, CONTROL)[0]

    print("== settings pin - the record's own args against the criterion")
    voids = settings_voids(args)
    pinned = not voids
    print(f"   {RECORD:10s} {'matches' if pinned else 'VOIDED'}")
    for v in voids:
        print(f"      {v}")

    print("\n== read the fallback rate FIRST")
    flag = (" RECOVERED FLAGGED"
            if arm.recovered_rate > integrity.RECOVERED_WARN_BAR else "")
    print(f"   {RECORD:10s} fallback {arm.fallback_rate:.2%}  recovered "
          f"{arm.recovered_rate:.2%}{flag}  games {len(arm.games)}, scored "
          f"{len(arm.scored)}")

    print("\n== gate #3 - blind villager accuracy against the run's own random "
          "control")
    hits, k = arm.blind
    bar, note = own_bar(ctrl.blind_rate, seats=seats_in(ctrl.games[0]))
    wil = wilson(hits, k)
    boot = bootstrap_ci(arm.scored, lambda s: accuracy(s, BLIND))
    holds = wil is not None and bar is not None and wil[0] > bar
    point = f"{hits / k:.2%}" if k else "refused"
    print(f"   {RECORD:10s} {hits}/{k} = {point}  Wilson {_ci(wil)}  "
          f"bootstrap-by-game {_ci(boot)}")
    bar_s = f"{bar:.2%}" if bar is not None else "no bar"
    print(f"              {note}; Wilson floor "
          f"{'clears' if holds else 'does NOT clear'} {bar_s}")
    print(f"              blind stratum {k} against the census 207 and the "
          f"criterion's floor {MIN_BLIND}")

    print("\n== free reads, none a gate")
    w, n = village_wins(arm)
    print(f"   village win rate {w}/{n} = {w / n:.2%}  Wilson {_ci(wilson(w, n))}"
          if n else "   village win rate refused")
    pre = records / f"{PREDECESSOR}.json"
    if pre.exists():
        old = load(pre)
        oh, ok = old.blind
        print(f"   {PREDECESSOR} (OLD rules, same seeds - not a pair, no interval): "
              f"{oh}/{ok} = {oh / ok:.2%}, fallback {old.fallback_rate:.2%}"
              if ok else f"   {PREDECESSOR}: refused")

    verdict = call(pinned=pinned, fallback=arm.fallback_rate, blind=k, holds=holds)
    print(f"\n   -> gate #3 {verdict}")
    return 0 if verdict in ("HOLDS", "NOT SHOWN") else 3


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    return report(Path(args[0]) if args else Path("eval/records"))


if __name__ == "__main__":
    sys.exit(main())
