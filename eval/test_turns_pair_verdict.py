"""The turn-taking scorer - the settings pin, the shape of the read, and the one
absent key.

The arithmetic is `eval.skin_pair_verdict`'s, already tested there. What is new
here is the binding: a record scored as a live arm must SAY it was played that
way, or the scorer refuses - and a record with no `turns` key at all is read as
the shipped order, because the flag postdates the driver and S22's control may
have been played before it landed.

The other thing tested here is the SHAPE: three arms, two pairwise differences,
both against the fixed control. An arm-vs-arm comparison is not a thing this
module offers, and that is a pinned property rather than an omission.
"""

from __future__ import annotations

import unittest

from eval.turns_pair_verdict import (ARMS, CONTROL, EXPECTED, LIVE_ARMS, STEMS,
                                     settings_voids)
from games.changeling.referee import (TURNS_FIXED, TURNS_RANDOM_ACTIVE,
                                      TURNS_SIMULTANEOUS)


def args(**over) -> dict:
    base = {"arm": "llm", "rounds": 2, "theme": "folk", "seats": 5, "seed": 5000,
            "no_thinking": True, "temperature": 0.8,
            "model": "qwen36-35b-a3b-iq3", "turns": TURNS_FIXED}
    base.update(over)
    return base


class TestTheShapeOfTheRead(unittest.TestCase):
    """Two pairwise differences, both against the fixed control."""

    def test_there_are_three_arms(self):
        self.assertEqual(set(ARMS),
                         {"fixed", "random-active", "simultaneous"})

    def test_the_control_is_the_shipped_order(self):
        self.assertEqual(CONTROL, "fixed")

    def test_every_live_arm_is_read_against_the_control_and_not_each_other(self):
        self.assertEqual(set(LIVE_ARMS), set(ARMS) - {CONTROL})
        self.assertNotIn(CONTROL, LIVE_ARMS)

    def test_each_arm_has_its_own_record_stem(self):
        self.assertEqual(len(set(STEMS.values())), len(ARMS))


class TestSettingsPin(unittest.TestCase):
    def test_each_live_arm_differs_from_the_control_in_turns_and_nothing_else(self):
        control = EXPECTED[CONTROL]
        for name in LIVE_ARMS:
            arm = EXPECTED[name]
            moved = {k for k in control if control[k] != arm[k]}
            self.assertEqual(moved, {"turns"}, name)

    def test_arm_one_is_s22s_record_reused_not_a_new_one(self):
        self.assertEqual(STEMS["fixed"], "cl-rounds2")

    def test_a_matching_record_raises_no_void(self):
        self.assertEqual(settings_voids("fixed", args()), [])
        self.assertEqual(
            settings_voids("random-active", args(turns=TURNS_RANDOM_ACTIVE)), [])
        self.assertEqual(
            settings_voids("simultaneous", args(turns=TURNS_SIMULTANEOUS)), [])

    def test_the_random_active_arm_played_under_fixed_order_is_voided(self):
        voids = settings_voids("random-active", args())
        self.assertTrue(any("turns" in v for v in voids))

    def test_the_simultaneous_arm_played_under_fixed_order_is_voided(self):
        voids = settings_voids("simultaneous", args())
        self.assertTrue(any("turns" in v for v in voids))

    def test_the_two_live_arms_are_not_interchangeable(self):
        """A simultaneous record filed as the random-active arm is voided, and
        the reverse too. Both stems land in one directory."""
        self.assertTrue(any("turns" in v for v in settings_voids(
            "random-active", args(turns=TURNS_SIMULTANEOUS))))
        self.assertTrue(any("turns" in v for v in settings_voids(
            "simultaneous", args(turns=TURNS_RANDOM_ACTIVE))))

    def test_a_rounds_drift_is_voided(self):
        self.assertTrue(any("rounds" in v
                            for v in settings_voids("fixed", args(rounds=3))))

    def test_a_seed_drift_is_voided(self):
        self.assertTrue(any("seed" in v
                            for v in settings_voids("fixed", args(seed=4000))))


class TestTheAbsentTurnsKey(unittest.TestCase):
    """The one back-compatible default, and the half of it that must still bite."""

    def test_a_record_predating_the_flag_reads_as_fixed(self):
        pre = args()
        pre.pop("turns")
        self.assertEqual(settings_voids("fixed", pre), [])

    def test_a_live_arm_with_no_turns_key_is_still_voided(self):
        """Absence there means the run never went through the flag at all."""
        for name in LIVE_ARMS:
            pre = args()
            pre.pop("turns")
            self.assertTrue(any("turns" in v for v in settings_voids(name, pre)),
                            name)


if __name__ == "__main__":
    unittest.main()
