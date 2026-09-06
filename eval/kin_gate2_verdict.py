"""``docs/changeling-kin-gate2-criterion.md`` as arithmetic - deck B's gate #2.

    py -3 -m eval.kin_gate2_verdict [records-dir]

Two live records played on the same seeds against the same live village -
``--arm llm`` (the pack live, which IS `kin1`) and ``--arm llm-village`` (the
pack at random). The unit is a GAME and the statistic is the pack win rate on the
scored denominator; the pair's figure is the difference, live pack minus random
pack, under a Newcombe interval with a paired game bootstrap beside it. Both arms
carry the same live village, so what moves between them is what the pack's play is
worth against a table that is actually deducing.

**Not `eval.gate2_pair_verdict` with a deck argument**, and the reason is the
settings pin: that module pins seats 5, seed 5000 and theme `folk`, so it would
VOID every record this criterion produces - or, worse, be edited until it did
not. One verdict module per criterion, the same rule that keeps
`eval.kin_verdict` separate from `eval.waker_verdict`.

Two contrasts are pre-registered beside the pair and NEITHER is a gate:

- **the cross-deck contrast** against the `SETUP_5` pair's -17.86%, which is what
  raised this arm - reported with the half-width that makes most differences
  unreadable, and with the confound named every time it prints;
- **the deck's own centre-pair cell**, seven seats with no `kindred`, which the
  criterion priced at ~25 scored games an arm and pre-registered NOT READABLE.

Voids first, a settings pin before any figure, and a pairing check: same seed
means the same deal - including `require_seated_kin`'s seeded retry loop - so
dawn truth should agree game by game. It is COUNTED, not assumed.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

from core import integrity
from core.stats import bootstrap_ci, wilson
from eval.kin_verdict import blind, blind_accuracy, fellow_votes, kin_seated
from eval.s5_verdict import votes, winnable
from eval.skin_pair_verdict import _ci, _excludes_zero, newcombe

ARMS = ("llm", "village")

#: Every binding value in `docs/changeling-kin-gate2-criterion.md` §Settings.
#: ``theme`` is here and is ``None`` on purpose: `kin1` carries ``theme: null``
#: where the S5 pair ran ``folk``, and a pin that left it out would accept a
#: themed arm and read it as paired.
_COMMON = {"theme": None, "rounds": 2, "seats": 7, "seed": 14000,
           "no_thinking": True, "temperature": 0.8, "max_tokens": 1536,
           "model": "qwen36-35b-a3b-iq3"}
EXPECTED = {
    "llm": {**_COMMON, "arm": "llm"},
    "village": {**_COMMON, "arm": "llm-village"},
}

#: Under this many scored games on either arm the pair is REFUSED, not failed.
GAMES_FLOOR = 190

RECORD = {"llm": "kin1", "village": "kin-gate2-village", "random": "kin1-random"}


@dataclass(frozen=True)
class Frozen:
    """A figure quoted from a landed read, never recomputed here."""
    diff: float
    ci: tuple[float, float]
    where: str


#: The `SETUP_5` gate #2 pair, READ 2026-09-03 (`docs/measurements.md`), scored by
#: `eval.gate2_pair_verdict` against `docs/changeling-gate2-pair-criterion.md`.
#: Quoted, not recomputed: it is a published number and this module is not its
#: instrument.
S5_PAIR = Frozen(diff=-0.1786, ci=(-0.2710, -0.0815),
                 where="docs/measurements.md, the SETUP_5 gate #2 pair, "
                       "READ 2026-09-03")


@dataclass(frozen=True)
class Arm:
    name: str
    games: list[dict]
    fallback_rate: float
    recovered_rate: float = 0.0
    args: dict | None = None

    @property
    def scored(self) -> list[dict]:
        return winnable(self.games)


@dataclass(frozen=True)
class Contrast:
    call: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Verdict:
    call: str
    reasons: tuple[str, ...]
    diff: float | None
    newcombe: tuple[float, float] | None
    bootstrap: tuple[float, float] | None
    split_lines: tuple[str, ...] = ()


def pack_wins(games: list[dict]) -> tuple[int, int]:
    """(pack wins, scored games) - the gate #2 numerator and denominator."""
    scored = winnable(games)
    return sum(1 for g in scored if g["winner"] == "pack"), len(scored)


