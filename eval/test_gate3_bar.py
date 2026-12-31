"""One bar, and a test that keeps it one.

The defect this module was cut out of was not a wrong number - both estimators
were honest - it was TWO of them, in two files, answering differently on the same
records. So the interesting test here is not the arithmetic of the clause, which
`eval/test_skin_pair_verdict.py` already pins through the tool that applies it.
It is that a second definition cannot quietly appear.
"""

from __future__ import annotations

import pathlib
import re
import unittest

from eval.gate3_bar import (BARS, OWN_ARM_TOLERANCE, REFERENCE_CHANCE,
                            control_bar, own_bar, reference_chance)

EVAL = pathlib.Path(__file__).resolve().parent


class TestTheClauseIsAppliedAsWritten(unittest.TestCase):

    def test_no_control_read_leaves_the_reference_standing(self):
        bar, note = own_bar(None, seats=5)
        self.assertEqual(bar, REFERENCE_CHANCE)
        self.assertIn("reference bar stands", note)

    def test_exactly_the_tolerance_is_AGREEMENT_not_disagreement(self):
        """The criterion says "more than a point", so a point itself is inside.
        The boundary is where a rewritten clause would land first."""
        bar, note = own_bar(REFERENCE_CHANCE + OWN_ARM_TOLERANCE, seats=5)
        self.assertEqual(bar, REFERENCE_CHANCE)
        self.assertIn("agrees", note)

    def test_a_hair_past_the_tolerance_makes_the_own_arm_the_bar(self):
        control = REFERENCE_CHANCE + OWN_ARM_TOLERANCE + 1e-9
        bar, note = own_bar(control, seats=5)
        self.assertEqual(bar, control)
        self.assertIn("own arm is the bar", note)

    def test_the_clause_is_symmetric_a_control_BELOW_the_reference_also_binds(self):
        """Written with `abs`, and a one-sided rewrite reads plausible: a control
        that lands LOW makes the gate easier, which is the direction a reader is
        least likely to challenge."""
        control = REFERENCE_CHANCE - 0.02
        self.assertEqual(own_bar(control, seats=5)[0], control)


class TestTheBarIsPerDeck(unittest.TestCase):
    """The defect that cut this class: `kin1` ran 200 games on the seven-seat
    kindred deck and its log printed SETUP_5's 35.84% as "the criterion's bar",
    against a criterion that names 25.39%. The gate HELD and read as not shown.
    A per-deck table is the fix; a per-run argument would have let the next
    launcher pass the wrong one."""

    def test_each_registered_deck_has_the_bar_its_own_criterion_names(self):
        self.assertEqual(reference_chance(5)[0], 0.3584)
        self.assertEqual(reference_chance(6)[0], 0.3014)
        self.assertEqual(reference_chance(7)[0], 0.2539)

    def test_the_five_seat_entry_IS_the_legacy_constant(self):
        """`REFERENCE_CHANCE` stays importable because three tools read it, and
        it must not drift from the table it now lives in."""
        self.assertEqual(reference_chance(5)[0], REFERENCE_CHANCE)

    def test_every_bar_carries_the_sweep_that_measured_it(self):
        """A bare number cannot be checked against a record. Each entry names
        the record its criterion was frozen against."""
        for seats, (_, why) in BARS.items():
            self.assertRegex(why, r"\.json", f"{seats}-seat bar names no record")

    def test_an_unregistered_deck_REFUSES_rather_than_returning_SETUP_5s(self):
        """The whole defect in one call. A deck with no measured sweep has no
        reference bar, and returning the nearest one is how 35.84% reached a
        seven-seat log."""
        value, why = reference_chance(9)
        self.assertIsNone(value)
        self.assertIn("no measured reference", why)

    def test_seats_is_REQUIRED_so_a_caller_must_state_its_deck(self):
        """A default would restore the bug the moment deck four exists."""
        with self.assertRaises(TypeError):
            own_bar(0.3)

    def test_the_own_arm_clause_is_applied_against_the_DECK_s_bar(self):
        """`kin1`'s own numbers. Its random arm read 31.30% against a 25.39%
        bar - 5.9 points out, so the own arm binds. Called against SETUP_5's
        35.84% the same control is 4.5 points out and ALSO binds, which is why
        the defect could not be caught by watching the clause fire."""
        bar, note = own_bar(0.3130, seats=7)
        self.assertAlmostEqual(bar, 0.3130)
        self.assertIn("25.39%", note)
        self.assertNotIn("35.84%", note)

    def test_a_control_that_agrees_with_ITS_deck_keeps_that_deck_s_bar(self):
        bar, note = own_bar(0.2560, seats=7)
        self.assertEqual(bar, 0.2539)
        self.assertIn("agrees", note)

    def test_an_unregistered_deck_with_a_control_makes_the_control_the_bar(self):
        """Refusing outright would throw away the one honest number such a run
        does hold - its own random arm, on its own deals."""
        bar, note = own_bar(0.4, seats=9)
        self.assertEqual(bar, 0.4)
        self.assertIn("is the only bar", note)

    def test_an_unregistered_deck_with_no_control_has_NO_bar_at_all(self):
        bar, note = own_bar(None, seats=9)
        self.assertIsNone(bar)
        self.assertIn("no bar", note)


