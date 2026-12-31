"""A replay that cannot fail proves nothing, so half of this breaks the code."""

from __future__ import annotations

import argparse
import dataclasses
import json
import unittest
from unittest import mock

from eval.replay_prompts import replay
from eval.run_changeling import one_game
from games.changeling.player import RandomPolicy
from games.changeling.referee import (TURN_MODES, TURNS_FIXED, ChangelingReferee)


def played(turns: str = TURNS_FIXED, n: int = 4) -> tuple[dict, list[dict]]:
    args = dict(arm="random", backend=None, model="none", rounds=2, retries=0,
                register="character", temperature=0.8, timeout=5.0,
                max_tokens=512, theme="folk", seed=1000, games=n, out=None,
                seats=5, briefing=False, turns=turns, phrasing="as-is",
                notebook=False)
    sizes: list[int] = []
    real = RandomPolicy.act

    def spy(self, ref, seat):
        sizes.append(len(ref.prompt_for(seat)))
        return real(self, ref, seat)

    games = []
    with mock.patch.object(RandomPolicy, "act", spy):
        for i in range(n):
            sizes.clear()
            rec = json.loads(json.dumps(
                dataclasses.asdict(one_game(i, argparse.Namespace(**args)))))
            rec["game"] = i
            for d, size in zip(rec["decision_log"], sizes, strict=True):
                d["prompt_size"], d["refusals"] = size, 0
            games.append(rec)
    return args, games


class TestTheReplay(unittest.TestCase):
    def test_a_record_pairs_with_the_code_that_played_it_in_every_mode(self):
        for mode in TURN_MODES:
            r = replay(*played(mode))
            self.assertEqual((r["mismatched"], r["deals_moved"]), ([], []), mode)
            self.assertEqual(r["compared"], 4 * 15, mode)

    def test_one_added_character_in_the_ask_is_caught(self):
        args, games = played()
        real = ChangelingReferee.ask
        with mock.patch.object(ChangelingReferee, "ask",
                               lambda self, seat: real(self, seat) + "."):
            self.assertEqual(len(replay(args, games)["mismatched"]), 4 * 15)

    def test_a_moved_deal_is_caught(self):
        args, games = played()
        self.assertTrue(replay({**args, "seed": 2000}, games)["deals_moved"])

    def test_a_refused_first_attempt_is_skipped_and_counted(self):
        args, games = played()
        games[0]["decision_log"][0].update(refusals=1, prompt_size=1)
        r = replay(args, games)
        self.assertEqual((r["skipped"], r["mismatched"]), (1, []))


if __name__ == "__main__":
    unittest.main()
