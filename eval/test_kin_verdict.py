"""``docs/changeling-kindred-criterion.md`` pinned so it cannot drift after the
arm landed.

Every case is written against a SYNTHETIC record, never `kin1` on disk, so a run
cannot change what any of them assert. Same discipline as
``eval/test_waker_verdict.py``, and the same reason: this file is what stops the
arithmetic being edited to agree with the result.
"""
from __future__ import annotations

import unittest
from unittest import mock

from eval import kin_verdict as verdict


def vote(hit: bool, cls: str = "none", wolf: bool = False,
         diverged: bool = False, seat: int = 0) -> dict:
    return {"seat": seat, "target": 1, "voter_holds_pack": wolf,
            "target_holds_pack": hit, "knowledge_class": cls,
            "voter_believes_pack": False, "voter_diverged": diverged}


def game(votes_: list[dict], *, seats: int = 7, kin_seated: bool = True,
         decisions: int = 21, fallbacks: int = 0, winner: str = "village",
         two_wolf: bool = False) -> dict:
    truth = {str(s): ("pack" if s == 0 or (two_wolf and s == 6) else "bystander")
             for s in range(seats)}
    dealt = dict(truth)
    if kin_seated:
        dealt["1"] = dealt["2"] = "kindred"
    return {"truth": truth, "dealt": dealt, "votes": votes_, "winner": winner,
            "decisions": decisions, "fallbacks": fallbacks, "recovered": 0}


def arm(n_games: int, hits: int, misses: int, **kw) -> list[dict]:
    pattern = [True] * hits + [False] * misses
    return [game([vote(h) for h in pattern[i::n_games]], **kw)
            for i in range(n_games)]


def summary_for(games: list[dict]) -> dict:
    blind = sum(1 for g in games for v in g["votes"]
                if v["knowledge_class"] == "none" and not v["voter_holds_pack"])
    return {"score": {"games_completed": len(games),
                      "gate3_deduction": {"blind_votes": blind}},
            "args": {"seats": 7, "seed": 14000, "temperature": 0.8, "rounds": 2,
                     "arm": "llm", "no_thinking": True}}


def run(games, control=None, path=verdict.CAMPAIGN, summary=None):
    summary = summary_for(games) if summary is None else summary

    def fake_load(p):
        if control is not None and p == "CTRL":
            return summary_for(control), control
        if p == "CTRL":
            raise FileNotFoundError(p)
        return summary, games

    with mock.patch.object(verdict, "load", fake_load):
        return verdict.report(path, "CTRL")


class TheBar(unittest.TestCase):
    def test_the_bar_is_the_MEASURED_figure_and_it_is_the_higher_of_two(self):
        """The role flip against the waker deck, and the reason this module is
        not that one parameterised: the waker criterion took the DERIVED figure
        as its higher, this one takes the MEASURED. A tool that assumed either
        would apply the wrong criterion to one of the two decks."""
        self.assertEqual(verdict.CRITERION_BAR, 0.2539)
        self.assertEqual(verdict.DERIVED_ARM_CHANCE, 0.2518)
        self.assertGreater(verdict.CRITERION_BAR, verdict.DERIVED_ARM_CHANCE)

    def test_the_own_arm_clause_reads_the_controls_MEASURED_blind_accuracy(self):
        """Like for like. The bar is a measured blind accuracy, so the own arm's
        measured blind accuracy is what can replace it - reading the control's
        DERIVED chance against a measured bar compares two different objects,
        and on `kin1` the two answer differently (25.65% agrees, 31.30% does
        not)."""
        control = arm(200, 82, 180)          # 31.30% measured blind
        lines, _ = run(arm(200, 108, 154), control=control)
        self.assertIn("THE BAR IS 31.30%", "\n".join(lines))

    def test_a_control_agreeing_within_a_point_leaves_the_criterions_bar(self):
        control = arm(200, 65, 195)          # 25.00%, inside the tolerance
        lines, _ = run(arm(200, 108, 154), control=control)
        self.assertIn("THE BAR IS 25.39%", "\n".join(lines))

    def test_an_ABSENT_control_is_reported_never_defaulted(self):
        lines, _ = run(arm(200, 108, 154))
        text = "\n".join(lines)
        self.assertIn("ABSENT", text)
        self.assertIn("THE BAR IS 25.39%", text)


