from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eval.repeat_verdict import (EXPECTED, RULES_SHA, STEMS, draw, matcher_check,
                                 report, rules_sha, verdict, voids)

AGREE, SPLIT = [(3, 3), (3, 3)], [(0, 3), (0, 3)]


def game(index: int, second: str = "Vote seat 3.") -> dict:
    said = ["Vote seat 3.", second, "No reads.", "No reads.", "No reads."] * 2
    return {"game": index, "error": None, "fallbacks": 0, "decisions": 15,
            "cut_speeches": 0, "resends": 0, "utterances": said, "votes": [],
            "truth": {str(s): "pack" if s == 3 else "plain" for s in range(5)},
            "decision_log": [{"phase": "discuss", "played": "speaks"}] * 10,
            "public_events": [["speech", f"Seat {i % 5}: {t}"]
                              for i, t in enumerate(said)]}


class TestTheBinding(unittest.TestCase):
    def test_the_matcher_is_the_one_the_criterion_named(self):
        self.assertEqual(rules_sha(), RULES_SHA)
        text = Path("docs/changeling-repeat-criterion.md").read_text(encoding="utf-8")
        self.assertIn(RULES_SHA, text)

    def test_the_arms_differ_in_turns_and_nothing_else(self):
        a, b = EXPECTED["fixed"], EXPECTED["simultaneous"]
        self.assertEqual({k for k in a if a[k] != b[k]}, {"turns"})

    def test_an_absent_key_is_a_void(self):
        args = {k: v for k, v in EXPECTED["fixed"].items() if k != "overlong"}
        games = [game(i) for i in range(300)]
        self.assertEqual(voids("fixed", games, EXPECTED["fixed"]), [])
        self.assertEqual(len(voids("fixed", games, args)), 1)

    def test_a_short_record_and_cut_speeches_void(self):
        games = [game(i) for i in range(299)]
        for g in games:
            g["cut_speeches"] = 1
        self.assertEqual(len(voids("fixed", games, EXPECTED["fixed"])), 2)


class TestTheCall(unittest.TestCase):
    def test_a_clear_gap_informs(self):
        v = verdict([AGREE, SPLIT] * 100, [SPLIT] * 200)
        self.assertEqual((v["diff"], v["call"]), (-0.5, "INFORMS"))

    def test_no_gap_is_not_shown(self):
        same = [AGREE, SPLIT] * 100
        self.assertEqual(verdict(same, same)["call"], "NOT SHOWN")

    def test_rounds_leaning_opposite_ways_do_not_inform(self):
        fixed = [[(0, 1), (9, 9)], [(1, 1), (9, 9)]] * 100
        simul = [[(1, 1), (0, 9)]] * 200
        v = verdict(fixed, simul)
        self.assertLess(v["ci"][1], 0)
        self.assertEqual(v["call"], "NOT SHOWN")

    def test_too_few_pairs_refuse(self):
        self.assertEqual(verdict([AGREE] * 20, [SPLIT] * 20)["call"], "REFUSED")


class TestTheMatcherCheck(unittest.TestCase):
    def rows(self, n):
        return [(arm, 0, "Vote seat 2") for arm in STEMS for _ in range(n)]

    def test_right_on_both_arms_passes(self):
        tally, why = matcher_check(self.rows(50), [[2]] * 100)
        self.assertEqual((tally["fixed"], why), ((50, 50), []))

    def test_a_low_score_refuses(self):
        self.assertEqual(len(matcher_check(self.rows(50), [[1]] * 100)[1]), 2)

    def test_one_arm_worse_than_the_other_refuses(self):
        labels = [[2]] * 32 + [[1]] * 18 + [[2]] * 50
        why = matcher_check(self.rows(50), labels)[1]
        self.assertEqual(len(why), 1)
        self.assertIn("more often on one arm", why[0])

    def test_a_missing_label_refuses(self):
        self.assertTrue(matcher_check(self.rows(50), [[2]] * 99)[1])


class TestTheOrder(unittest.TestCase):
    def run_report(self, d, labels):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = report(Path(d), labels)
        return code, out.getvalue()

    def test_rates_are_withheld_until_the_labels_exist(self):
        with tempfile.TemporaryDirectory() as d:
            games = {"fixed": [game(i) for i in range(300)],
                     "simultaneous": [game(i, "Vote seat 2." if i % 2 else
                                           "Vote seat 3.") for i in range(300)]}
            labels = Path(d) / "labels.json"
            for arm, stem in STEMS.items():
                self.assertNotIn("agreement", self.run_report(d, labels)[1])
                Path(d, f"{stem}.json").write_text(
                    json.dumps({"args": EXPECTED[arm]}), encoding="utf-8")
                Path(d, f"{stem}.json.jsonl").write_text(
                    "\n".join(map(json.dumps, games[arm])), encoding="utf-8")
            code, text = self.run_report(d, labels)
            self.assertEqual(code, 3)
            self.assertIn("rates withheld", text)
            self.assertNotIn("agreement", text)

            rows = draw(games)
            self.assertEqual((len(rows), rows), (300, draw(games)))
            labels.write_text(json.dumps(
                [[int(t[10])] if t.startswith("Vote") else [] for _, _, t in rows]),
                encoding="utf-8")
            code, text = self.run_report(d, labels)
            self.assertEqual(code, 0, text)
            self.assertIn("-50.00%", text)
            self.assertIn("-> INFORMS", text)


if __name__ == "__main__":
    unittest.main()
