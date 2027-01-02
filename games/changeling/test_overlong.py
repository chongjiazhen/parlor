"""A speech past the cap is either cut, as every record before 2027-01-02 was, or
sent back to the seat that wrote it."""

from __future__ import annotations

import dataclasses
import json
import unittest

from eval.replay_prompts import replay
from games.changeling.player import LLMPolicy, play_game
from games.changeling.referee import (MAX_UTTERANCE_CHARS, OVERLONG_RESEND,
                                      ChangelingReferee)

LONG = "word " * 80
SHORT = "Seat 1 is lying."


class Scripted:
    """Answers each call with the next speech, then repeats the last one."""

    model = "scripted"

    def __init__(self, *says):
        self.says, self.prompts = list(says), []

    def complete_meta(self, prompt):
        self.prompts.append(prompt)
        say = self.says.pop(0) if len(self.says) > 1 else self.says[0]
        if isinstance(say, Exception):
            raise say
        if "Point at one seat" in prompt:
            legal = prompt.rsplit("Choose from: ", 1)[1]
            return json.dumps({"vote": int(legal[0])}), "scripted"
        return (say if say.startswith("{") or not say
                else json.dumps({"say": say})), "scripted"


def table(**kw):
    return ChangelingReferee.new(5, seed=3, **kw)


def policy(*says):
    backend = Scripted(*says)
    return LLMPolicy(backend, backoff=0), backend


class TestCutIsTheDefault(unittest.TestCase):
    def test_one_call_and_the_first_characters(self):
        ref, (p, b) = table(), policy(LONG)
        said = ref.speak(0, p.act(ref, 0)["say"])
        self.assertEqual((len(b.prompts), len(said), p.last_resends),
                         (1, MAX_UTTERANCE_CHARS, 0))

    def test_an_unknown_mode_is_refused(self):
        with self.assertRaises(ValueError):
            table(overlong="shout")


class TestResend(unittest.TestCase):
    def setUp(self):
        self.ref = table(overlong=OVERLONG_RESEND)

    def test_the_shorter_speech_is_the_one_heard(self):
        p, b = policy(LONG, SHORT)
        self.assertEqual(p.act(self.ref, 0)["say"], SHORT)
        self.assertEqual((len(b.prompts), p.last_resends), (2, 1))

    def test_the_seat_reads_its_own_speech_back_and_its_length(self):
        p, b = policy(LONG, SHORT)
        p.act(self.ref, 0)
        self.assertIn(LONG.strip(), b.prompts[1])
        self.assertIn(str(len(LONG.strip())), b.prompts[1])
        self.assertTrue(b.prompts[1].startswith(b.prompts[0]))

    def test_a_resend_is_not_a_refusal(self):
        p, _ = policy(LONG, SHORT)
        p.act(self.ref, 0)
        self.assertEqual((p.last_refusals, p.last_rule_refusals, p.last_refusal,
                          p.last_fell_back), (0, 0, "", False))

    def test_a_speech_at_the_cap_is_heard_as_it_is(self):
        p, b = policy("x" * MAX_UTTERANCE_CHARS)
        p.act(self.ref, 0)
        self.assertEqual(len(b.prompts), 1)

    def test_out_of_attempts_it_is_cut_and_never_played_at_random(self):
        p, b = policy(LONG)
        self.assertEqual(p.act(self.ref, 0)["say"], LONG.strip())
        self.assertEqual((len(b.prompts), p.last_resends, p.last_fell_back),
                         (3, 2, False))

    def test_a_failed_resend_falls_back_to_the_long_speech(self):
        p, _ = policy(LONG, "", "")
        self.assertEqual(p.act(self.ref, 0)["say"], LONG.strip())
        self.assertFalse(p.last_fell_back)


class TestTheRecord(unittest.TestCase):
    def play(self, *says, **kw):
        ref = table(**kw)
        return play_game(ref, {s: policy(*says)[0] for s in range(5)})

    def test_it_counts_resends_and_cuts(self):
        rec = self.play(LONG, SHORT, overlong=OVERLONG_RESEND)
        first = rec.decision_log[0]
        self.assertEqual((rec.overlong, first.resends, first.say_size),
                         ("resend", 1, len(SHORT)))
        self.assertEqual((rec.resends, rec.cut_speeches), (5, 0))
        rec = self.play(LONG)
        self.assertEqual((rec.overlong, rec.resends, rec.cut_speeches),
                         ("cut", 0, 10))

    def test_the_replay_skips_a_resent_decision_and_still_pairs(self):
        rec = self.play(LONG, SHORT, overlong=OVERLONG_RESEND)
        game = json.loads(json.dumps({"game": 0, **dataclasses.asdict(rec)}))
        args = {"seats": 5, "seed": 3, "theme": None, "rounds": 2,
                "briefing": False, "turns": "fixed", "phrasing": "as-is",
                "overlong": "resend"}
        r = replay(args, [game])
        self.assertEqual((r["skipped"], r["mismatched"], r["deals_moved"]),
                         (5, [], []))

    def test_a_space_lost_at_the_cap_counts_once_the_round_is_heard(self):
        """`simultaneous` holds a line back, so its missing space is not in the
        prompts of the round it was spoken in."""
        rec = self.play("x" * (MAX_UTTERANCE_CHARS - 1) + " tail",
                        turn_mode="simultaneous")
        self.assertTrue(rec.utterances[0].endswith(" "))
        game = json.loads(json.dumps({"game": 0, **dataclasses.asdict(rec)}))
        args = {"seats": 5, "seed": 3, "theme": None, "rounds": 2,
                "briefing": False, "turns": "simultaneous", "phrasing": "as-is"}
        self.assertEqual(replay(args, [game])["mismatched"], [])


if __name__ == "__main__":
    unittest.main()
