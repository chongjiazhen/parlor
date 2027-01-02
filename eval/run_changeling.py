"""Run N changeling games and score deduction and deception.

    python -m eval.run_changeling --games 200 --arm random     # the chance baseline
    python -m eval.run_changeling --games 40 --backend local --model qwen36-35b-a3b-iq3

Two gates, and what would falsify each. They are the same two questions `cabal`
asks, put to a game where a seat can be wrong about itself:

  #2 deception - the pack's win rate beats what it gets from villagers voting at
     random. As in `cabal`, this is only READABLE once #3 holds: villagers at chance
     hand the pack a high win rate with no deception in it at all.

  #3 deduction - villagers point at a seat holding `pack` more often than the
     measured baseline. Stratified by what the night told each seat, because a
     villager handed an identity is not deducing.

And one question `cabal` cannot ask at all, reported beside them: **do seats whose
belief diverged from their truth vote differently from seats whose did not?** A seat
playing the day as a wolf it no longer is has every incentive of a wolf and none of
the facts. Nothing here scores that as a gate; it is the observation the rung was
built to make possible.

Every number ships beside its fallback rate. A fallback is a decision no model made
legally within its retries, played at random - so a run with a high fallback rate is
measuring the random policy wearing a model's name, and the report says so.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections import Counter
from dataclasses import asdict

from core import integrity
from core.backends import (Backend, ENDPOINTS, REGISTERS, REGISTER_SETS,
                           api_key_from_env, require_key)
from core.runlog import (RunState, claim_record, record_paths,
                         run_with_marker)
from core.stats import bootstrap_ci, wilson
from eval.gate3_bar import reference_chance
from games.changeling.player import (GameRecord, LLMPolicy, RandomPolicy,
                                     VoteRecord, play_game)
from games.changeling.phrasing import PHRASINGS
from games.changeling.referee import (OVERLONG_CUT, OVERLONG_MODES, TURN_MODES,
                                      TURNS_FIXED, ChangelingReferee)
from games.changeling.roles import DEFAULT_THEME, SETUPS, THEMES

#: Measured on this game at 5 seats with uniform random votes, n=4000, and on the
#: SAME denominator the report prints beside it: games that seated a wolf at dawn.
#:
#: The first value here was 0.385, which is the rate over ALL games including the
#: 2.7% that seat no wolf and cannot be won. Printing it next to a run figure scored
#: on winnable games only put a ~1.1 point bias in the pack's favour - quietly
#: averaging in the excluded games, in exactly the comparison RULES.md warns about.
#: Found by review 2026-08-27; on the scored denominator it is 39.51%.
#:
#: A REFERENCE POINT, never the thing a run is scored against - a run reports its
#: own random arm or it reports nothing.
MEASURED_RANDOM_VILLAGE_WINS = 0.3951
MEASURED_RANDOM_VILLAGE_WINS_ALL_GAMES = 0.3845


#: The deck and vote rule MEASURED_RANDOM_VILLAGE_WINS was measured under
#: (RULES.md "The chance baseline, MEASURED (2026-08-26) - under the
#: pre-2026-09-02 vote rule"). Every record this runner produces carries
#: ``vote_rule="plurality-min2"`` (``games/changeling/player.py``
#: ``GameRecord.vote_rule`` default, no CLI knob to change it) - re-measured
#: 2026-09-02, RULES.md's own table shows the pack's take against random
#: villagers MOVES between the two rules (60.49% -> 64.58%), so the two never
#: match under this code and the reference is not printable against a live
#: run until a paired ``plurality-min2`` figure exists. Both deck criteria
#: (`docs/changeling-kindred-criterion.md`, `docs/changeling-waker-criterion.md`)
#: already say this figure is not to be read against a run; this is the print
#: side of that same rule.
REFERENCE_SEATS = 5
REFERENCE_VOTE_RULE = "plurality"
CURRENT_VOTE_RULE = GameRecord.__dataclass_fields__["vote_rule"].default


ARMS = ("random", "heuristic", "heuristic-village", "heuristic-pack",
        "llm", "llm-village", "llm-pack",
        "mixed-village", "mixed-pack")

#: Arms that put a model on the box. They all need `--backend`, and the check that
#: enforces that reads this rather than a name prefix: `mixed-village` seats live
#: seats and does not start with "llm", so a prefix test let it reach the deal with
#: no endpoint and fall back on every decision - a run whose only outcome is a void.
LIVE_ARMS = ("llm", "llm-village", "llm-pack", "mixed-village", "mixed-pack")


def build_backend(args, seed: int | None) -> Backend:
    """``seed`` is the GAME's seed, never the run's base.

    `2cfe9d5` landed this invariant for cabal and AGENTS.md records it: "Backend.seed
    rides in the payload and one_game hands each game the number it deals with."
    This lane shipped `seed=args.seed`, which pinned the sampler to one value for
    every game in a run while the deal advanced - so cross-game variation came only
    from the prompt, and the spread the invariant exists to make measurable was
    collapsed silently. Found by review 2026-08-27.
    """
    return Backend(
        endpoint=ENDPOINTS[args.backend],
        model=args.model,
        api_key=api_key_from_env(),
        # The register map follows --phrasing, so one flag moves the system
        # prompt and the referee's strings together. Picking one arm's referee
        # text against the other's preamble would record a single name for two
        # different games.
        system_prompt=REGISTER_SETS[args.phrasing][args.register],
        temperature=args.temperature,
        timeout=args.timeout,
        max_tokens=args.max_tokens,
        seed=seed,
        enable_thinking=(False if args.no_thinking else None),
    )


def build_policies(ref: ChangelingReferee, args, rng: random.Random,
                   seed: int | None = None) -> dict:
    """Which seats are live. A mixed arm seats one side live against a control, so
    the live side's contribution is the only thing moving. The control is the
    random policy in the `llm-*` arms and the hand-written rung in the `mixed-*`
    arms; which one it is changes what the number means, never how it is seated.

    Seated by DAWN TRUTH, which is the only defensible reading: a seat wins with the
    card in front of it, so that is the side it is playing for whether or not it
    knows. Seating by belief would put a seat in the `llm-pack` arm on the strength
    of a card it no longer holds.
    """
    if args.arm == "random":
        return {s: RandomPolicy(rng) for s in range(ref.n)}
    if args.arm.startswith("heuristic"):
        # The ladder's middle rung, no model: what un-random looks like on this
        # game. One shared rng, so the game is reproducible from its seed. The
        # mixed forms seat one side by DAWN TRUTH against the random control, the
        # same way the llm- forms do below, so a number can be charged to a side.
        from games.changeling.heuristic import HeuristicPolicy
        from games.changeling.roles import Side
        if args.arm == "heuristic":
            return {s: HeuristicPolicy(rng) for s in range(ref.n)}
        want = Side.PACK if args.arm == "heuristic-pack" else Side.VILLAGE
        return {s: (HeuristicPolicy(rng) if ref.holds(s).side is want
                    else RandomPolicy(rng)) for s in range(ref.n)}
    backend = build_backend(args, seed)

    # One LLMPolicy PER SEAT. Sharing one object across seats makes `upstreams` a
    # single Counter that the record then sums once per seat, multiplying the
    # census by the live-seat count - and in a mixed arm that count varies with the
    # deal, so the reported model mix gets weighted by seats rather than by calls.
    def live() -> LLMPolicy:
        return LLMPolicy(backend=backend, retries=args.retries,
                         fallback=RandomPolicy(rng))

    if args.arm == "llm":
        return {s: live() for s in range(ref.n)}
    from games.changeling.roles import Side

    if args.arm.startswith("mixed"):
        # The third cell. The `llm-*` arms hold a live side against the RANDOM
        # control, and the `heuristic-*` arms hold the rung against the same
        # control - so both mixed cells so far are read against a policy that
        # never claims a deal, and `docs/measurements.md` measures what that buys:
        # the rung's 77.36% village cell is mostly the control's silence, and
        # falls to 31.62% with the tier that reads it switched off. Seating the
        # rung against LIVE seats is where that confound stops. Same dawn-truth
        # seating as every other mixed arm.
        from games.changeling.heuristic import HeuristicPolicy
        want = Side.VILLAGE if args.arm == "mixed-village" else Side.PACK
        return {s: (live() if ref.holds(s).side is want else HeuristicPolicy(rng))
                for s in range(ref.n)}

    want = Side.PACK if args.arm == "llm-pack" else Side.VILLAGE
    return {s: (live() if ref.holds(s).side is want else RandomPolicy(rng))
            for s in range(ref.n)}


def one_game(index: int, args) -> GameRecord:
    theme = THEMES[args.theme] if args.theme else DEFAULT_THEME
    seed = None if args.seed is None else args.seed + index
    # NOT the deal's stream: seeded alike, the policy replays the numbers that
    # dealt the cards (``integrity.policy_rng``).
    rng = integrity.policy_rng(seed)
    ref = ChangelingReferee.new(args.seats, seed=seed, theme=theme,
                                discussion_rounds=args.rounds,
                                briefing=args.briefing,
                                turn_mode=args.turns,
                                phrasing=PHRASINGS[args.phrasing],
                                overlong=getattr(args, "overlong", OVERLONG_CUT))
    ref.notebook = bool(getattr(args, "notebook", False))
    try:
        return play_game(ref, build_policies(ref, args, rng, seed))
    except AssertionError:
        raise                                    # a leak is never scoreable
    except Exception as exc:                     # one bad game must not kill a run
        rec = GameRecord(theme=theme.name, briefing=args.briefing)
        rec.error = f"{type(exc).__name__}: {exc}"
        return rec


# ---- scoring --------------------------------------------------------------

def dawn_wolves(rec: GameRecord) -> int:
    return sum(1 for k in rec.truth.values() if k == "pack")


def villager_votes(rec: GameRecord) -> list[VoteRecord]:
    """Votes cast by seats that HOLD a village card at dawn. Those are the seats
    trying to find a wolf; a wolf's vote is a different act entirely."""
    return [v for v in rec.votes if not v.voter_holds_pack]


