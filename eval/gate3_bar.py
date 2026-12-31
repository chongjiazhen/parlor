"""The ONE bar the arm-level gate #3 is called against, and the clause that moves it.

There were two, and they disagreed. `eval.run_changeling._chance` derives a
per-vote chance from the RUN'S OWN mix of one- and two-wolf dawns; this module
carries the same estimator frozen off an `--arm random` sweep at n=4000. Both are
honest estimators of one quantity and neither is a mistake - the defect was that
the run log called the gate against the first while every frozen criterion names
the second, so the two answered differently on the same records.

Measured on the skin pair, 2026-09-02, which is why this file exists: both llm
arms and the control's first 200 games are seed-identical - 251 blind votes, dawn
mix 4/92/104 - so the ONLY reason the in-run log printed 36.47% and the tool
35.84% is that the control pooled 1000 games. `greek-named`'s Wilson floor is
35.90%, which HOLDS against the criterion's bar and is NOT SHOWN against the
log's, by 0.06 points. Nothing published moved: a pair figure is a difference on
identical deals, so the bar cancels out of it.

**The bar is this one**, because `docs/changeling-gate3-criterion.md` names it and
a criterion is not editable after launch: "the measured per-vote chance from
`--arm random`, n=4000", plus the clause below. A run's own deal is a diagnostic
beside it and never the thing the gate is cut on.

**And there is one per DECK, which is the second defect this module was cut out
of.** The value below was the five-seat sweep and nothing keyed it to a deck, so
`eval.run_changeling` printed it against whatever it had just run. Cost, 2026-09-06:
`kin1` played 200 games on the seven-seat `SETUP_7_KIN`, whose frozen criterion
names 25.39%, and its log printed "35.84% the criterion's bar ... does NOT clear
it" - a gate that HOLDS, read as not shown, against a deck it was never measured
on. Wolf density is what moves it (2/5, 2/6, 2/7), so no deck's bar is derivable
from another's and every one of them is a MEASUREMENT with a record behind it.

Each deck's criterion picks its own bar from two honest estimators and each says
it takes THE HIGHER, so the estimator that wins differs by deck and the table
records which: five seats is the measured per-vote accuracy, the waker deck is the
derived per-vote chance (30.14% over a measured 28.82%), the kindred deck is the
measured blind accuracy (25.39% over a derived 25.18%). A number here is the
criterion's, not this module's judgment, and moves only when that deck's sweep is
re-run against a criterion that is not yet frozen.

**A deck with no measured sweep gets NO bar** - `reference_chance` returns
``None``, and `own_bar` falls back to the run's own random arm or to nothing.
Returning the nearest deck's number is exactly the defect, and `seats` is a
REQUIRED argument for the same reason: a default is that defect waiting for the
next deck.

**`eval.s5_verdict.blind_chance` is NOT a candidate and must not be promoted** -
restricting the arithmetic to the blind stratum's own dawn-wolf mix is choosing
the statistic with the numbers in view, and `s5_verdict` already refuses it in
those words.

The value itself is `games/changeling/RULES.md` §The chance baseline. It is a
MEASUREMENT, so it moves only when that sweep is re-run: 35.95% when the gate #3
criterion was written 2026-08-28, re-measured to 35.84% on 2026-09-02. A criterion
frozen against either figure keeps the figure it froze against - `s5_verdict`
holds S2's 35.95% for that reason and does not import this.
"""

from __future__ import annotations

from core.stats import wilson

#: Per-vote villager chance under `plurality-min2`, `--arm random` n=4000
#: (`games/changeling/RULES.md` §The chance baseline, re-measured 2026-09-02).
#: Kept as a module constant because three tools import it by name; it is the
#: five-seat entry of `BARS` and `test_gate3_bar` pins the two together.
REFERENCE_CHANCE = 0.3584

#: The bar each registered deck's frozen criterion names, keyed by seats, with
#: the record it was measured on. The reason each entry reads the way it does is
#: in the docstring above - the estimator that wins is the criterion's call, not
#: this module's.
BARS: dict[int, tuple[float, str]] = {
    5: (REFERENCE_CHANCE,
        "measured per-vote accuracy, --arm random n=4000 under plurality-min2 "
        "(RULES.md, The chance baseline, re-measured 2026-09-02); the record "
        "is the sweep behind that table, not a records/*.json in this tree - "
        "the deck's later paired controls are eval/records/skin-*.json"),
    6: (0.3014,
        "derived per-vote chance from the arm's own dawn-wolf mix, the HIGHER of "
        "two against a measured blind 28.82% - eval/records/waker-chance.json, "
        "n=4000, docs/changeling-waker-criterion.md, The bar"),
    7: (0.2539,
        "measured blind accuracy over 5376 blind votes, the HIGHER of two "
        "against a derived 25.18% - eval/records/kin-chance.json, n=4000, "
        "docs/changeling-kindred-criterion.md, The bar"),
}

