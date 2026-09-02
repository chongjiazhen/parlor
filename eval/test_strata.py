"""The stratum census, and the one claim it exists to support.

Cheap on purpose - it resolves nights, so the whole file runs without a model and
in well under a second at these counts.
"""

import random
import unittest

from eval import strata
from games.changeling.night import PASS, random_chooser
from games.changeling.roles import SETUP_5


def declining(rng: random.Random):
    """A chooser that declines every act it may - the night the control never
    plays, so the tests can see the machinery the source rules added."""
    base = random_chooser(rng)

    def choose(seat, act, options):
        return PASS if PASS in options else base(seat, act, options)
    return choose


class TestCensus(unittest.TestCase):
    """``c`` is the census under the CONTROL, which never declines (the merge
    condition for the source rules, 2026-09-02); ``d`` is the same nights under a
    chooser that always does. On `SETUP_5` the only seat the night can tell
    nothing is one that declined, so under the control the two rules agree on
    every seat, and the S10 move is visible only under ``d``.
    """

    @classmethod
    def setUpClass(cls):
        cls.c = strata.census(SETUP_5, nights=600, seed=11)
        cls.d = strata.census(SETUP_5, nights=600, seed=11,
                              choose=declining(random.Random(11)))

    def test_every_seat_night_lands_in_exactly_one_stratum_under_each_rule(self):
        for c in (self.c, self.d):
            self.assertEqual(sum(c["told"].values()), c["seats"])
            self.assertEqual(sum(c["dealt"].values()), c["seats"])

    def test_under_the_control_the_two_rules_agree_on_every_seat(self):
        """The control never declines and a lone wolf always peeks, so nothing
        on `SETUP_5` is told nothing. The whole S10 gap is a property of a chooser
        that declines, and a random-arm bar carries none of it."""
        self.assertEqual(self.c["told"], self.c["dealt"])
        self.assertEqual(self.c["told_nothing_but_labelled"], 0)
        for cls in ("identity", "positional"):
            self.assertEqual(self.c["told_nothing_by_class"][cls], 0, cls)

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
        d = self.d
        self.assertEqual(d["told"]["false"], d["dealt"]["false"])
        out_of = sum(d["dealt"][cls] - d["told"][cls]
                     for cls in ("identity", "positional"))
        for cls in ("identity", "positional"):
            self.assertGreaterEqual(d["dealt"][cls], d["told"][cls], cls)
        self.assertGreater(out_of, 0, "nothing was relabelled - the census is "
                                      "lying")
        self.assertEqual(d["told"]["none"] - d["dealt"]["none"], out_of)

    def test_the_move_is_exactly_the_seats_the_night_told_nothing(self):
        """Per class, so a miscount in one cell cannot be absorbed by another.

        The mechanism used to be one thing - a MEET card's reveal is conditional
        on another seat's deal - and is now two, since a declinable act can leave
        its own seat with no reveal. The identity below is over both.
        """
        for c in (self.c, self.d):
            for cls in ("identity", "positional"):
                self.assertEqual(c["dealt"][cls] - c["told"][cls],
                                 c["told_nothing_by_class"][cls], cls)

    def test_the_MEET_mechanism_is_still_a_live_part_of_the_move(self):
        """The S10 finding itself, kept nameable after the move stopped being only
        this. A lone MEET seat that took the peek is NOT part of it - it was told
        something - so the two counters are reported apart. Under the control
        every lone wolf peeks; under a decliner none does."""
        c, d = self.c, self.d
        self.assertGreater(c["meet_without_fellow"], 0)
        self.assertEqual(c["meet_lone_peeked"], c["meet_without_fellow"],
                         "a lone wolf declined under the control")
        self.assertGreater(d["meet_without_fellow"], 0)
        self.assertEqual(d["meet_lone_peeked"], 0)
        self.assertLessEqual(d["meet_without_fellow"],
                             d["told_nothing_by_class"]["identity"])

    def test_the_blind_stratum_grows_and_the_report_says_by_how_much(self):
        self.assertGreater(self.d["told_nothing_but_labelled"], 0)
        self.assertLessEqual(self.d["told_nothing_but_labelled"],
                             self.d["blind_villagers"])
        for c in (self.c, self.d):
            text = "\n".join(strata.report("SETUP_5", c))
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