class TestACountedControlMovesTheBarOnlyWhenItCanTell(unittest.TestCase):
    """`own_bar` compares a point estimate to a 1-point tolerance, and a
    1000-game control is good to about 3. `cl-base2` was published HOLDS on one
    such firing."""

    def test_a_control_whose_interval_holds_the_reference_leaves_it(self):
        """`cl-base2`'s published control and its decoupled re-run: 1.6 points
        under and 1.4 over. Both fire the old clause; neither can tell."""
        for hits in (355, 387):
            self.assertNotEqual(own_bar(hits / 1038, seats=5)[0], REFERENCE_CHANCE)
            bar, note = control_bar(hits, 1038, seats=5)
            self.assertEqual(bar, REFERENCE_CHANCE)
            self.assertIn("the reference is the bar", note)

    def test_a_control_whose_interval_excludes_the_reference_is_the_bar(self):
        """`kin1`: 82/262 = 31.30%, Wilson [25.99%, 37.15%], against 25.39%."""
        bar, note = control_bar(82, 262, seats=7)
        self.assertAlmostEqual(bar, 82 / 262)
        self.assertIn("own arm is the bar", note)

    def test_it_binds_on_the_LOW_side_too(self):
        bar, _ = control_bar(300, 1000, seats=5)
        self.assertEqual(bar, 0.3)

    def test_a_resolved_gap_inside_the_tolerance_is_still_agreement(self):
        """36.5% on 100000 votes excludes 35.84% and is 0.66 points out."""
        self.assertEqual(control_bar(36500, 100000, seats=5)[0], REFERENCE_CHANCE)

    def test_no_votes_is_no_control(self):
        self.assertEqual(control_bar(0, 0, seats=5)[0], REFERENCE_CHANCE)
        self.assertIsNone(control_bar(0, 0, seats=9)[0])

    def test_an_unregistered_deck_still_has_only_its_own_arm(self):
        self.assertEqual(control_bar(40, 100, seats=9)[0], 0.4)

    def test_only_the_tools_of_FROZEN_criteria_read_the_point_estimate(self):
        """A frozen criterion keeps the clause it froze with. A new verdict tool
        that lands here must call `control_bar`, not join the list."""
        callers = {path.name for path in EVAL.glob("*.py")
                   if not path.name.startswith("test_")
                   and re.search(r"(?<!def )\bown_bar\(|\bOWN_ARM_TOLERANCE = ",
                                 path.read_text(encoding="utf-8"))}
        self.assertEqual(callers - {"gate3_bar.py"}, {
            "base2_verdict.py", "briefing_pair_verdict.py", "kin_verdict.py",
            "notebook_pair_verdict.py", "phrasing_pair_verdict.py",
            "rounds_pair_verdict.py", "skin_pair_verdict.py",
            "turns_pair_verdict.py", "waker_verdict.py"})


class TestThereIsExactlyOneOfIt(unittest.TestCase):
    """The guarantee, held by a scan rather than by prose. `eval.s5_verdict`'s
    0.3595 and `eval.waker_verdict`'s 0.3014 are different bars - S2's frozen
    criterion and the waker deck's - and are not what this looks for."""

    def test_the_reference_value_is_defined_in_exactly_one_file(self):
        literal = re.compile(r"=\s*0\.3584\b")
        defining = sorted(path.name for path in EVAL.glob("*.py")
                          if not path.name.startswith("test_")
                          and literal.search(path.read_text(encoding="utf-8")))
        self.assertEqual(defining, ["gate3_bar.py"])

    def test_no_second_own_bar_function_is_defined_anywhere_in_eval(self):
        defining = sorted(path.name for path in EVAL.glob("*.py")
                          if not path.name.startswith("test_")
                          and "def own_bar(" in path.read_text(encoding="utf-8"))
        self.assertEqual(defining, ["gate3_bar.py"])


if __name__ == "__main__":
    unittest.main()
