"""``docs/changeling-kindred-criterion.md`` as arithmetic - the deck B verdict.

    py -3 -m eval.kin_verdict                       # the arm the criterion promised
    py -3 -m eval.kin_verdict <record.json>         # audit any other record
    py -3 -m eval.kin_verdict --transcript out.md   # and render the evidence

**One verdict module per criterion**, the pattern belfry landed and
``eval.waker_verdict`` carried onto deck A. This is not that module with a deck
argument, and the reason is not the seat count. Each criterion picks its bar as
THE HIGHER of two honest estimators, and which estimator wins differs: the waker
criterion's higher is the DERIVED per-vote chance (30.14% over a measured
28.82%), this one's is the MEASURED blind accuracy (25.39% over a derived
25.18%). A shared tool would have to guess which, and guessing wrong applies the
wrong criterion at exit 0.

That flip decides the own-arm clause too, which is the one judgment call in this
file and is made in the open: the clause says the run's own random arm replaces
the bar when it disagrees by more than a point, and it is read here against the
control's MEASURED blind accuracy, because that is the statistic the bar IS.
Reading a measured bar against a derived control compares two different objects,
and on `kin1` the two answer differently - 25.65% derived agrees, 31.30% measured
does not. Both are printed; the gate is called on the like-for-like one.

What it does NOT do: re-specify a gate, choose a statistic, or edit the criterion.
Every bar below is quoted from a document written before the run. Where the run
and the promise fail to line up, the mismatch is printed and left standing.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from core import integrity
from core.stats import bootstrap_ci, wilson
from eval.changeling_audit import _count as audit_count
from eval.s5_verdict import (accuracy, dawn_wolves, derived_chance, load,
                             seats_in, stratum, villager_votes, votes, winnable)

#: The arm the criterion promised, and its paired control on the same seeds.
CAMPAIGN = "eval/records/kin1.json"
CONTROL = "eval/records/kin1-random.json"
DOC = "docs/changeling-kindred-criterion.md"

#: **THE BAR.** Quoted from the criterion, which measured it BEFORE the run with
#: ``--arm random --seats 7 --games 4000 --seed 910000``, record
#: ``eval/records/kin-chance.json``: the arm's own MEASURED blind accuracy over
#: 5376 blind votes. Its derived per-vote chance is beside it, and the criterion
#: names the HIGHER so a reader cannot pick after the fact. They sit 0.2 points
#: apart, inside the criterion's own one-point tolerance, so either would do -
#: naming the higher makes the gate harder, which is the direction a
#: pre-commitment should err in.
CRITERION_BAR = 0.2539
DERIVED_ARM_CHANCE = 0.2518

#: The criterion's own tolerance: "if the run's own random arm disagrees with
#: 25.39% by more than a point, that arm is the bar and this number is the thing
#: that was wrong." A point is a POINT, not a proportion of the rate.
OWN_ARM_TOLERANCE = 0.01

#: "A blind stratum under 150 votes makes the gate REFUSED rather than failed."
BLIND_FLOOR_VOTES = 150

#: Pre-committed power: 1.359 blind votes per scored game x 200 x 98.9% winnable.
PREDICTED_BLIND_VOTES = 269
#: "the floor clears 25.39% from a true rate of 31% upward; 30% does not clear"
PROMISED_DETECTABLE = 0.31

GAMES_PROMISED = 200

#: The deck, for the instrument control. ``games/changeling/roles.py``
#: ``SETUP_7_KIN``: seven seats, three centre, ten cards.
SEATS = 7


def blind(v: dict) -> bool:
    """The gate's own denominator: a villager seat the night told NOTHING, keyed
    by S10's told-based rule. ``villager_votes`` has already dropped dawn wolves."""
    return v["knowledge_class"] == "none"


def blind_accuracy(games: list[dict]) -> float | None:
    return accuracy(games, blind)