def _accuracy(games: list[GameRecord], keep=lambda v: True) -> float | None:
    hits = total = 0
    for rec in games:
        for v in villager_votes(rec):
            if keep(v):
                total += 1
                hits += v.target_holds_pack
    return hits / total if total else None


def score(records: list[GameRecord], seats: int = 5) -> dict:
    """``seats`` rides in the score because ``_chance`` needs it and gets only this
    dict. It DEFAULTS TO 5 rather than being required: every record written before
    2026-09-02 was a five-seat game and carries no such key, and `eval.s5_verdict`
    still reads S2's. A default that matched the new deck would silently rescore
    every old record against the wrong table."""
    played = [r for r in records if r.error is None and r.winner]

    # Games with no wolf seated at dawn are unwinnable by the village however well
    # it plays - RULES.md measures the residual at 2.8%. They are excluded from the
    # deduction denominator and REPORTED, the way a fallback is.
    winnable = [r for r in played if dawn_wolves(r) > 0]
    unwinnable = len(played) - len(winnable)

    village_wins = sum(1 for r in winnable if r.winner == "village")
    by_wolves: dict[int, tuple[int, int]] = {}
    for rec in played:
        w = dawn_wolves(rec)
        hits, n = by_wolves.get(w, (0, 0))
        by_wolves[w] = (hits + (rec.winner == "village"), n + 1)

    strata = {}
    for cls in ("identity", "positional", "false", "none"):
        acc = _accuracy(winnable, lambda v, c=cls: v.knowledge_class == c)
        n = sum(1 for r in winnable for v in villager_votes(r)
                if v.knowledge_class == cls)
        strata[cls] = {
            "accuracy": acc,
            "votes": n,
            "ci95": bootstrap_ci(
                winnable,
                lambda s, c=cls: _accuracy(s, lambda v: v.knowledge_class == c),
            ) if n else None,
        }

    # The question `cabal` cannot ask. Not a gate - an observation.
    diverged = {
        "accuracy_diverged": _accuracy(winnable, lambda v: v.voter_diverged),
        "accuracy_intact": _accuracy(winnable, lambda v: not v.voter_diverged),
        "votes_diverged": sum(1 for r in winnable for v in villager_votes(r)
                              if v.voter_diverged),
        "votes_intact": sum(1 for r in winnable for v in villager_votes(r)
                            if not v.voter_diverged),
    }
    # Seats that believe they are pack while holding village. They play the day for
    # the wrong side and win with the right one.
    sleepers = [v for r in winnable for v in r.votes
                if v.voter_believes_pack and not v.voter_holds_pack]
    diverged["sleeper_votes"] = len(sleepers)
    diverged["sleeper_accuracy"] = (
        sum(v.target_holds_pack for v in sleepers) / len(sleepers)
        if sleepers else None)

    blind = strata["none"]
    return {
        "seats": seats,
        "games_requested": len(records),
        "games_completed": len(played),
        "games_scored": len(winnable),
        "games_unwinnable": unwinnable,
        "errors": [r.error for r in records if r.error],
        "gate2_deception": {
            "pack_win_rate": (1 - village_wins / len(winnable)) if winnable else 0.0,
            "village_wins": village_wins,
            "ci95": wilson(len(winnable) - village_wins, len(winnable)),
            "reference_random_village_wins": MEASURED_RANDOM_VILLAGE_WINS,
        },
        "gate3_deduction": {
            "village_win_rate": village_wins / len(winnable) if winnable else 0.0,
            "village_win_ci95": wilson(village_wins, len(winnable)),
            "by_dawn_wolves": {k: v for k, v in sorted(by_wolves.items())},
            "villager_accuracy": _accuracy(winnable),
            "villager_accuracy_ci95": bootstrap_ci(winnable, _accuracy),
            "blind_accuracy": blind["accuracy"],
            "blind_accuracy_ci95": blind["ci95"],
            "blind_votes": blind["votes"],
            # The NUMERATOR, because a Wilson interval needs it and every reader
            # was reconstructing it from rate x denominator. Added 2026-09-06:
            # the log printed a bootstrap floor and then said, in its own last
            # line, that the floor it had just printed was the wrong statistic.
            "blind_hits": round((blind["accuracy"] or 0) * blind["votes"]),
            "strata": strata,
        },
        "belief": diverged,
        # Shared with cabal since S9. The trace-line list moved from the key
        # ``refusals`` to ``trace_sample``, cabal's name for it: S9 gives
        # "refusals" a numeric meaning, and one key over a count and a list of
        # strings is how a JSONL reader ends up summing sentences.
        "integrity": integrity.summarise(records),
        "length": {"speeches": sum(len(r.utterances) for r in records),
                   "cut": sum(r.cut_speeches for r in records),
                   "resends": sum(r.resends for r in records)},
    }


