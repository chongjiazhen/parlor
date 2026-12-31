from __future__ import annotations

import copy
import unittest

from eval.same_play import compare


def game(i: int, **over) -> dict:
    return {"game": i, "fallbacks": 0, "utterances": ["Vote seat 1."],
            "votes": [{"seat": 0, "target": 1}],
            "decision_log": [{"played": "speaks", "think": "hm", "refused": ""}],
            **over}


class TestTheServedModelIsTheControls(unittest.TestCase):
    def test_identical_games_match(self):
        self.assertEqual(compare([game(0), game(1)], [game(0), game(1)]),
                         ([0, 1], []))

    def test_one_changed_word_anywhere_in_the_play_is_named(self):
        for key, value in (("utterances", ["Vote seat 2."]),
                           ("votes", [{"seat": 0, "target": 2}]),
                           ("decision_log", [{"played": "speaks", "think": "ah",
                                              "refused": ""}])):
            self.assertEqual(compare([game(0)], [game(0, **{key: value})]),
                             ([0], [(0, key)]))

    def test_wall_clock_and_new_fields_do_not_count(self):
        probe = copy.deepcopy(game(0))
        probe["decision_log"][0]["elapsed"] = 3
        probe["uat"] = None
        self.assertEqual(compare([game(0)], [probe]), ([0], []))

    def test_a_game_the_control_fell_back_in_is_not_compared(self):
        """Its fallback drew from the deal's stream, which `policy_rng` left."""
        self.assertEqual(compare([game(0, fallbacks=1)], [game(0)]), ([], []))


if __name__ == "__main__":
    unittest.main()
