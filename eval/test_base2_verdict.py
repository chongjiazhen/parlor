"""The post-merge two-round control's scorer - the settings pin and the voids.

The arithmetic is `eval.skin_pair_verdict`'s, already tested there. What this
control adds is a pin with NO moved variable: every measured flag on the driver
must read as off, because the record's whole job is to be the control every
later successor criterion names, and a control played with one flag on is a
second variable in every pair built on it.
"""

from __future__ import annotations

import unittest

from eval.base2_verdict import (
    EXPECTED,
    MEASURED_FLAGS,
    MIN_BLIND,
    call,
    settings_voids,
)


def args(**over) -> dict:
    base = {"arm": "llm", "rounds": 2, "theme": "folk", "seats": 5, "seed": 5000,
            "no_thinking": True, "temperature": 0.8, "model": "qwen36-35b-a3b-iq3",
            "register": "character", "phrasing": "as-is", "retries": 2,
            "max_tokens": 1536, "timeout": 240.0, "briefing": False,
            "turns": "fixed", "notebook": False, "games": 200}
    base.update(over)
    return base


class TestSettingsPin(unittest.TestCase):
    def test_every_measured_flag_is_pinned_off(self):
        for flag, off in MEASURED_FLAGS.items():
            self.assertIn(flag, EXPECTED)
            self.assertEqual(EXPECTED[flag], off)

    def test_the_criterion_settings_match(self):
        self.assertEqual(settings_voids(args()), [])

    def test_a_measured_flag_left_on_is_voided(self):
        for flag, on in (("notebook", True), ("briefing", True),
                         ("turns", "simultaneous"), ("phrasing", "positive")):
            voids = settings_voids(args(**{flag: on}))
            self.assertTrue(any(flag in v for v in voids), flag)

    def test_a_record_that_predates_a_flag_is_voided_not_excused(self):
        # A pre-merge record has no `turns` key. That absence is exactly the
        # thing this control exists to replace, so it is a void, not "off".
        a = args()
        del a["turns"]
        self.assertTrue(any("turns" in v for v in settings_voids(a)))

    def test_a_rounds_or_seed_drift_is_voided(self):
        self.assertTrue(any("rounds" in v for v in settings_voids(args(rounds=3))))
        self.assertTrue(any("seed" in v for v in settings_voids(args(seed=5001))))


class TestCall(unittest.TestCase):
    def test_a_clean_record_that_clears_the_bar_holds(self):
        self.assertEqual(call(pinned=True, fallback=0.01, blind=207, holds=True),
                         "HOLDS")

    def test_a_clean_record_under_the_bar_is_not_shown(self):
        self.assertEqual(call(pinned=True, fallback=0.01, blind=207, holds=False),
                         "NOT SHOWN")

    def test_fallback_over_ten_percent_voids(self):
        self.assertTrue(call(pinned=True, fallback=0.1001, blind=207,
                             holds=True).startswith("VOID"))

    def test_a_thin_blind_stratum_refuses(self):
        self.assertTrue(call(pinned=True, fallback=0.0, blind=MIN_BLIND - 1,
                             holds=True).startswith("REFUSED"))

    def test_a_settings_void_outranks_the_arithmetic(self):
        self.assertTrue(call(pinned=False, fallback=0.0, blind=207,
                             holds=True).startswith("VOID"))


if __name__ == "__main__":
    unittest.main()
