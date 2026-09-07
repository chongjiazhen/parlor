"""The paired `kindred` fellow-vote difference on deck B - an INSTRUMENT.

    py -3 -m eval.kin_fellow_pair [records-dir]

`docs/changeling-kin-gate2-criterion.md` named the fellow-vote rate a FREE READ
with no verdict line, and the pair it produced left two rates whose Wilson bands
overlap: 6.18% [4.12%, 9.18%] against a live pack, 10.11% [7.39%, 13.68%] against
a random one. Two overlapping bands are not a comparison - they answer "could each
rate equal some third value", which is not the question. The arms share their
deals, so the difference has a PAIRED interval available to it, and computing it
is the whole of this module.

**It reads records already on disk and costs no card**, which is why it can
outrank the runs it is waiting on (`GLOSSARY.md`, instrument).

**No criterion, no bar, no gate, and no verdict line.** The criterion that
produced these records declared this read free, and an instrument written after
the numbers exist may not invent a bar for them - that is the promotion
`AGENTS.md` forbids. What it may say is whether the paired interval excludes
zero, because that is arithmetic and not a call.

The sign is live minus random. **Below zero is the live arm voting its shown
fellow LESS**, which is the deck's own reading of a seat acting on the told fact
rather than on the name.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from core.stats import bootstrap_ci
from eval.kin_verdict import fellow_votes
from eval.s5_verdict import winnable
from eval.skin_pair_verdict import newcombe

RECORD = {"llm": "kin1", "village": "kin-gate2-village"}


@dataclass(frozen=True)
class Pair:
    hits_a: int
    total_a: int
    hits_b: int
    total_b: int
    diff: float | None
    bootstrap: tuple[float, float] | None
    newcombe: tuple[float, float] | None

    @property
    def excludes_zero(self) -> bool:
        """The PAIRED interval's answer, never Newcombe's. Newcombe treats the
        arms as independent and these are the same deals played twice."""
        if self.bootstrap is None:
            return False
        lo, hi = self.bootstrap
        return lo > 0 or hi < 0


def pair_games(games_a: list[dict], games_b: list[dict]
               ) -> list[tuple[dict, dict]]:
    """Game pairs matched on the record's ``game`` index, never on file position.

    Unwinnable games leave BOTH arms - a game dropped from one and kept in the
    other stops the deals matching, which is the thing pairing is for.
    """
    by_b = {g["game"]: g for g in winnable(games_b)}
    return [(g, by_b[g["game"]]) for g in winnable(games_a) if g["game"] in by_b]


def _rates(pairs: list[tuple[dict, dict]]):
    ha, na = fellow_votes([p[0] for p in pairs])
    hb, nb = fellow_votes([p[1] for p in pairs])
    return ha, na, hb, nb


def paired_bootstrap(pairs: list[tuple[dict, dict]]
                     ) -> tuple[float, float] | None:
    """Resample the PAIRS, keeping each seed's two plays together.

    The unit is the pair of games dealt from one seed. A `kindred`'s two votes in
    one game share a deal, a night and a table, so resampling votes would report
    an interval far tighter than the deals support - the same reason
    `eval.kin_verdict._diff` takes the game as its unit.
    """
    def stat(sample):
        ha, na, hb, nb = _rates(sample)
        if not na or not nb:
            return None
        return ha / na - hb / nb

    return bootstrap_ci(pairs, stat)


def fellow_pair(games_a: list[dict], games_b: list[dict]) -> Pair:
    """The difference, live minus random, with its paired interval.

    ``diff`` is ``None`` when either arm seated no eligible vote: a `kindred`
    that never voted is not a rate of zero, it is no rate, and dividing would
    manufacture one.
    """
    pairs = pair_games(games_a, games_b)
    ha, na, hb, nb = _rates(pairs)
    if not na or not nb:
        return Pair(ha, na, hb, nb, None, None, None)
    return Pair(ha, na, hb, nb, ha / na - hb / nb,
                paired_bootstrap(pairs),
                newcombe(hb, nb, ha, na))


def load(records: Path, stem: str) -> list[dict]:
    with open(records / f"{stem}.json.jsonl", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x:+.2%}"


def report(records: Path) -> int:
    live = load(records, RECORD["llm"])
    ctrl = load(records, RECORD["village"])
    out = fellow_pair(live, ctrl)

    print("the kindred fellow-vote rate, as a PAIR - deck B")
    print("instrument, not a criterion: the gate #2 criterion declared this read "
          "free,")
    print("so there is no bar here and none may be added now.")
    print(f"\n== pairs, matched on the record index   {len(pair_games(live, ctrl))}")
    print("\n== the rate per arm, on the paired games")
    print(f"   llm      {out.hits_a}/{out.total_a} = {out.hits_a / out.total_a:.2%}"
          if out.total_a else "   llm      no eligible vote")
    print(f"   village  {out.hits_b}/{out.total_b} = {out.hits_b / out.total_b:.2%}"
          if out.total_b else "   village  no eligible vote")

    print("\n== the difference, live pack minus random pack, on the same deals")
    if out.diff is None:
        print("   no rate on one arm - nothing to difference")
        return 0
    print(f"   difference {_pct(out.diff)}")
    if out.bootstrap:
        lo, hi = out.bootstrap
        print(f"   paired game bootstrap [{_pct(lo)}, {_pct(hi)}]   <- the "
              "interval this instrument reads")
    if out.newcombe:
        lo, hi = out.newcombe
        print(f"   Newcombe 95%          [{_pct(lo)}, {_pct(hi)}]   beside it, "
              "and NOT what the answer turns on - it treats the arms as "
              "independent, and they are the same deals")
    print("\n   -> the paired interval "
          + ("EXCLUDES zero" if out.excludes_zero else "includes zero"))
    print("   Below zero is the live arm voting its shown fellow LESS - a seat "
          "acting on the told fact.")
    print("   No verdict line: this read was pre-registered free and stays free.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    return report(Path(args[0]) if args else Path("eval/records"))


if __name__ == "__main__":
    raise SystemExit(main())