class TheGate(unittest.TestCase):
    def test_a_blind_stratum_under_the_floor_is_REFUSED_not_failed(self):
        """149 votes, not "a low rate". An interval this wide spans everything
        and would read as a result."""
        lines, code = run(arm(200, 60, 89))
        self.assertIn("REFUSED", "\n".join(lines))
        self.assertEqual(code, 3)

    def test_both_floors_are_computed_and_both_must_clear(self):
        """The criterion says BOTH. Clustering the same votes into fewer games
        widens the bootstrap while leaving Wilson untouched, which is the only
        shape where the two disagree."""
        rows = [game([vote(True)] * 2 + [vote(False)] * 3) for _ in range(60)]
        rows += [game([]) for _ in range(140)]
        lines, _ = run(rows)
        text = "\n".join(lines)
        self.assertIn("Wilson", text)
        self.assertIn("bootstrap", text)

    def test_a_fallback_rate_over_the_ceiling_VOIDS_and_still_prints(self):
        """`AGENTS.md`: a refused record is still AUDITED. A tool that returned
        early would leave a published number with no instrument in the tree."""
        lines, code = run(arm(200, 108, 154, decisions=21, fallbacks=3))
        text = "\n".join(lines)
        self.assertIn("VOID", text)
        self.assertIn("blind villager accuracy", text)
        self.assertEqual(code, 2)

    def test_a_recovered_rate_over_the_warn_bar_FLAGS_and_does_not_void(self):
        rows = [game([vote(True)], decisions=10) for _ in range(200)]
        for g in rows:
            g["recovered"] = 4
        lines, code = run(rows)
        text = "\n".join(lines)
        self.assertIn("FLAGGED", text)
        self.assertNotIn("VOID:", text)


class TheInstrumentControl(unittest.TestCase):
    def test_a_six_seat_record_DISAGREES_rather_than_being_scored(self):
        lines, _ = run(arm(200, 108, 154, seats=6))
        self.assertIn("DISAGREES", "\n".join(lines))

    def test_a_deal_breaking_require_seated_kin_is_reported(self):
        """The deck's own constraint: both `kindred` seated or both in the
        centre, never one of each. A deal that splits them is a different deck
        and every number under it is off-criterion."""
        rows = arm(200, 108, 154)
        rows[0]["dealt"]["2"] = "bystander"      # one kindred seated, one not
        lines, _ = run(rows)
        text = "\n".join(lines)
        self.assertIn("require_seated_kin", text)
        self.assertIn("DISAGREES", text)

    def test_a_scorer_disagreement_stops_the_read_before_any_verdict(self):
        games = arm(200, 108, 154)
        bad = summary_for(games)
        bad["score"]["gate3_deduction"]["blind_votes"] = 999
        lines, code = run(games, summary=bad)
        text = "\n".join(lines)
        self.assertIn("DISAGREES", text)
        self.assertEqual(code, 1)
        self.assertNotIn("THE BAR IS", text)


class TheFreeReads(unittest.TestCase):
    def test_the_kindred_split_is_an_observation_with_no_bar(self):
        rows = arm(150, 80, 120) + arm(50, 20, 42, kin_seated=False)
        lines, _ = run(rows)
        text = "\n".join(lines)
        self.assertIn("kindred seated", text)
        self.assertIn("kindred in centre", text)
        self.assertIn("no bar", text)

    def test_the_kindred_seats_are_read_against_the_identity_stratum(self):
        """The like-for-like set. Against the whole table a seat that knows
        anything beats seats told nothing, which is close to tautological - the
        waker deck's read turned on exactly this distinction."""
        rows = [game([vote(True, "identity", seat=1),
                      vote(False, "identity", seat=3),
                      vote(True, "none", seat=4)]) for _ in range(200)]
        lines, _ = run(rows)
        text = "\n".join(lines)
        self.assertIn("kindred seat", text)
        self.assertIn("identity", text)

    def test_a_kindred_vote_is_never_counted_from_a_seat_that_holds_pack(self):
        """A swapped `kindred` who wakes village and holds pack at dawn casts a
        WOLF's vote, which is a different act. `villager_votes` drops it and
        this read must not put it back."""
        rows = [game([vote(True, "identity", wolf=True, seat=1),
                      vote(False, "none", seat=4)]) for _ in range(200)]
        lines, _ = run(rows)
        text = "\n".join(lines)
        self.assertRegex(text, r"kindred seat\s+n/a \(0 votes\)")
        self.assertRegex(text, r"every other villager\s+0\.00%")


class TheFellowVoteRead(unittest.TestCase):
    """The criterion's fourth free read. It is only meaningful against the
    control, so the shape of the report matters as much as the count."""

    @staticmethod
    def _met(voter: int, fellow: int, target: int) -> dict:
        g = game([vote(False, "identity", seat=voter)])
        g["votes"][0]["target"] = target
        g["log"] = [f"meet: seat {voter} (kindred) sees [{fellow}]"]
        return g

    def test_it_counts_only_a_vote_ON_the_fellow_that_was_shown(self):
        rows = [self._met(1, 2, 2) for _ in range(3)]
        rows += [self._met(1, 2, 5) for _ in range(7)]
        self.assertEqual(verdict.fellow_votes(rows), (3, 10))

    def test_a_seat_shown_no_fellow_is_not_in_the_denominator(self):
        """Both `kindred` in the centre: nobody was met, so there is no vote to
        price. Counting those would dilute the rate with games the read is not
        about."""
        rows = [game([vote(False, "identity", seat=1)]) for _ in range(10)]
        self.assertEqual(verdict.fellow_votes(rows), (0, 0))

    def test_the_read_prints_BOTH_rates_or_says_why_it_cannot(self):
        """A rate with no reference cannot tell 'acting on the told fact' from
        'acting on the name', which is the only thing this read is for."""
        lines, _ = run(arm(200, 108, 154))
        text = "\n".join(lines)
        self.assertIn("no control, so no reference rate", text)


if __name__ == "__main__":
    unittest.main()