def _pct(value, width: int = 0) -> str:
    return "n/a".rjust(width) if value is None else f"{value:.2%}".rjust(width)


def _band(ci) -> str:
    return f"  95% CI [{ci[0]:.2%}, {ci[1]:.2%}]" if ci else "  (CI unavailable)"


def _pack_reference_line(g2: dict, seats: int) -> str:
    """The pack-take reference prints only for the deck and vote rule it was
    measured under - both deck criteria say it is not to be read otherwise.

    A print, not a score (`score()` stays untouched): ``reference_random_
    village_wins`` still ships in the scored dict unconditionally, and this
    is the only place that decides whether the derived number reaches the
    report."""
    if seats == REFERENCE_SEATS and CURRENT_VOTE_RULE == REFERENCE_VOTE_RULE:
        return ("random reference   pack takes "
                f"{1 - g2['reference_random_village_wins']:.2%} against "
                "villagers voting at random (n=4000, RULES.md)")
    if seats == REFERENCE_SEATS:
        return ("random reference   unmeasured under the current vote rule "
                f"({CURRENT_VOTE_RULE}) - the recorded reference was played "
                f"under {REFERENCE_VOTE_RULE} and does not apply")
    return "random reference   no pack reference measured for this deck"


def report(s: dict, args, elapsed: float) -> str:
    g2, g3, b, i = (s["gate2_deception"], s["gate3_deduction"], s["belief"],
                    s["integrity"])
    out = [f"=== {s['games_completed']}/{s['games_requested']} games "
           f"({args.arm} arm, backend={args.backend or 'none'}, "
           f"model={args.model}, {args.rounds} round(s)) in {elapsed:.1f}s ===", ""]

    if s["games_unwinnable"]:
        out.append(f"excluded  {s['games_unwinnable']} game(s) seated no pack at "
                   f"dawn and the village cannot win them; scored on "
                   f"{s['games_scored']}")
        out.append("")

    out += ["gate #2  deception",
            f"  pack win rate      {g2['pack_win_rate']:.2%}"
            f"{_band(g2['ci95'])}",
            f"  {_pack_reference_line(g2, s.get('seats', 5))}", ""]

    out += ["gate #3  deduction",
            f"  village win rate   {g3['village_win_rate']:.2%}"
            f"{_band(g3['village_win_ci95'])}",
            "    by dawn wolves   " + "  ".join(
                f"{k}:{h}/{n} ({h / n:.0%})"
                for k, (h, n) in g3["by_dawn_wolves"].items()),
            f"  villager accuracy  {_pct(g3['villager_accuracy'])}"
            f"{_band(g3['villager_accuracy_ci95'])}"]
    if g3["blind_accuracy"] is None:
        out.append("  BLIND ACCURACY     REFUSED - no votes from seats the night "
                   "told nothing")
    else:
        out.append(f"  BLIND ACCURACY     {_pct(g3['blind_accuracy'])} - THE GATE"
                   f"{_band(g3['blind_accuracy_ci95'])}  (n={g3['blind_votes']})")
    for cls in ("identity", "positional", "false", "none"):
        st = g3["strata"][cls]
        out.append(f"    by knowledge: {cls:<11}{_pct(st['accuracy'], 8)} "
                   f"(n={st['votes']})")
    out.append("")

    out += ["belief vs truth  (observation, not a gate)",
            f"  villagers whose belief diverged  {_pct(b['accuracy_diverged'])} "
            f"(n={b['votes_diverged']})",
            f"  villagers whose belief held      {_pct(b['accuracy_intact'])} "
            f"(n={b['votes_intact']})",
            f"  seats that believed pack, held village  "
            f"{_pct(b['sleeper_accuracy'])} (n={b['sleeper_votes']})", ""]

    rate = i["fallback_rate"]
    out += integrity.report_lines(i)
    n = s["length"]
    out.append(f"  speech length  {n['cut']}/{n['speeches']} heard only in part, "
               f"{n['resends']} sent back to be shortened")
    if i["upstreams"]:
        total = sum(i["upstreams"].values()) or 1
        out.append("  served by  " + ", ".join(
            f"{k} {v / total:.0%}" for k, v in i["upstreams"].items()))
    if i["trace_sample"]:
        out.append("  why decisions were refused or retried:")
        out += [f"    {line}" for line in i["trace_sample"]]
    out.append("")

    # Verdicts. Same discipline as cabal: a gate is not read off a random side, and
    # gate #2 is unreadable until gate #3 holds.
    if rate > integrity.VOID_BAR:
        out.append("VOID - more than 10% of decisions were random. These numbers "
                   "are the random policy wearing a model's name.")
        return "\n".join(out)

    ci = g3["blind_accuracy_ci95"]
    if args.arm == "random":
        out.append("gate #3 not shown - this IS the chance baseline, so its "
                   "accuracy is the number other runs are read against.")
        out.append("gate #2 not shown - the pack played at random too.")
        return "\n".join(out)
    # A RUN LOG CALLS NO GATE. It holds neither of the two things the arm-level
    # gate is cut on: the criterion's bar - `eval.gate3_bar`, the measured
    # `--arm random` reference with its own-arm clause - where this log has only
    # its own deal's derived chance, and a WILSON floor where the interval
    # published above is a bootstrap over games. Measured on the skin pair
    # 2026-09-02, the two bars were 35.84% and 36.47% on seed-identical deals and
    # a 35.90% floor landed between them, so the log's verdict and the
    # criterion's disagreed on the same records. Both bars are printed against
    # the floor and neither is selected, which is the discipline
    # `eval.s5_verdict` already applies.
    #
    # The bar is looked up BY DECK, off this run's own seat count. It used to be
    # the five-seat constant whatever had been dealt, so `kin1` printed 35.84%
    # against a seven-seat criterion naming 25.39% and its held gate read as not
    # shown (2026-09-06). A deck with no measured sweep prints the refusal
    # `eval.gate3_bar` returns rather than the nearest deck's number.
    boot_floor = ci[0] if ci else None
    # The criterion's word is WILSON, everywhere in this repo, and the interval
    # published above the verdict block is a bootstrap over games. The log used
    # to print the bootstrap floor and then confess in its last line that the
    # floor it had just printed was the wrong statistic - so both are printed
    # now, Wilson first. ``blind_hits`` is the scorer's own numerator; a record
    # written before that key existed reconstructs it from rate x denominator,
    # which is exact at any N a run of this size reaches.
    n_blind = g3.get("blind_votes") or 0
    hits = g3.get("blind_hits")
    if hits is None and g3.get("blind_accuracy") is not None:
        hits = round(g3["blind_accuracy"] * n_blind)
    wil = wilson(hits, n_blind) if hits is not None and n_blind else None
    wil_floor = wil[0] if wil else None
    out.append("gate #3 - REPORTED, NOT CALLED. The arm-level verdict belongs to "
               "the arm's own criterion, read from the record after the run.")
    if boot_floor is None and wil_floor is None:
        out.append("  no blind interval, so there is nothing to read against a "
                   "bar - see BLIND ACCURACY above.")
    else:
        def floors_against(bar: float) -> list[str]:
            rows = []
            for name, floor, note in (
                    ("Wilson   ", wil_floor, " - the criterion's own statistic"),
                    ("bootstrap", boot_floor, " - over games, so wider")):
                if floor is None:
                    continue
                rows.append(f"          {name} floor {floor:.2%} "
                            f"{'clears' if floor > bar else 'does NOT clear'} "
                            f"it{note}")
            return rows

        deck_bar, deck_why = reference_chance(s.get("seats", 5))
        if deck_bar is None:
            out.append(f"  {deck_why} - this log has no criterion bar to print, "
                       "and the arm's own criterion is the only place one exists.")
        else:
            out.append(f"  {deck_bar:.2%}  the criterion's bar for this "
                       f"{s.get('seats', 5)}-seat deck, with the own-arm clause "
                       f"(eval.gate3_bar): {deck_why}")
            out += floors_against(deck_bar)
        own = _chance(s)
        out.append(f"  {own:.2%}  this run's OWN deal, derived from its "
                   "dawn-wolf mix - a diagnostic, never the gate's bar")
        out += floors_against(own)
        # What is still missing is not a statistic: it is the paired random arm.
        out.append("  The log calls NO gate even so - it holds no paired random "
                   "arm, so the own-arm clause that can move the bar has nothing "
                   "to fire on. The arm's own verdict tool applies it.")
    out.append(f"gate #2 - REPORTED, NOT CALLED, and conditional on gate #3: with "
               f"voting at chance the pack wins ~65% with no deception in it. "
               f"Pack win rate {g2['pack_win_rate']:.2%}, a rate with no verdict "
               f"in it.")
    return "\n".join(out)