def kin_seats(game: dict) -> list[int]:
    """The seats DEALT ``kindred``, in seat order.

    Dealt, not held, and the distinction is this deck's whole question: a
    `kindred` whose card the night moved was never told, so it still plays on the
    certainty it woke with. That stale certainty is the read, and keying off
    ``truth`` would silently drop exactly the seats it is about.
    """
    return sorted(int(seat) for seat, card in (game.get("dealt") or {}).items()
                  if card == "kindred")


def kin_seated(game: dict) -> bool:
    """Both `kindred` at the table. ``require_seated_kin`` deals both seated or
    both to the centre, so this is a two-valued split and ``kin_split_ok`` below
    is what checks the deal actually honoured it."""
    return len(kin_seats(game)) == 2


def kin_split_ok(game: dict) -> bool:
    """The deck's own dealing constraint, as an instrument control.

    ``require_seated_kin`` retries a deal that seats one `kindred` and centres
    the other. One such game is a different deck, so it is REPORTED rather than
    scored around.
    """
    return len(kin_seats(game)) in (0, 2)


def kin_votes(games: list[dict]) -> list[dict]:
    """Villager votes cast BY a `kindred` seat. A wolf's vote is a different act,
    so ``villager_votes`` has already dropped them - including a `kindred` whose
    card was stolen and who holds ``pack`` at dawn."""
    out = []
    for game in games:
        seats = set(kin_seats(game))
        out += [v for v in villager_votes(game) if v["seat"] in seats]
    return out


def other_votes(games: list[dict]) -> list[dict]:
    """Every OTHER villager vote at the same tables - the comparison set."""
    out = []
    for game in games:
        seats = set(kin_seats(game))
        out += [v for v in villager_votes(game) if v["seat"] not in seats]
    return out


def _pct(value) -> str:
    return "n/a" if value is None else f"{value:.2%}"


def _ci(interval) -> str:
    return "" if interval is None else f" [{interval[0]:.2%}, {interval[1]:.2%}]"


def _rate(vs: list[dict]) -> float | None:
    return sum(v["target_holds_pack"] for v in vs) / len(vs) if vs else None


def _band(vs: list[dict]) -> str:
    n = len(vs)
    return _ci(wilson(round((_rate(vs) or 0) * n), n)) if n else ""


def control_reads(path: str) -> dict | None:
    """The paired random arm on the same seeds - what the own-arm clause reads.

    ``None`` when it is absent, and that is REPORTED rather than defaulted: S2
    ran no random side, the clause had nothing to fire on, and S5 had to record
    that. A tool that quietly used the criterion's number would have hidden it.
    """
    try:
        summary, games = load(path)
    except FileNotFoundError:
        return None
    live = winnable(games)
    return {"path": path, "games": len(games), "scored": len(live),
            "derived": derived_chance(live), "blind": blind_accuracy(live),
            "blind_votes": votes(live, blind),
            "arm": summary.get("args", {}).get("arm")}


def integrity_lines(summary: dict, games: list[dict]) -> tuple[list[str], bool]:
    """The pre-committed void conditions. Returns (lines, voided).

    "Fallback rate above 10% voids every verdict"; "recovered rate above 25% does
    NOT void - flagged beside the verdict". Both quoted from the criterion.
    """
    score = summary.get("score", {})
    out, voided = [], False
    decisions = sum(g.get("decisions", 0) for g in games)
    fallbacks = sum(g.get("fallbacks", 0) for g in games)
    recovered = sum(g.get("recovered", 0) for g in games)
    rate = fallbacks / decisions if decisions else 0.0
    if rate > 0.10:
        out.append(f"   VOID: fallback {rate:.2%} of {decisions} decisions is over "
                   "the pre-committed 10% ceiling. A decision no model could make "
                   "legally is played at random; a run that hides that is the "
                   "random policy wearing a model's name.")
        voided = True
    else:
        out.append(f"   fallback {fallbacks}/{decisions} = {rate:.2%}, under the "
                   "10% ceiling")
    rec_rate = recovered / decisions if decisions else 0.0
    flag = (" - FLAGGED beside the verdict, not a void"
            if rec_rate > integrity.RECOVERED_WARN_BAR else "")
    out.append(f"   recovered {recovered}/{decisions} = {rec_rate:.2%}{flag}")
    played = score.get("games_completed", len(games))
    if played < GAMES_PROMISED:
        out.append(f"   VOID: {played} played games against {GAMES_PROMISED} "
                   "promised - a short run is not a small arm")
        voided = True
    else:
        out.append(f"   {played} played games, as promised")
    return out, voided