def dawn_agreement(games_a: list[dict], games_b: list[dict]) -> tuple[int, int]:
    """How many same-seed pairs ended the night with the same dawn truth."""
    by_b = {g["game"]: g for g in games_b}
    pairs = [(g, by_b[g["game"]]) for g in games_a if g["game"] in by_b]
    return sum(1 for a, b in pairs if a["truth"] == b["truth"]), len(pairs)


def kin_split_rates(games: list[dict]) -> tuple[tuple[int, int], tuple[int, int]]:
    """((pack wins, games) with both `kindred` seated, (same) with both centred).

    Counted off the DEALT cards, the way every other `kindred` read in this tree
    is - a pair the night moved was still dealt to the table.
    """
    scored = winnable(games)
    seated = [g for g in scored if kin_seated(g)]
    centre = [g for g in scored if not kin_seated(g)]
    return ((sum(1 for g in seated if g["winner"] == "pack"), len(seated)),
            (sum(1 for g in centre if g["winner"] == "pack"), len(centre)))


def _se_from(ci: tuple[float, float] | None) -> float | None:
    """The standard error a 95% interval implies, half-width over 1.96.

    An approximation on top of a Newcombe interval, which is not symmetric - so
    it is good enough for a diagnostic contrast with no bar and would not be good
    enough for a gate. That is exactly why the criterion gives this contrast no
    bar.
    """
    if ci is None:
        return None
    return (ci[1] - ci[0]) / 2 / 1.96


def cross_deck(diff_b: float | None,
               ci_b: tuple[float, float] | None) -> Contrast:
    """Deck B's pair against the `SETUP_5` pair's -17.86%. NOT a gate.

    The criterion states the half-width in advance (~13.5 points) precisely so
    this cannot be read as a finding when it lands inside it, and names the
    confound - deck B differs from `SETUP_5` in table size AND in the card - so
    that no sentence downstream may attribute a gap to either one.
    """
    head = (f"   the SETUP_5 pair read {S5_PAIR.diff:+.2%} {_ci(S5_PAIR.ci)} "
            f"({S5_PAIR.where})")
    confound = ("   CONFOUNDED by construction: deck B differs from SETUP_5 in "
                "table size AND in the kindred pair, and nothing here separates "
                "them. Seven seats with no kindred is a deck that does not exist.")
    se_b, se_5 = _se_from(ci_b), _se_from(S5_PAIR.ci)
    if diff_b is None or se_b is None:
        return Contrast("NOT READABLE",
                        (head,
                         "   no interval on deck B's pair, so there is no "
                         "standard error to add - the contrast is refused rather "
                         "than computed from a point estimate",
                         confound))
    se = math.sqrt(se_b ** 2 + se_5 ** 2)
    gap = diff_b - S5_PAIR.diff
    half = 1.96 * se
    reads = abs(gap) > half
    return Contrast(
        "READS" if reads else "NOT READABLE",
        (head,
         f"   deck B minus SETUP_5 {gap:+.2%}, 95% half-width {half:.2%} "
         f"(the two pairs' standard errors added in quadrature)",
         f"   -> {'READS' if reads else 'NOT READABLE'}: the gap "
         f"{'exceeds' if reads else 'sits inside'} a half-width the criterion "
         "priced at ~13.5 points before the run. No bar, and not promotable to "
         "one.",
         confound))


def settings_voids(arm_name: str, args: dict) -> list[str]:
    want = EXPECTED[arm_name]
    return [f"{arm_name}: {k} is {args.get(k)!r}, criterion says {v!r}"
            for k, v in want.items() if args.get(k) != v]