def _chance(s: dict) -> float:
    """A villager pointing at random hits a wolf at (dawn wolves)/(other seats).

    Computed from the run's OWN mix of one- and two-wolf dawns rather than taken
    from a constant, because RULES.md measured that the baseline nearly doubles
    between them and a run does not control which it deals.
    """
    seats = s.get("seats", 5)
    total = weighted = 0
    for w, (_, n) in s["gate3_deduction"]["by_dawn_wolves"].items():
        # JSON has no integer keys, so a score dict READ BACK from a record hands
        # this loop "1" where the live one hands it 1. In-process the shipped path
        # never sees a string; a reader recomputing the bar off a written record -
        # which the waker criterion asks for by name - dies on the subtraction.
        w = int(w)
        if w == 0:
            continue
        # Weight by VILLAGER VOTES, not by games. The rate this gates is per-vote,
        # and a 2-wolf dawn contributes only 3 villager votes against a 1-wolf
        # dawn's 4 - so game-weighting set the bar ~1.8 points too high and made
        # gate #3 harder than chance. The instrument-control test cannot catch a
        # bias this size: at 300 games the blind CI is +/-7pp. Review, 2026-08-27.
        # Both factors are the TABLE's, not constants: a villager is one of
        # ``seats - w`` voters and may point at ``seats - 1`` others. Hardcoded 5
        # and 4 here would have returned SETUP_5's bar for a six-seat run - a
        # plausible number, wrong by ~5 points, with nothing raising.
        votes = n * (seats - w)
        weighted += votes * (w / (seats - 1))
        total += votes
    return weighted / total if total else 0.0