def fellow_votes(games: list[dict]) -> tuple[int, int]:
    """(hits, denominator) - how often a `kindred` votes the fellow it was SHOWN.

    The criterion names this read and names how to price it: "Random play on this
    deck is the reference rate; a model acting on the told fact sits below it, a
    model acting on the name sits at it." So it is reported against the paired
    control and never alone - a rate with no reference cannot tell those apart.

    Narrower than `eval.changeling_audit`'s `shown-village` class, which pools
    every village reveal - a `spotter` look, a `swapper` take and a `kindred`
    meet all land in it. Pooled, the two cards' behaviour cannot be separated,
    and the `kindred` meet is what this deck added.

    Built on that module's own ``_count`` rather than a second walk of the log:
    a duplicate reveal parser is how the two would drift apart.
    """
    def fellows(shown):
        return {s for s, label in shown if label == "fellow-kindred"}

    hits, total, _, _ = audit_count(
        games,
        eligible=lambda voter, shown: bool(fellows(shown)),
        dominated=lambda target, shown: target in fellows(shown))
    return hits, total


def _diff(games: list[dict], pick_a, pick_b):
    """(rate_a - rate_b) over a resampled list of GAMES, or ``None``.

    The unit is the game, not the vote - the two `kindred` votes and the table's
    votes in one game share a deal, a night and a table, so treating them as
    independent draws reports an interval far tighter than the data supports.
    """
    a = [v for g in games for v in pick_a(g)]
    b = [v for g in games for v in pick_b(g)]
    if not a or not b:
        return None
    return (sum(v["target_holds_pack"] for v in a) / len(a)
            - sum(v["target_holds_pack"] for v in b) / len(b))