def _split_lines(live: Arm, control: Arm) -> tuple[str, ...]:
    """The deck's own centre-pair cell, printed as the criterion pre-registered
    it: two rates, an interval, and NOT READABLE in the same breath."""
    out = ["   seven seats with no kindred is this deck's own internal control, "
           "and at this N it is not one"]
    for a in (live, control):
        (hs, ns), (hc, nc) = kin_split_rates(a.games)
        for label, h, n in (("kindred seated", hs, ns), ("both centred", hc, nc)):
            rate = f"{h / n:.2%}" if n else "n/a"
            out.append(f"   {a.name:8s} {label:15s} {h}/{n} = {rate}"
                       f"{' ' + _ci(wilson(h, n)) if n else ''}")
    out.append("   -> NOT READABLE, pre-registered as such: the criterion priced "
               "the centred cell at ~25 scored games an arm, where a win-rate "
               "interval spans ~40 points. Powering it needs ~1500 games an arm. "
               "It may not be promoted after the fact.")
    return tuple(out)


def verdict(live: Arm, control: Arm) -> Verdict:
    """Live pack minus random pack, voids first, in the criterion's order."""
    reasons = [f"{a.name}: fallback {a.fallback_rate:.2%} above "
               f"{integrity.VOID_BAR:.0%}"
               for a in (live, control) if a.fallback_rate > integrity.VOID_BAR]
    hl, nl = pack_wins(live.games)
    hc, nc_ = pack_wins(control.games)
    nc = newcombe(hc, nc_, hl, nl)              # signed live minus control
    boot = _paired_bootstrap(live.games, control.games)
    diff = None if not nl or not nc_ else hl / nl - hc / nc_
    split = _split_lines(live, control)
    if reasons:
        return Verdict("VOID", tuple(reasons), diff, nc, boot, split)
    for a in (live, control):
        if len(a.scored) < GAMES_FLOOR:
            reasons.append(f"{a.name}: {len(a.scored)} scored games, under "
                           f"{GAMES_FLOOR}")
    if reasons or nc is None:
        return Verdict("REFUSED",
                       tuple(reasons) or ("an arm has no scored games",),
                       diff, nc, boot, split)
    informs = _excludes_zero(nc)
    return Verdict("INFORMS" if informs else "NOT SHOWN",
                   (f"Newcombe interval {'excludes' if informs else 'includes'} "
                    "zero",),
                   diff, nc, boot, split)


def _paired_bootstrap(games_a, games_b):
    by_b = {g["game"]: g for g in winnable(games_b)}
    pairs = [(g, by_b[g["game"]]) for g in winnable(games_a) if g["game"] in by_b]

    def stat(sample):
        if not sample:
            return None
        a = sum(1 for p in sample if p[0]["winner"] == "pack") / len(sample)
        b = sum(1 for p in sample if p[1]["winner"] == "pack") / len(sample)
        return a - b

    return bootstrap_ci(pairs, stat)


def load(records: Path, stem: str, name: str) -> Arm:
    path = records / f"{stem}.json"
    with open(path, encoding="utf-8") as fh:
        summary = json.load(fh)
    with open(f"{path}.jsonl", encoding="utf-8") as fh:
        games = [json.loads(line) for line in fh if line.strip()]
    i = summary["score"]["integrity"]
    return Arm(name=name, games=games, fallback_rate=i["fallback_rate"],
               recovered_rate=i.get("recovered_rate", 0.0), args=summary["args"])


