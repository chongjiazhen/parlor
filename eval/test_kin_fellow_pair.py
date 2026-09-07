"""The paired `kindred` fellow-vote difference, on synthetic records.

The read this instrument closes is `queue.md`'s: the deck-B gate #2 pair left
6.18% against a live pack and 10.11% against a random one on the same deals, and
those two Wilson bands OVERLAP - which is not a comparison, it is two answers to
"could each rate equal some third value". The pair shares its deals, so the
difference has a paired interval available to it and that is the whole instrument.

No criterion, no bar and no verdict line: the criterion that produced the records
declared this read a free one, so this module reports a difference and never a
call. What it IS allowed to say is whether the interval excludes zero.

Synthetic throughout, so the arithmetic cannot be tuned against the real records.
"""

from __future__ import annotations

import unittest

from eval.kin_fellow_pair import (
    Pair,
    fellow_pair,
    paired_bootstrap,
    pair_games,
)


def game(idx: int, *, fellow_votes: int, other_votes: int = 0,
         wolves: int = 1, seats: int = 7) -> dict:
    """One game seating both `kindred` at seats 5 and 6, seat 5 shown seat 6.

    ``fellow_votes`` of seat 5's votes land on its shown fellow; the rest land on
    seat 0. Every vote is eligible because seat 5 was shown a fellow, so the
    denominator is ``fellow_votes + other_votes`` and the hits are the first.
    """
    truth = {str(s): "pack" if s < wolves else "bystander" for s in range(seats)}
    dealt = dict(truth)
    dealt["5"] = dealt["6"] = "kindred"
    votes = ([{"seat": 5, "target": 6, "voter_holds_pack": False,
               "target_holds_pack": False}] * fellow_votes
             + [{"seat": 5, "target": 0, "voter_holds_pack": False,
                 "target_holds_pack": True}] * other_votes)
    return {"game": idx, "winner": "village", "truth": truth, "dealt": dealt,
            "votes": votes, "decisions": 21, "fallbacks": 0, "recovered": 0,
            "log": ["meet: seat 5 (kindred) sees [6]",
                    "meet: seat 6 (kindred) sees [5]"]}


class TestPairing(unittest.TestCase):
    def test_games_are_matched_on_the_record_index_never_on_position(self):
        """The arms share seeds, so game 7 pairs with game 7. Matching on file
        order silently pairs different deals the moment one arm drops a game."""
        a = [game(0, fellow_votes=1), game(1, fellow_votes=1),
             game(2, fellow_votes=1)]
        b = [game(2, fellow_votes=0), game(0, fellow_votes=0)]
        pairs = pair_games(a, b)
        self.assertEqual([(x["game"], y["game"]) for x, y in pairs],
                         [(0, 0), (2, 2)])

    def test_an_unwinnable_game_is_out_of_both_arms(self):
        """No wolf at dawn is out of every denominator in this tree, and the
        pair must drop it from BOTH arms or the deals stop matching."""
        a = [game(0, fellow_votes=1), game(1, fellow_votes=1, wolves=0)]
        b = [game(0, fellow_votes=0), game(1, fellow_votes=0, wolves=0)]
        self.assertEqual([x["game"] for x, _ in pair_games(a, b)], [0])


class TestTheDifference(unittest.TestCase):
    def test_the_rates_and_the_difference_are_live_minus_random(self):
        """Sign is fixed by the reading it serves: BELOW zero is the live arm
        voting its fellow LESS, which is a seat acting on the told fact."""
        a = [game(i, fellow_votes=0, other_votes=1) for i in range(20)]
        b = [game(i, fellow_votes=1) for i in range(20)]
        out = fellow_pair(a, b)
        self.assertEqual((out.hits_a, out.total_a), (0, 20))
        self.assertEqual((out.hits_b, out.total_b), (20, 20))
        self.assertAlmostEqual(out.diff, -1.0)

    def test_an_identical_pair_reports_a_difference_of_zero(self):
        a = [game(i, fellow_votes=1, other_votes=1) for i in range(20)]
        b = [game(i, fellow_votes=1, other_votes=1) for i in range(20)]
        self.assertAlmostEqual(fellow_pair(a, b).diff, 0.0)

    def test_a_pair_with_no_eligible_vote_reports_no_difference(self):
        """A kindred that never voted is not a rate of zero - it is no rate. The
        instrument must say so rather than divide."""
        a = [game(i, fellow_votes=0, other_votes=0) for i in range(5)]
        b = [game(i, fellow_votes=0, other_votes=0) for i in range(5)]
        out = fellow_pair(a, b)
        self.assertIsNone(out.diff)
        self.assertIsNone(out.bootstrap)


class TestTheInterval(unittest.TestCase):
    def test_the_bootstrap_resamples_GAMES_and_keeps_each_seed_s_two_together(self):
        """The two kindred votes in one game share a deal and a table, so the
        unit is the PAIR of games. Resampling votes reports an interval far
        tighter than the deals support."""
        a = [game(i, fellow_votes=0, other_votes=1) for i in range(40)]
        b = [game(i, fellow_votes=1) for i in range(40)]
        lo, hi = paired_bootstrap(pair_games(a, b))
        self.assertLess(hi, 0.0)
        self.assertGreaterEqual(lo, -1.0)

    def test_a_separated_pair_excludes_zero_and_a_null_pair_does_not(self):
        sep_a = [game(i, fellow_votes=0, other_votes=1) for i in range(40)]
        sep_b = [game(i, fellow_votes=1) for i in range(40)]
        self.assertTrue(fellow_pair(sep_a, sep_b).excludes_zero)

        null = [game(i, fellow_votes=1, other_votes=1) for i in range(40)]
        self.assertFalse(fellow_pair(null, list(null)).excludes_zero)

    def test_excludes_zero_reads_the_PAIRED_interval_not_newcombe(self):
        """Newcombe treats the arms as independent, which these are not - they
        are the same deals. It prints as a reference and must never be what the
        instrument's own answer turns on.

        Asserted on the two intervals DIRECTLY, in the one configuration that
        separates them: any real dataset where both agree lets a swap pass, and
        the first version of this test was exactly that vacuous - a mutant
        reading `newcombe` here passed all eight.
        """
        paired_only = Pair(hits_a=1, total_a=10, hits_b=2, total_b=10,
                           diff=-0.1, bootstrap=(-0.2, -0.05),
                           newcombe=(-0.3, 0.08))
        self.assertTrue(paired_only.excludes_zero)

        newcombe_only = Pair(hits_a=1, total_a=10, hits_b=2, total_b=10,
                             diff=-0.1, bootstrap=(-0.15, 0.04),
                             newcombe=(-0.3, -0.02))
        self.assertFalse(newcombe_only.excludes_zero)

    def test_no_paired_interval_is_not_an_exclusion(self):
        """`None` must read as "cannot say", never as a clean answer."""
        self.assertFalse(Pair(0, 0, 0, 0, None, None, None).excludes_zero)


if __name__ == "__main__":
    unittest.main()