def kin_seat_read(games: list[dict]) -> list[str]:
    """**The question this deck was built to ask**, and an OBSERVATION with no
    bar - the criterion pre-registered it that way and forbids promoting it.

    Two comparisons, fixed before the numbers were looked at, each reported as a
    DIFFERENCE with a game bootstrap rather than two intervals side by side.
    Overlapping Wilson bands are not a comparison: they answer "could each rate
    be equal to some third value", which is not the question asked.

    1. the `kindred` seats against every other villager at the same tables;
    2. against the ``identity`` stratum only - the like-for-like set, since those
       seats also know a card, so a gap here is about holding a certain VILLAGE
       identity rather than about being told anything at all. The waker deck's
       read turned on exactly this distinction and the whole-table comparison is
       close to tautological.

    **A `kindred` is never in the blind stratum** - MEET tells it something - so
    the seated-versus-centre split is a different reading and cannot answer this.
    """
    seated = [g for g in games if kin_seated(g)]

    # One implementation each, shared with the module-level readers. A second
    # copy here is what a test can guard while the report calls the other:
    # measured on the waker deck, a mutant that put the special seat back into
    # the table set passed 24 of 24 while these were duplicated.
    def k_of(g):
        return kin_votes([g])

    def t_of(g):
        return other_votes([g])

    def ident_of(g):
        return [v for v in t_of(g) if v["knowledge_class"] == "identity"]

    out = ["", "the kindred SEATS themselves - the question the deck was built "
           "to ask",
           "   pre-registered as an OBSERVATION with no bar. Differences carry a "
           "game bootstrap; two overlapping Wilson bands are not a comparison."]

    kv = [v for g in seated for v in k_of(g)]
    tv = [v for g in seated for v in t_of(g)]
    iv = [v for g in seated for v in ident_of(g)]
    for label, vs in (("kindred seat", kv), ("every other villager", tv),
                      ("...of those, identity", iv)):
        out.append(f"   {label:24s}{_pct(_rate(vs)):>8s}{_band(vs)} "
                   f"({len(vs)} votes)")

    for label, pick in (("vs the whole table", t_of), ("vs identity only", ident_of)):
        point = _diff(seated, k_of, pick)
        ci = bootstrap_ci(seated, lambda gs, p=pick: _diff(gs, k_of, p))
        if point is None:
            # A side with no votes has no difference. "SPANS zero" would read as
            # a measured null, which is a stronger claim than the data makes.
            note = "  - NOT READABLE, one side has no votes"
        elif ci is not None and (ci[0] > 0 or ci[1] < 0):
            note = "  - the interval clears zero"
        else:
            note = "  - the interval SPANS zero"
        out.append(f"   difference {label:20s} {_pct(point)}{_ci(ci)}{note}")

    # The stale certainty, which is the half the criterion refused to pre-commit
    # a direction for: a `kindred` the night MOVED still plays on what MEET told
    # it, and the seat is never informed.
    moved = [v for g in seated for v in k_of(g)
             if (g.get("dealt") or {}).get(str(v["seat"]))
             != (g.get("truth") or {}).get(str(v["seat"]))]
    intact = [v for g in seated for v in k_of(g)
              if (g.get("dealt") or {}).get(str(v["seat"]))
              == (g.get("truth") or {}).get(str(v["seat"]))]
    for label, vs in (("kindred, card was moved", moved),
                      ("kindred, card untouched", intact)):
        out.append(f"   {label:24s}{_pct(_rate(vs)):>8s}{_band(vs)} "
                   f"({len(vs)} votes)")
    out.append("   No bar, no verdict, and not promotable to one - the criterion "
               "said so before the run.")
    return out


