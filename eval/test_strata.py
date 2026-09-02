"""The stratum census, and the one claim it exists to support.

Cheap on purpose - it resolves nights, so the whole file runs without a model and
in well under a second at these counts.
"""

import unittest

from eval import strata
from games.changeling.roles import SETUP_5


class TestCensus(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.c = strata.census(SETUP_5, nights=600, seed=11)

    def test_every_seat_night_lands_in_exactly_one_stratum_under_each_rule(self):
        self.assertEqual(sum(self.c["told"].values()), self.c["seats"])
        self.assertEqual(sum(self.c["dealt"].values()), self.c["seats"])

    def test_the_two_rules_move_seats_only_INTO_none(self):
        """One DIRECTION, and `false` is the fixed point.

        **Was ``..._only_between_identity_and_none``, and that claim died on
        2026-09-02**: S10 keyed the class on the reveal, and the source rules
        landed that day gave three cards a way to have no reveal at all. So the
        gap is no longer one cell to one cell - a declined switcher leaves
        `positional`. What still holds is that nothing moves the other way, and
        that the drinker cannot move at all: it MUST act, and is told nothing
        either way.
        """
        self.assertEqual(self.c["told"]["false"], self.c["dealt"]["false"])
        out_of = sum(self.c["dealt"][cls] - self.c["told"][cls]
                     for cls in ("identity", "positional"))
        for cls in ("identity", "positional"):
            self.assertGreaterEqual(self.c["dealt"][cls], self.c["told"][cls], cls)
        self.assertGreater(out_of, 0, "nothing was relabelled - the census is "
                                      "lying")
        self.assertEqual(self.c["told"]["none"] - self.c["dealt"]["none"], out_of)

    def test_the_move_is_exactly_the_seats_the_night_told_nothing(self):
        """Per class, so a miscount in one cell cannot be absorbed by another.

        The mechanism used to be one thing - a MEET card's reveal is conditional
        on another seat's deal - and is now two, since a declinable act can leave
        its own seat with no reveal. The identity below is over both.
        """
        for cls in ("identity", "positional"):
            self.assertEqual(self.c["dealt"][cls] - self.c["told"][cls],
                             self.c["told_nothing_by_class"][cls], cls)

    def test_the_MEET_mechanism_is_still_a_live_part_of_the_move(self):
        """The S10 finding itself, kept nameable after the move stopped being only
        this. A lone MEET seat that took the peek is NOT part of it - it was told
        something - so the two counters are reported apart."""
        self.assertGreater(self.c["meet_without_fellow"], 0)
        self.assertGreater(self.c["meet_lone_peeked"], 0,
                           "no lone wolf peeked - the census cannot see the "
                           "source rule at all")
        self.assertLess(self.c["meet_lone_peeked"], self.c["meet_without_fellow"],
                        "every lone wolf peeked - the decline never happened")
        met_nobody_and_declined = (self.c["meet_without_fellow"]
                                   - self.c["meet_lone_peeked"])
        self.assertLessEqual(met_nobody_and_declined,
                             self.c["told_nothing_by_class"]["identity"])

    def test_the_blind_stratum_grows_and_the_report_says_by_how_much(self):
        self.assertGreater(self.c["told_nothing_but_labelled"], 0)
        self.assertLessEqual(self.c["told_nothing_but_labelled"],
                             self.c["blind_villagers"])
        text = "\n".join(strata.report("SETUP_5", self.c))
        self.assertIn("MISLABELLED pre-S10", text)
        self.assertIn("TOLD (S10)", text)

    def test_the_census_is_seeded(self):
        """A number nobody can reproduce is not a measurement."""
        again = strata.census(SETUP_5, nights=600, seed=11)
        self.assertEqual(again["told"], self.c["told"])
        other = strata.census(SETUP_5, nights=600, seed=99)
        self.assertNotEqual(other["told"], self.c["told"])

    def test_main_runs(self):
        self.assertEqual(strata.main(["--nights", "50", "--deck", "SETUP_5"]), 0)


if __name__ == "__main__":
    unittest.main()
