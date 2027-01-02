from __future__ import annotations

import json
import os
import unittest

from eval.accusations import accused, score
from eval.round_agreement import accused as narrow
from eval.round_agreement import pairs

LABELS = os.path.join(os.path.dirname(__file__), "accusation_labels.json")


class TestWhatCounts(unittest.TestCase):
    def test_a_push_at_a_seat(self):
        for text in ("I'm leaning toward seat 2.", "I'm watching seat 2 closely.",
                     "I'd rather we look at seat 2.", "I don't trust seat 2.",
                     "I'm comfortable pointing at 2."):
            self.assertEqual(accused(text, 0), {2}, text)

    def test_a_verdict_on_a_seat(self):
        for text in ("Seat 2 is deflecting.", "Seat 2's claim doesn't add up.",
                     "Seat 2, you're being evasive.", "Seat 2 went last. That's a red flag.",
                     "Seat 2 spoke first - that's textbook wolf behavior."):
            self.assertEqual(accused(text, 0), {2}, text)

    def test_the_verdict_lands_on_the_actor(self):
        self.assertEqual(
            accused("Seat 0 pointing at Seat 2 feels like deflection.", 4), {0})

    def test_both_seats_of_a_pair(self):
        self.assertEqual(accused("I'd focus on seats 1 and 3.", 0), {1, 3})


class TestWhatDoesNot(unittest.TestCase):
    def test_each_is_silent(self):
        for text in ("I'm not voting seat 2 yet.", "Seat 2 is not a wolf.",
                     "Seat 3 is pointing at seat 2.", "Is seat 2 lying?",
                     "If seat 2 is a wolf, we lose.", "Seat 3 says seat 2 is a wolf.",
                     "Centre card 2 was a Werewolf.", "I swapped seats 2 and 3.",
                     "I'm leaning toward seat 2 being a villager."):
            self.assertEqual(accused(text, 0), set(), text)

    def test_a_seat_does_not_accuse_itself(self):
        self.assertEqual(accused("You say seat 2 is lying, and I am seat 2.", 2), set())


class TestTheScore(unittest.TestCase):
    def test_the_counts(self):
        rows = [("Vote seat 2", 0, [2]), ("Vote seat 2", 0, [1]),
                ("Hello.", 0, [3]), ("I'd focus on seats 1 and 3.", 0, [1])]
        self.assertEqual(score(rows, accused),
                         {"hit": 2, "named": 4, "labelled": 4, "entered": 2,
                          "entered_right": 1, "single": 4})


class TestTheLabels(unittest.TestCase):
    def test_no_speech_is_both_tuned_on_and_held_out(self):
        with open(LABELS, encoding="utf-8") as fh:
            sets = json.load(fh)
        keys = {k: [tuple(r[:4]) for r in rows] for k, rows in sets.items()}
        self.assertEqual({k: len(set(v)) for k, v in keys.items()},
                         {"tuned_on": 120, "held_out": 100})
        self.assertFalse(set(keys["tuned_on"]) & set(keys["held_out"]))


class TestThePairsTakeEitherRule(unittest.TestCase):
    def test_the_criterions_rule_stays_the_default(self):
        said = [(0, "I'm leaning toward seat 2."), (1, "Seat 2 is deflecting.")]
        self.assertEqual(pairs(said), (0, 0, 0))
        self.assertEqual(pairs(said, narrow), (0, 0, 0))
        self.assertEqual(pairs(said, accused), (1, 1, 2))


if __name__ == "__main__":
    unittest.main()
