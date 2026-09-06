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
                            own_bar, reference_chance)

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