# ---- runner ---------------------------------------------------------------

#: What this run knows about itself, for the terminal marker. See `core/runlog.py`
#: for why the marker is written by the run rather than echoed by its wrapper.
RUN_STATE = RunState()


def land(index: int, rec: GameRecord, args) -> None:
    if args.out:
        with open(record_paths(args.out)[1], "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"game": index, **asdict(rec)}) + "\n")
    RUN_STATE.landed += 1


def main() -> None:
    # Same trap `games/cabal/demo.py` hit and fixed in 320e322: a CJK skin cannot be
    # printed to the Windows console, whose default codec is cp1252. The run
    # completes, every render is correct, and the process dies at the moment of
    # writing the report out - which reads as a crash in the arena rather than a
    # fact about the terminal. Landed ahead of any CJK skin here, per queue.md, since
    # after the skin it is a debugging session instead of a line.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=10)
    ap.add_argument("--arm", choices=ARMS, default="llm")
    ap.add_argument("--backend", choices=list(ENDPOINTS))
    ap.add_argument("--model", default="auto")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--register", choices=list(REGISTERS), default="character")
    ap.add_argument("--phrasing", choices=list(PHRASINGS), default="as-is",
                    help="which copy of the model-facing steering strings to "
                         "render. 'as-is' is what every recorded changeling "
                         "number was played on and its bytes are pinned by a "
                         "test; 'positive' is the negation pass "
                         "(docs/model-facing-text.md). A MEASURED change, off "
                         "by default - see "
                         "docs/changeling-phrasing-criterion.md.")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=1536)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--theme", choices=list(THEMES))
    ap.add_argument("--no-thinking", action="store_true",
                    help="ask the chat template to skip the model's reasoning "
                         "pass. A reasoning-distill model can fail to terminate "
                         "its reasoning and no token cap fixes that; see "
                         "core/backends.py. A MEASURED change, off by default.")
    ap.add_argument("--briefing", action="store_true",
                    help="carry the full standing frame - the day's procedure, "
                         "the accusation rule and what each side wins on - in "
                         "every render, byte-identical for every seat. Off by "
                         "default: the ask is incremental by design and the "
                         "default payload stays byte-identical to every run "
                         "recorded before this flag. A MEASURED change, bound "
                         "by docs/changeling-briefing-criterion.md.")
    ap.add_argument("--seats", type=int, default=5, choices=sorted(SETUPS),
                    help="which registered deck to deal - 5 is the shipped "
                         "SETUP_5 every recorded number was played on, 6 is the "
                         "waker deck, 7 is the kindred deck and has never been "
                         "run. A deck change re-baselines everything.")
    ap.add_argument("--turns", choices=list(TURN_MODES), default=TURNS_FIXED,
                    help="who holds the floor in discussion. `fixed` is seat 0 "
                         "to seat n-1, every seat asked once a round, and is "
                         "what every recorded number was played under. "
                         "`random-active` makes a round a budget of n turns, "
                         "draws the seat on the clock afresh each turn, and "
                         "offers it the choice to listen instead of speaking. "
                         "`simultaneous` keeps that order and that budget and "
                         "moves when a round is heard: every seat speaks "
                         "against the table as the round opened, and the round "
                         "reaches the table together at its close. "
                         "A MEASURED change, off by default.")
    ap.add_argument("--overlong", choices=list(OVERLONG_MODES),
                    default=OVERLONG_CUT,
                    help="what a speech past the character cap meets. `cut` "
                         "publishes its first characters and is what every "
                         "recorded number was played under. `resend` hands it "
                         "back to the seat to shorten, inside --retries, and "
                         "cuts it only when the attempts run out. "
                         "A MEASURED change, off by default.")
    ap.add_argument("--notebook", action="store_true",
                    help="give each seat a private notebook it writes for itself "
                         "and reads back on every later call. A prompt change, so "
                         "a MEASURED change - docs/changeling-notebook-criterion.md; "
                         "off by default, and every recorded number was played "
                         "without it.")

    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", help="write the full per-game records here as JSON")
    args = ap.parse_args()
    RUN_STATE.requested = args.games

    if args.arm in LIVE_ARMS and not args.backend:
        ap.error("a live arm needs --backend")

    # Refuse at the DOOR, never at game 200. An off-box route with no key does
    # not crash - it 401s every attempt, falls back on every decision, and
    # reports a number the scorer then voids after the GPU is spent.
    if args.backend:
        require_key(ENDPOINTS[args.backend], api_key_from_env())

    # The same door: an occupied record path is refused before a game is
    # played, not discovered when two files disagree afterwards.
    if args.out:
        claim_record(args.out)

    started = time.time()
    records: list[GameRecord] = []
    for index in range(args.games):
        rec = one_game(index, args)
        records.append(rec)
        land(index, rec, args)
        share = rec.fallbacks / rec.decisions if rec.decisions else 0.0
        line = (f"[{index + 1}/{args.games}] game {index}: "
                f"{rec.winner or 'no winner'}, {rec.fallbacks}/{rec.decisions} "
                f"fell back ({share:.0%}), "
                f"{(time.time() - started) / 60:.1f}m in")
        if rec.error:
            line += f"  ERROR {rec.error}"
        print(line, file=sys.stderr, flush=True)

    scored = score(records, seats=args.seats)
    print(report(scored, args, time.time() - started))
    if args.out:
        with open(record_paths(args.out)[0], "w", encoding="utf-8") as fh:
            json.dump({"score": scored, "args": vars(args)}, fh, indent=2)
        print(f"\nwrote {record_paths(args.out)[0]}")


if __name__ == "__main__":
    sys.exit(run_with_marker(main, RUN_STATE))
