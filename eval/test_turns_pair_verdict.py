"""The turn-taking scorer - the settings pin, the shape of the read, and the
absent key.

The arithmetic is `eval.skin_pair_verdict`'s, already tested there. What is new
here is the binding: a record scored as a live arm must SAY it was played that
way, or the scorer refuses - and a record missing any pinned key is refused too,
because a record without them predates the source-rules merge.

The other thing tested here is the SHAPE: three arms, two pairwise differences,
both against the fixed control. An arm-vs-arm comparison is not a thing this
module offers, and that is a pinned property rather than an omission.
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eval.turns_pair_verdict import (ARMS, CONTROL, EXPECTED, LIVE_ARMS, STEMS,
                                     report, settings_voids)
from games.changeling.referee import (TURNS_FIXED, TURNS_RANDOM_ACTIVE,
                                      TURNS_SIMULTANEOUS)


def args(**over) -> dict:
    base = {"arm": "llm", "rounds": 2, "theme": "folk", "seats": 5, "seed": 5000,
            "no_thinking": True, "temperature": 0.8,
            "model": "Qwen4-35B-A3B-STQ-2.750bpw-12GB", "turns": TURNS_FIXED,
            "games": 400, "backend": "local", "register": "character",
            "phrasing": "as-is", "retries": 2, "max_tokens": 1536,
            "timeout": 240.0, "briefing": False, "notebook": False}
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

    def test_the_control_is_this_criterions_own_run(self):
        self.assertEqual(STEMS["fixed"], "cl-turns2-fixed")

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


class TestAnAbsentKeyIsADisagreement(unittest.TestCase):
    def test_every_pinned_key_must_be_on_the_record(self):
        for name in ARMS:
            for key in EXPECTED[name]:
                got = args(turns=EXPECTED[name]["turns"])
                got.pop(key)
                self.assertTrue(any(key in v for v in settings_voids(name, got)),
                                (name, key))


class TestTheRead(unittest.TestCase):
    """Synthetic records, 160 blind votes an arm, whole tool to the printout."""

    def write(self, root: Path, arm: str, hits: int, **over) -> None:
        games = [{"game": i, "winner": "pack", "error": None,
                  "truth": {"0": "pack", "1": "bystander"},
                  "votes": [{"seat": 1, "target": 0, "voter_holds_pack": False,
                             "voter_believes_pack": False, "voter_diverged": False,
                             "knowledge_class": "none",
                             "target_holds_pack": i < hits}]} for i in range(160)]
        path = root / f"{STEMS[arm]}.json"
        path.write_text(json.dumps({
            "args": args(turns=EXPECTED[arm]["turns"], **over),
            "score": {"integrity": {"fallback_rate": 0.0}}}), encoding="utf-8")
        Path(f"{path}.jsonl").write_text(
            "\n".join(map(json.dumps, games)), encoding="utf-8")

    def run_it(self, **arms) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as d:
            for arm, spec in arms.items():
                self.write(Path(d), arm.replace("_", "-"), **spec)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = report(Path(d))
        return rc, out.getvalue()

    def test_both_pairs_are_called(self):
        rc, out = self.run_it(fixed={"hits": 60}, simultaneous={"hits": 62},
                              random_active={"hits": 100})
        self.assertEqual(rc, 0, out)
        self.assertIn("-> NOT SHOWN", out)
        self.assertIn("-> INFORMS", out)

    def test_an_unrun_arm_leaves_the_other_pair_standing(self):
        rc, out = self.run_it(fixed={"hits": 60}, simultaneous={"hits": 100})
        self.assertEqual(rc, 3)
        self.assertIn("-> INFORMS", out)
        self.assertIn("random-active: NOT RUN", out)

    def test_a_void_on_one_live_arm_does_not_take_the_other_pair(self):
        rc, out = self.run_it(fixed={"hits": 60}, simultaneous={"hits": 100},
                              random_active={"hits": 60, "rounds": 3})
        self.assertEqual(rc, 3)
        self.assertIn("-> INFORMS", out)
        self.assertIn("-> VOID (settings)", out)

    def test_a_void_on_the_control_takes_both(self):
        rc, out = self.run_it(fixed={"hits": 60, "rounds": 3},
                              simultaneous={"hits": 100},
                              random_active={"hits": 100})
        self.assertEqual(rc, 3)
        self.assertNotIn("-> INFORMS", out)

    def test_the_bar_is_the_reference(self):
        _, out = self.run_it(fixed={"hits": 60}, simultaneous={"hits": 60})
        self.assertIn("does not separate from 35.84%", out)


if __name__ == "__main__":
    unittest.main()