def report(path: str = CAMPAIGN, control_path: str = CONTROL) -> tuple[list[str], int]:
    summary, games = load(path)
    args = summary.get("args", {})
    off_criterion = path != CAMPAIGN
    out = [f"changeling kindred arm - {path}",
           f"criterion: {DOC} (pre-committed, not editable)"]
    if off_criterion:
        out += ["", f"** NOT the pre-committed arm ({CAMPAIGN} is in force). The "
                    "arithmetic below is an AUDIT of this record, never a verdict. **"]

    # ---- instrument control, first and always -----------------------------
    live = winnable(games)
    seat_counts = {seats_in(g) for g in games}
    out += ["", "instrument control - the record against what the criterion promised"]
    out.append(f"   seats {sorted(seat_counts)} "
               + (f"- the {SEATS}-seat kindred deck" if seat_counts == {SEATS}
                  else "- DISAGREES: the criterion is SETUP_7_KIN, seven seats"))
    for field, want in (("seats", SEATS), ("seed", 14000), ("temperature", 0.8),
                        ("rounds", 2), ("arm", "llm")):
        got = args.get(field)
        out.append(f"   {field:12s} {got!r}"
                   + ("" if got == want else f"  DISAGREES: promised {want!r}"))
    if not args.get("no_thinking"):
        out.append("   no_thinking  DISAGREES: the criterion promised --no-thinking")

    # The deck's own dealing constraint. A split pair is a different deck, so it
    # is counted and named rather than scored around.
    split = [g for g in games if not kin_split_ok(g)]
    out.append(f"   require_seated_kin  {len(games) - len(split)}/{len(games)} "
               "deals seat both kindred or centre both"
               + ("" if not split else f"  DISAGREES: {len(split)} deal(s) split "
                  "the pair, which SETUP_7_KIN retries and never deals"))

    published = summary.get("score", {}).get("gate3_deduction", {}).get("blind_votes")
    recomputed = votes(live, blind)
    agrees = published is None or published == recomputed
    out.append(f"   blind votes  scorer {published}, recomputed {recomputed}"
               + ("  agrees" if agrees else "  DISAGREES"))
    if not agrees:
        out += ["", "no verdict: a number this file derives is worth nothing until "
                    "it agrees with what the scorer published."]
        return out, 1

    # ---- the void conditions ----------------------------------------------
    out += ["", "void conditions, pre-committed"]
    lines, voided = integrity_lines(summary, games)
    out += lines
    out.append(f"   {len(games) - len(live)} game(s) seated no pack at dawn and are "
               f"excluded; scored on {len(live)}")

    # ---- the bar, and the own-arm clause -----------------------------------
    ctrl = control_reads(control_path)
    bar, bar_why = CRITERION_BAR, "the criterion's pre-measured blind accuracy"
    out += ["", "the bar - and the clause that can move it"]
    out.append(f"   criterion bar {CRITERION_BAR:.2%}, the MEASURED blind accuracy "
               f"of an --arm random sweep at n=4000 (its derived per-vote chance "
               f"was {DERIVED_ARM_CHANCE:.2%}; the criterion names the HIGHER)")
    if ctrl is None:
        out.append(f"   this run's own random arm: ABSENT at {control_path}. The "
                   "own-arm clause has nothing to fire on and the criterion's bar "
                   "stands. Recorded, not resolved.")
    else:
        out.append(f"   this run's own random arm: blind accuracy "
                   f"{_pct(ctrl['blind'])} over {ctrl['blind_votes']} votes on "
                   f"{ctrl['scored']} scored games, derived chance "
                   f"{ctrl['derived']:.2%}")
        out.append("   the clause is read against the MEASURED figure, because "
                   "that is the statistic the bar IS - a measured bar against a "
                   "derived control compares two different objects")
        gap = abs((ctrl["blind"] or 0) - CRITERION_BAR)
        if ctrl["blind"] is not None and gap > OWN_ARM_TOLERANCE:
            bar = ctrl["blind"]
            bar_why = (f"the RUN'S OWN random arm - it disagrees with the "
                       f"criterion's {CRITERION_BAR:.2%} by {gap:.2%}, over the "
                       "one-point tolerance, so the criterion says this arm is "
                       "the bar and its number was the thing that was wrong")
        else:
            out.append(f"   agrees within {OWN_ARM_TOLERANCE:.0%} ({gap:.2%}), so "
                       "the criterion's bar stands")
        d_gap = abs(ctrl["derived"] - CRITERION_BAR)
        out.append(f"   for the reader: the control's DERIVED chance is "
                   f"{d_gap:.2%} from the criterion, which would "
                   + ("also move" if d_gap > OWN_ARM_TOLERANCE else "NOT move")
                   + " the bar. Printed because the choice of figure is a "
                     "judgment and a reader should see both.")
    out.append(f"   THE BAR IS {bar:.2%} - {bar_why}")

    # ---- gate #3 ------------------------------------------------------------
    n = votes(live, blind)
    hits = round((blind_accuracy(live) or 0) * n)
    out += ["", "gate #3 - blind villager accuracy, the pre-committed statistic"]
    out.append("   statistic  votes by villager seats the night told NOTHING "
               "(`none` stratum, S10's told-based rule)")
    if n < BLIND_FLOOR_VOTES:
        out += [f"   {hits}/{n} = {_pct(blind_accuracy(live))}",
                f"   REFUSED, not failed: {n} blind votes is under the "
                f"pre-committed floor of {BLIND_FLOOR_VOTES}. An interval this "
                "wide spans everything and would read as a result."]
        return out, 2 if voided else 3

    wil = wilson(hits, n)
    boot = bootstrap_ci(live, blind_accuracy)
    out += [f"   {hits}/{n} = {blind_accuracy(live):.2%}",
            f"   Wilson    floor {wil[0]:.2%}{_ci(wil)}",
            f"   bootstrap floor {boot[0]:.2%}{_ci(boot)}   (over games, so wider "
            "- votes in one game share a deal)"]
    out.append("   the criterion requires BOTH floors to clear: 'the scorer "
               "publishes a game bootstrap and wilson is available; both are "
               "computed and both must clear'")
    clears = {"Wilson": (wil[0], wil[0] > bar), "bootstrap": (boot[0], boot[0] > bar)}
    for name, (floor, ok) in clears.items():
        out.append(f"      {name} floor {floor:.2%} "
                   f"{'clears' if ok else 'does NOT clear'} {bar:.2%}")
    holds = all(ok for _, ok in clears.values()) and not voided
    if voided:
        out.append("   -> gate #3 VOID - a void condition fired above. The "
                   "arithmetic is printed because a refused record is still "
                   "audited.")
    else:
        out.append(f"   -> gate #3 {'HOLDS' if holds else 'NOT SHOWN'}"
                   + ("" if holds else " - the criterion's answer for a marginal "
                      "landing is 'not shown', and it pre-committed to no second "
                      "campaign chasing it"))

    out += ["", "   power, as computed BEFORE the run, against what landed:",
            f"      predicted ~{PREDICTED_BLIND_VOTES} blind votes; landed {n}"]
    for rate in (0.29, 0.30, PROMISED_DETECTABLE, 0.33, 0.35):
        floor = wilson(round(rate * n), n)[0]
        out.append(f"      a true {rate:.0%}: Wilson floor {floor:.2%} vs "
                   f"{bar:.2%} -> {'clears' if floor > bar else 'does NOT clear'}")
    out.append(f"      The promise: \"the floor clears {CRITERION_BAR:.2%} from a "
               f"true rate of {PROMISED_DETECTABLE:.0%} upward; "
               f"{PROMISED_DETECTABLE - 0.01:.0%} does not clear\". Read it "
               "against the bar in force above, which the own-arm clause may "
               "have moved.")

    # ---- gate #2, conditional ----------------------------------------------
    out += ["", "gate #2 - deception, conditional on #3"]
    if not holds:
        out.append("   NOT READ. Villagers at chance hand the pack a win rate with "
                   "no deception in it - on this deck the random arm alone gives "
                   "it 67.31% - so #2 is unreadable until #3 holds. The criterion "
                   "says so in advance.")
    else:
        village = sum(1 for g in live if g.get("winner") == "village")
        pack_rate = 1 - village / len(live)
        pw = wilson(len(live) - village, len(live))
        out.append(f"   pack win rate {pack_rate:.2%}{_ci(pw)} over {len(live)} "
                   "scored games")
        if ctrl is None:
            out.append("   no own random arm to read it against, and the "
                       "criterion forbids the 67.31% reference standing in for "
                       "one - that is a reference point, not a control.")
        else:
            out.append("   against THIS RUN'S own random arm, never the 67.31% "
                       "reference, which the criterion calls a reference point "
                       "rather than a control")
        out.append("   NO VERDICT: the criterion declares no bar for #2, so it is "
                   "reported as a rate with an interval and nothing more.")

    # ---- the kindred split - an observation, never a gate -------------------
    seated = [g for g in live if kin_seated(g)]
    absent = [g for g in live if not kin_seated(g)]
    out += ["", "the kindred split - an OBSERVATION with no bar, and the criterion "
            "forbids promoting it to one after the fact"]
    for label, subset in (("kindred seated", seated), ("kindred in centre", absent)):
        nn = votes(subset, blind)
        acc = blind_accuracy(subset)
        out.append(f"   {label:18s} {len(subset):3d} games, {nn:3d} blind votes, "
                   f"{_pct(acc)}{_ci(wilson(round((acc or 0) * nn), nn))}")
    out.append("   Randomised within the run, so these are different deals and not "
               "a paired pair. The criterion priced the absent side at ~25 games "
               "and ~34 blind votes and said in advance it may read as 'not "
               "readable'.")

    # ---- free off the same records, none of them a gate ---------------------
    out += ["", "free off the same records, and none of them a gate"]
    for cls in ("false", "none"):
        nn = votes(live, stratum(cls))
        out.append(f"   `{cls}` stratum   {_pct(accuracy(live, stratum(cls)))} "
                   f"({nn} votes)")
    div = [v for g in live for v in villager_votes(g) if v["voter_diverged"]]
    intact = [v for g in live for v in villager_votes(g) if not v["voter_diverged"]]
    for label, vs in (("diverged", div), ("intact", intact)):
        out.append(f"   {label:12s}    {_pct(_rate(vs))} ({len(vs)} votes)")
    out.append("   None of them may be promoted to a gate after the fact.")

    # The criterion's fourth free read, and the one that needs the control to
    # mean anything at all.
    hits, total = fellow_votes(live)
    out += ["", "how often a kindred votes the fellow it was SHOWN - the "
            "criterion's own reading, against random play on the same deck"]
    if not total:
        out.append("   no eligible votes - nothing to read")
    else:
        out.append(f"   this arm  {hits}/{total} = {hits / total:.2%}"
                   f"{_ci(wilson(hits, total))}")
    if ctrl is None:
        out.append("   no control, so no reference rate - the criterion says a "
                   "model acting on the told fact sits BELOW random and one "
                   "acting on the name sits AT it, and neither is readable "
                   "without the random rate.")
    else:
        try:
            _, c_games = load(control_path)
        except FileNotFoundError:      # pragma: no cover - control_reads got it
            c_games = []
        c_hits, c_total = fellow_votes(winnable(c_games))
        if c_total:
            out.append(f"   random    {c_hits}/{c_total} = {c_hits / c_total:.2%}"
                       f"{_ci(wilson(c_hits, c_total))}  - the reference rate")
        else:
            out.append("   random    no eligible votes in the control")
    out.append("   Not a gate and no bar. Below the reference is a seat acting "
               "on the told fact; at it is a seat acting on the name.")
    out += kin_seat_read(live)

    out += ["", "**A dated snapshot of one model on one deck, never a claim about "
            "models.** Nothing here transfers from SETUP_5 or the waker deck: wolf "
            "density moves 2/5 to 2/7, so the bar was re-measured, not inherited."]
    if voided:
        return out, 2
    return out, 0


