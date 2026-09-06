"""The deck-B gate #2 pair scorer, on synthetic records.

`docs/changeling-kin-gate2-criterion.md` pinned before its arm exists, which is
the point: the arithmetic cannot be edited to agree with a result that has not
landed yet. The unit is a GAME - did the pack win? - and the pair is the same
seeds played with the pack live against the pack played at random, both against
the same live village.

Each void, the pairing check and both pre-registered contrasts are guarded here,
because a scorer that forgot one would still print a number.
"""

from __future__ import annotations

import unittest

from eval.kin_gate2_verdict import (
    ARMS,
    EXPECTED,
    S5_PAIR,
    Arm,
    cross_deck,
    kin_split_rates,
    settings_voids,
    verdict,
)


def game(idx: int, pack_won: bool, wolves: int = 1, seats: int = 7,
         kin_seated: bool = True) -> dict:
    truth = {str(s): "pack" if s < wolves else "bystander" for s in range(seats)}
    dealt = dict(truth)
    if kin_seated:
        dealt["5"] = dealt["6"] = "kindred"
    return {"game": idx, "winner": "pack" if pack_won else "village",
            "truth": truth, "dealt": dealt, "votes": [], "decisions": 21,
            "fallbacks": 0, "recovered": 0, "log": []}


def arm(name, games, fallback_rate=0.0):
    return Arm(name=name, games=games, fallback_rate=fallback_rate)


class TestSettingsPin(unittest.TestCase):
    def test_the_arms_differ_in_arm_and_nothing_else(self):
        a, b = (EXPECTED[n] for n in ARMS)
        self.assertEqual({k for k in a if a[k] != b[k]}, {"arm"})

    def test_the_pin_is_DECK_B_s_and_not_the_five_seat_pair_s(self):
        """The whole reason this module is not `eval.gate2_pair_verdict`: that
        one pins seats 5, seed 5000 and theme folk, and would VOID every record
        this criterion produces - or worse, be edited to accept them."""
        for name in ARMS:
            self.assertEqual(EXPECTED[name]["seats"], 7)
            self.assertEqual(EXPECTED[name]["seed"], 14000)

    def test_theme_None_is_PINNED_not_merely_absent(self):
        """`kin1` carries `theme: null` where the S5 pair ran `folk`. A pin that
        left theme out would accept a themed arm and read it as paired."""
        self.assertIn("theme", EXPECTED[ARMS[0]])
        self.assertIsNone(EXPECTED[ARMS[0]]["theme"])
        args = {**EXPECTED[ARMS[1]], "theme": "folk"}
        self.assertTrue(any("theme" in v for v in settings_voids(ARMS[1], args)))

    def test_a_drift_is_named(self):
        args = {**EXPECTED[ARMS[1]], "rounds": 3}
        self.assertTrue(any("rounds" in v for v in settings_voids(ARMS[1], args)))


class TestVerdict(unittest.TestCase):
    def test_a_clear_gap_informs_signed_live_minus_control(self):
        live = arm("llm", [game(i, i % 10 < 8) for i in range(200)])
        ctrl = arm("village", [game(i, i % 10 < 4) for i in range(200)])
        v = verdict(live, ctrl)
        self.assertEqual(v.call, "INFORMS")
        self.assertGreater(v.newcombe[0], 0.0)

    def test_the_expected_direction_is_NEGATIVE_and_still_informs(self):
        """The criterion pre-commits the reading in both directions, and the
        effect it expects is near -17.9. A scorer that only handled a positive
        gap would read the expected result as an error."""
        live = arm("llm", [game(i, i % 10 < 4) for i in range(200)])
        ctrl = arm("village", [game(i, i % 10 < 8) for i in range(200)])
        v = verdict(live, ctrl)
        self.assertEqual(v.call, "INFORMS")
        self.assertLess(v.diff, 0.0)

    def test_no_gap_is_not_shown(self):
        live = arm("llm", [game(i, i % 2 == 0) for i in range(200)])
        ctrl = arm("village", [game(i, i % 2 == 1) for i in range(200)])
        self.assertEqual(verdict(live, ctrl).call, "NOT SHOWN")

    def test_fallback_over_the_bar_voids(self):
        live = arm("llm", [game(i, i % 10 < 8) for i in range(200)],
                   fallback_rate=0.2)
        ctrl = arm("village", [game(i, i % 10 < 4) for i in range(200)])
        self.assertEqual(verdict(live, ctrl).call, "VOID")

    def test_a_short_arm_refuses(self):
        live = arm("llm", [game(i, i % 10 < 8) for i in range(200)])
        ctrl = arm("village", [game(i, i % 10 < 4) for i in range(120)])
        self.assertEqual(verdict(live, ctrl).call, "REFUSED")


class TestTheCrossDeckContrast(unittest.TestCase):
    """Pre-registered with no bar, and with a half-width big enough that most
    real differences will not clear it. Reporting it without that number is how
    a diagnostic becomes a claim."""

    def test_it_reads_deck_B_against_the_frozen_S5_figure(self):
        self.assertAlmostEqual(S5_PAIR.diff, -0.1786)

    def test_a_deck_B_difference_equal_to_S5s_is_NOT_READABLE(self):
        out = cross_deck(S5_PAIR.diff, (-0.2710, -0.0815))
        self.assertIn("NOT READABLE", out.call)

    def test_a_difference_far_outside_the_half_width_reads(self):
        out = cross_deck(0.30, (0.20, 0.40))
        self.assertNotIn("NOT READABLE", out.call)

    def test_the_confound_is_NAMED_in_the_output_every_time(self):
        """Deck B differs from SETUP_5 in table size AND in the card. A contrast
        that printed a number without saying so invites exactly the sentence the
        criterion forbids."""
        for diff, ci in ((S5_PAIR.diff, (-0.2710, -0.0815)), (0.30, (0.20, 0.40))):
            self.assertIn("confound", " ".join(cross_deck(diff, ci).lines).lower())

    def test_a_missing_interval_refuses_rather_than_guessing_an_SE(self):
        out = cross_deck(-0.2, None)
        self.assertIn("NOT READABLE", out.call)


class TestTheKindredSplitCell(unittest.TestCase):
    def test_both_cells_are_counted_off_the_DEALT_cards(self):
        games = ([game(i, True) for i in range(30)]
                 + [game(30 + i, False, kin_seated=False) for i in range(10)])
        seated, centre = kin_split_rates(games)
        self.assertEqual(seated, (30, 30))
        self.assertEqual(centre, (0, 10))

    def test_the_cell_is_NOT_READABLE_at_the_N_the_criterion_priced(self):
        """~25 scored games an arm. The criterion pre-registered this as not
        readable, so the scorer says so rather than printing a bare rate a
        reader would compare."""
        live = arm("llm", [game(i, i % 10 < 8) for i in range(200)])
        ctrl = arm("village", [game(i, i % 10 < 4) for i in range(200)])
        text = " ".join(verdict(live, ctrl).split_lines)
        self.assertIn("NOT READABLE", text)


if __name__ == "__main__":
    unittest.main()