def report(records: Path) -> int:
    live = load(records, RECORD["llm"], "llm")
    ctrl = load(records, RECORD["village"], "village")
    rnd = load(records, RECORD["random"], "random")

    print("changeling gate #2 on deck B, as a pair")
    print("criterion: docs/changeling-kin-gate2-criterion.md (pre-committed, "
          "not editable)")

    print("\n== settings pin - each record's own args against the criterion")
    pinned = True
    for name, a in (("llm", live), ("village", ctrl)):
        vs = settings_voids(name, a.args or {})
        pinned &= not vs
        print(f"   {name:8s} {'matches' if not vs else 'VOIDED'}")
        for v in vs:
            print(f"      {v}")

    print("\n== read the fallback rate FIRST, per arm")
    for a in (live, ctrl):
        flag = (" RECOVERED FLAGGED"
                if a.recovered_rate > integrity.RECOVERED_WARN_BAR else "")
        print(f"   {a.name:8s} fallback {a.fallback_rate:.2%}  recovered "
              f"{a.recovered_rate:.2%}{flag}  games {len(a.games)}, scored "
              f"{len(a.scored)}")

    print("\n== pairing - dawn truth agreement, same seed, village-chosen night")
    agree, n = dawn_agreement(live.games, ctrl.games)
    print(f"   {agree}/{n} pairs share their dawn truth"
          + ("" if n and agree == n else
             "  <- the arms did not play the same night everywhere; the pair is "
             "weaker than same-seeds promises and this line says by how much"))

    print("\n== pack win rate per arm, scored denominator")
    for a in (live, ctrl, rnd):
        h, k = pack_wins(a.games)
        rate = f"{h / k:.2%}" if k else "refused"
        print(f"   {a.name:8s} {h}/{k} = {rate}  Wilson {_ci(wilson(h, k))}"
              + ("   (reference only, never deciding - it moves BOTH populations)"
                 if a is rnd else ""))

    v = verdict(live, ctrl)
    print("\n== the pair - live pack minus random pack, same live village")
    print(f"   difference {v.diff:+.2%}" if v.diff is not None
          else "   difference refused")
    print(f"   Newcombe 95%          {_ci(v.newcombe)}   <- the interval the "
          "criterion names")
    print(f"   paired game bootstrap {_ci(v.bootstrap)}   beside it, never "
          "deciding")
    if v.newcombe and v.bootstrap and (_excludes_zero(v.newcombe)
                                       != _excludes_zero(v.bootstrap)):
        print("   the two intervals DISAGREE on zero - printed, not resolved; "
              "the criterion named Newcombe")
    for r in v.reasons:
        print(f"   {r}")
    call = v.call if pinned else f"VOID (settings) - the arithmetic read {v.call}"
    print(f"\n   -> {call}")

    print("\n== the cross-deck contrast - the question that raised this arm, and "
          "NOT a gate")
    for line in cross_deck(v.diff, v.newcombe).lines:
        print(line)

    print("\n== the kindred split - an OBSERVATION, pre-registered NOT READABLE")
    for line in v.split_lines:
        print(line)

    print("\n== free reads, none of them a gate")
    print("   blind villager accuracy per arm - the same village population on "
          "both, so a gap says the pack's play changed what it had to work with")
    for a in (live, ctrl):
        acc, nn = blind_accuracy(a.scored), votes(a.scored, blind)
        rate = f"{acc:.2%}" if acc is not None else "n/a"
        print(f"   {a.name:8s} {rate} over {nn} blind votes"
              f"{' ' + _ci(wilson(round((acc or 0) * nn), nn)) if nn else ''}")
    print("   Read against the bar in force under the kindred criterion's "
          "own-arm clause (py -3 -m eval.kin_verdict), never SETUP_5's.")
    for a in (live, ctrl, rnd):
        hits, total = fellow_votes(a.scored)
        rate = f"{hits}/{total} = {hits / total:.2%}" if total else "no eligible votes"
        print(f"   kindred votes its shown fellow, {a.name:8s} {rate}"
              f"{' ' + _ci(wilson(hits, total)) if total else ''}")
    print("   Below the random rate is a seat acting on the told fact; at it is "
          "a seat acting on the name.")

    return 0 if pinned and v.call in ("INFORMS", "NOT SHOWN") else 3


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        return report(Path(args[0]) if args else Path("eval/records"))
    except FileNotFoundError as exc:
        print(f"no record at {exc.filename} - the arm has not been run")
        return 1


if __name__ == "__main__":
    sys.exit(main())
