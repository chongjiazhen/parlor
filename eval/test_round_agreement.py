from __future__ import annotations

import unittest

from eval.round_agreement import accused, chance, pairs, rounds


class TestWhatCountsAsAnAccusation(unittest.TestCase):
    def test_the_shapes_the_rule_names(self):
        for text in ("I'm voting for seat 2.", "Vote seat 2", "Vote out seat 2",
                     "I point at seat 2", "I suspect Seat 2", "Seat 2 is a wolf",
                     "Seat 2, you're clearly lying", "Seat 2's the liar"):
            self.assertEqual(accused(text, 0), {2}, text)

    def test_naming_a_seat_is_not_accusing_it(self):
        for text in ("I swapped seats 2 and 3.", "Seat 2, what did you see?"):
            self.assertEqual(accused(text, 0), set(), text)

    def test_a_seat_does_not_accuse_itself(self):
        self.assertEqual(accused("Seat 2 is a wolf? I am seat 2.", 2), set())


class TestThePairs(unittest.TestCase):
    def test_agreement_is_counted_over_speeches_accusing_exactly_one(self):
        said = [(0, "Vote seat 2"), (1, "Seat 2 is lying"), (3, "Vote seat 1"),
                (4, "Vote seat 1. Seat 2 is a wolf")]
        self.assertEqual(pairs(said), (1, 3, 3))

    def test_a_seat_speaking_twice_does_not_agree_with_itself(self):
        self.assertEqual(pairs([(0, "Vote seat 2"), (0, "Vote seat 2")]),
                         (0, 0, 2))

    def test_a_listened_turn_spends_the_round_without_a_speech(self):
        plays = ["speaks", "listens", "speaks"] + ["speaks"] * 3
        game = {"truth": {"0": "", "1": "", "2": ""},
                "decision_log": [{"phase": "discuss", "played": p} for p in plays],
                "public_events": [["speech", f"Seat 0: line {i}"]
                                  for i in range(5)]}
        self.assertEqual([len(r) for r in rounds(game)], [2, 3])

    def test_chance_at_five_seats_is_three_sixteenths(self):
        self.assertEqual(chance(5), 3 / 16)


if __name__ == "__main__":
    unittest.main()