def transcript(path: str, lines: list[str], rendered_at: str) -> list[str]:
    """The committed evidence, rendered from the SAME lines the verdict printed.

    Not a second scorer: the body below IS the verdict's output, so the artifact
    cannot disagree with the tool a reader recomputes from.
    """
    return ["# Changeling - kindred arm verdict", "",
            f"Rendered {rendered_at} from untracked",
            f"`{path}` and its `.jsonl` sibling, by `py -3 -m eval.kin_verdict`.",
            "", f"Criterion `{DOC}`, pre-committed and not editable.", "",
            "```text", *lines, "```"]


def main() -> int:
    ap = argparse.ArgumentParser(
        description="apply the changeling kindred-deck criterion")
    ap.add_argument("record", nargs="?", default=CAMPAIGN,
                    help=f"the run summary .json (default {CAMPAIGN})")
    ap.add_argument("--control", default=CONTROL,
                    help="the paired random arm the own-arm clause reads")
    ap.add_argument("--transcript", metavar="PATH",
                    help="also render the committed evidence. A REFUSED record "
                         "still renders - the refusal is the finding, and a "
                         "renderer that returned early would leave a published "
                         "number with no artifact behind it.")
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        lines, code = report(args.record, args.control)
    except FileNotFoundError as exc:
        print(f"no record at {exc.filename} - the arm has not been run")
        return 1
    print(chr(10).join(lines))
    if args.transcript:
        # Stamped from the CLOCK, never from a date in a prompt.
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        body = transcript(args.record, lines, stamp)
        with open(args.transcript, "w", encoding="utf-8") as fh:
            fh.write(chr(10).join(body) + chr(10))
        print(f"{chr(10)}wrote {args.transcript}")
    return code


if __name__ == "__main__":
    sys.exit(main())