#: The own-arm clause, in the gate #3 criterion's own words: "the run must also
#: report its own random arm; if that arm disagrees with the reference by more
#: than a point, the run's own arm is the bar and this number is the thing that
#: was wrong." A point is a POINT, not a proportion of the rate.
OWN_ARM_TOLERANCE = 0.01

#: Binary floating point decides the boundary otherwise, and it decides it the
#: wrong way: `0.3584 + 0.01` differs from `0.3584` by 0.010000000000000009, so a
#: control exactly one point out was read as MORE than a point out and took the
#: bar off the criterion. No real control lands there - the point is that the
#: clause says "more than a point" and the code has to mean it.
_BOUNDARY_SLACK = 1e-9


def reference_chance(seats: int) -> tuple[float | None, str]:
    """This deck's measured bar, or a refusal saying there is none.

    The refusal is the point. A deck this table does not hold has never had an
    `--arm random` sweep, so nothing here is its chance baseline, and the
    nearest entry is a plausible number wrong by up to ten points.
    """
    if seats not in BARS:
        return None, (f"no measured reference for a {seats}-seat deck - no "
                      "--arm random sweep has been run on it")
    bar, why = BARS[seats]
    return bar, why


def own_bar(control_rate: float | None, *, seats: int) -> tuple[float | None, str]:
    """The criterion's own-arm clause, applied as written, with its reason.

    Returns the bar and the sentence saying why it is the bar - the sentence is
    not decoration. A tool that printed only the number would leave a reader
    unable to tell a reference bar from a substituted one, which is the same
    ambiguity between two chance figures that this module exists to end.

    ``seats`` is keyword-only and has no default: the caller states which deck it
    ran, or it does not get a bar.
    """
    reference, _ = reference_chance(seats)
    if reference is None:
        if control_rate is None:
            return None, (f"no reference bar for a {seats}-seat deck and no "
                          "control read - there is no bar")
        return control_rate, (f"no reference bar for a {seats}-seat deck - the "
                              f"run's own arm {control_rate:.2%} is the only bar")
    if control_rate is None:
        return reference, "no control read - reference bar stands"
    if abs(control_rate - reference) > OWN_ARM_TOLERANCE + _BOUNDARY_SLACK:
        return control_rate, (f"own arm {control_rate:.2%} is more than a point "
                              f"from {reference:.2%} - the own arm is the bar")
    return reference, (f"own arm {control_rate:.2%} agrees with "
                       f"{reference:.2%} - the reference is the bar")


def control_bar(hits: int, votes: int, *, seats: int) -> tuple[float | None, str]:
    """The own-arm clause for every criterion written after 2027-01-01.

    ``own_bar`` asks whether the control's POINT is more than a point out, which
    a 1000-game control (~1040 blind votes, +/-3 points) answers by coin flip
    when nothing has moved. This also asks whether the control can tell: its
    Wilson 95% interval must exclude the reference. The tolerance stays, so a
    huge control does not swap the bar over a gap nobody would act on.

    Takes counts, not a rate, because a rate cannot say what it resolves. A
    small control now leaves the reference standing rather than replacing it, so
    a criterion sizes its control for the shift it needs to catch.

    ``own_bar`` stays for the criteria frozen against it, and
    ``test_gate3_bar`` pins which tools those are.
    """
    reference, _ = reference_chance(seats)
    band = wilson(hits, votes)
    if reference is None or band is None:
        return own_bar(hits / votes if votes else None, seats=seats)
    rate = hits / votes
    read = f"own arm {rate:.2%} [{band[0]:.2%}, {band[1]:.2%}] on {votes} votes"
    if band[0] <= reference <= band[1]:
        return reference, (f"{read} does not separate from {reference:.2%} - "
                           "the reference is the bar")
    if abs(rate - reference) <= OWN_ARM_TOLERANCE + _BOUNDARY_SLACK:
        return reference, (f"{read} is within a point of {reference:.2%} - "
                           "the reference is the bar")
    return rate, (f"{read} excludes {reference:.2%} by more than a point - "
                  "the own arm is the bar")
