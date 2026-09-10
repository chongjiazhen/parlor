"""The turn-taking arms: who holds the floor, the idle action, and simultaneity.

Two modes live here beside the shipped one, both off by default, and they move
different things. `random-active` changes WHO is asked and lets the seat on the
clock stay quiet. `simultaneous` changes nothing about who is asked and moves
WHEN a round is heard. Every test is written against the same two promises:

  - **The DEAL does not move.** The turn schedule draws from its own stream, so
    the same seed deals the same night under any mode. A pair whose deals differ
    is not a pair, and this is the test that says so.
  - **The only referee bytes that change are the ones the mode is about.** For
    `random-active`, the discussion-opening event and the DISCUSS ask. For
    `simultaneous`, the opening event and the absence of same-round speech in a
    render - the ask does not move at all. Everything else a seat is shown is
    byte-identical, asserted rather than argued, and the fixed mode's own two
    strings are pinned as literals so neither arm can drift the control.
"""

from __future__ import annotations

import random
import unittest

from core.replies import ParseError
from games.changeling.audit import assert_no_leak, leak_audit
from games.changeling.phrasing import PHRASINGS
from games.changeling.player import RandomPolicy, parse_action, play_game
from games.changeling.referee import (MAX_UTTERANCE_CHARS, TURN_MODES,
                                      TURNS_FIXED, TURNS_RANDOM_ACTIVE,
                                      TURNS_SIMULTANEOUS, ChangelingReferee,
                                      IllegalAction, Phase)


def ref_for(seed: int, mode: str = TURNS_FIXED,
            rounds: int = 2) -> ChangelingReferee:
    return ChangelingReferee.new(5, seed=seed, discussion_rounds=rounds,
                                 turn_mode=mode)


class TestTheModeIsValidated(unittest.TestCase):
    def test_default_is_fixed(self):
        self.assertEqual(ref_for(1).turn_mode, TURNS_FIXED)

    def test_an_unknown_mode_is_refused_at_construction(self):
        with self.assertRaises(ValueError):
            ref_for(1, "round-robin-ish")


class TestTheSchedule(unittest.TestCase):
    def test_fixed_order_is_unchanged(self):
        self.assertEqual(ref_for(7).speaking_order(), [0, 1, 2, 3, 4])

    def test_a_random_active_round_is_a_budget_of_n_turns(self):
        ref = ref_for(7, TURNS_RANDOM_ACTIVE)
        self.assertEqual(len(ref.speaking_order()), ref.n)

    def test_the_schedule_is_stable_within_a_round(self):
        """``acting_seats`` re-reads it on every audit, so a re-draw would make
        the audited seat and the asked seat different seats."""
        ref = ref_for(7, TURNS_RANDOM_ACTIVE)
        self.assertEqual(ref.speaking_order(), ref.speaking_order())

    def test_the_schedule_is_seeded_from_the_game_seed(self):
        a = ref_for(11, TURNS_RANDOM_ACTIVE).speaking_order()
        b = ref_for(11, TURNS_RANDOM_ACTIVE).speaking_order()
        self.assertEqual(a, b)

    def test_different_seeds_give_different_schedules(self):
        seen = {tuple(ref_for(s, TURNS_RANDOM_ACTIVE).speaking_order())
                for s in range(40)}
        self.assertGreater(len(seen), 1)

    def test_it_is_not_merely_the_fixed_order(self):
        seen = {tuple(ref_for(s, TURNS_RANDOM_ACTIVE).speaking_order())
                for s in range(40)}
        self.assertTrue(any(o != (0, 1, 2, 3, 4) for o in seen))

    def test_later_rounds_draw_again(self):
        ref = ref_for(11, TURNS_RANDOM_ACTIVE, rounds=6)
        orders = []
        for _ in range(6):
            orders.append(tuple(ref.speaking_order()))
            for seat in ref.speaking_order():
                ref.listen(seat)
            ref.close_round()
        self.assertGreater(len(set(orders)), 1)


class TestTheDealDoesNotMove(unittest.TestCase):
    def test_same_seed_deals_the_same_night_under_either_mode(self):
        for seed in range(30):
            a = ref_for(seed, TURNS_FIXED)
            b = ref_for(seed, TURNS_RANDOM_ACTIVE)
            self.assertEqual(a.night.dealt, b.night.dealt, seed)
            self.assertEqual(a.night.truth, b.night.truth, seed)
            self.assertEqual(a.night.belief, b.night.belief, seed)
            self.assertEqual(a.night.knowledge, b.night.knowledge, seed)


class TestThePayloadDelta(unittest.TestCase):
    """The whole measured change, named line by line."""

    def test_the_render_differs_by_exactly_the_opening_line(self):
        for seed in range(20):
            a = ref_for(seed, TURNS_FIXED)
            b = ref_for(seed, TURNS_RANDOM_ACTIVE)
            for seat in range(a.n):
                left = a.render_context(seat).splitlines()
                right = b.render_context(seat).splitlines()
                self.assertEqual(len(left), len(right))
                differ = [i for i, (x, y) in enumerate(zip(left, right))
                          if x != y]
                self.assertEqual(len(differ), 1, (seed, seat, differ))
                self.assertIn("Discussion opens", left[differ[0]])

    def test_the_preamble_and_the_seat_line_are_byte_identical(self):
        for seed in range(20):
            a = ref_for(seed, TURNS_FIXED)
            b = ref_for(seed, TURNS_RANDOM_ACTIVE)
            self.assertEqual(a.preamble(), b.preamble())
            for seat in range(a.n):
                self.assertEqual(a.self_line(seat), b.self_line(seat))

    def test_the_vote_ask_is_byte_identical(self):
        a, b = ref_for(3, TURNS_FIXED), ref_for(3, TURNS_RANDOM_ACTIVE)
        for ref in (a, b):
            ref.phase = Phase.VOTE
        for seat in range(a.n):
            self.assertEqual(a.ask(seat), b.ask(seat))

    def test_only_the_random_active_ask_offers_the_idle_action(self):
        self.assertNotIn("listen", ref_for(3).ask(0).lower())
        self.assertIn("listen", ref_for(3, TURNS_RANDOM_ACTIVE).ask(0).lower())


class TestOnlyTheActiveSeatIsAsked(unittest.TestCase):
    def test_fixed_asks_every_seat(self):
        ref = ref_for(5)
        self.assertEqual(ref.acting_seats(), (0, 1, 2, 3, 4))

    def test_random_active_asks_exactly_the_seat_on_the_clock(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        order = ref.speaking_order()
        for expected in order:
            self.assertEqual(ref.acting_seats(), (expected,))
            ref.listen(expected)
        self.assertEqual(ref.acting_seats(), ())


class TestTheIdleAction(unittest.TestCase):
    def test_listening_publishes_nothing(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        before = list(ref.public_events)
        ref.listen(ref.speaking_order()[0])
        self.assertEqual(ref.public_events, before)

    def test_listening_spends_the_turn(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        ref.listen(ref.speaking_order()[0])
        self.assertEqual(ref.turn_index, 1)

    def test_listening_is_refused_under_fixed_order(self):
        with self.assertRaises(IllegalAction):
            ref_for(5).listen(0)

    def test_listening_is_refused_outside_discussion(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        ref.phase = Phase.VOTE
        with self.assertRaises(IllegalAction):
            ref.listen(0)

    def test_speaking_is_refused_from_a_seat_not_on_the_clock(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        wrong = [s for s in range(ref.n) if s != ref.speaking_order()[0]][0]
        with self.assertRaises(IllegalAction):
            ref.speak(wrong, "out of turn")

    def test_speaking_out_of_turn_is_still_legal_under_fixed_order(self):
        """The floor is a rule of the new mode only; `fixed` keeps its own
        contract, where the driver's loop is the order."""
        ref = ref_for(5)
        self.assertEqual(ref.speak(3, "hello"), "hello")

    def test_listening_is_refused_from_a_seat_not_on_the_clock(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        wrong = [s for s in range(ref.n) if s != ref.speaking_order()[0]][0]
        with self.assertRaises(IllegalAction):
            ref.listen(wrong)


class TestTheParserFollowsTheMode(unittest.TestCase):
    def test_an_empty_say_is_refused_under_fixed_order(self):
        ref = ref_for(5)
        with self.assertRaises(ParseError):
            parse_action('{"think": "x", "say": ""}', ref, 0)

    def test_an_empty_say_is_the_idle_action_under_random_active(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        out = parse_action('{"think": "x", "say": ""}', ref, 0)
        self.assertEqual(out["say"], "")

    def test_a_missing_say_is_still_refused_under_random_active(self):
        """Silence must be CHOSEN. A reply with no ``say`` field at all is a
        malformed reply, and reading it as an idle action would launder a parse
        failure into a legal move and out of the fallback count."""
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        with self.assertRaises(ParseError):
            parse_action('{"think": "x"}', ref, 0)


class TestTheModeAndThePhrasingCompose(unittest.TestCase):
    """The S27 merge put the turn mode and the phrasing arm on the same two
    refusals, and neither branch had the cell where both move.

    Both refusals now read ``ref.phrasing.missing_say`` rather than a literal,
    which is what keeps the as-is arm on the bytes every recorded changeling run
    was played on while the positive arm gets its own. The mode still decides
    WHETHER an empty say is refused; the phrasing decides only what it says."""

    def test_both_refusals_read_the_referees_table(self):
        positive = ChangelingReferee.new(5, seed=5, phrasing=PHRASINGS["positive"])
        with self.assertRaises(ParseError) as empty:
            parse_action('{"think": "x", "say": ""}', positive, 0)
        with self.assertRaises(ParseError) as absent:
            parse_action('{"think": "x"}', positive, 0)
        want = PHRASINGS["positive"].missing_say
        self.assertIn(want, str(empty.exception))
        self.assertIn(want, str(absent.exception))

    def test_the_as_is_arm_keeps_the_recorded_bytes(self):
        """The negative half - if the table were ignored and a literal used,
        the test above could still pass on a coincidentally equal string."""
        as_is = ref_for(5)
        with self.assertRaises(ParseError) as caught:
            parse_action('{"think": "x", "say": ""}', as_is, 0)
        self.assertIn('missing "say" (an empty utterance is not a move)',
                      str(caught.exception))

    def test_listening_survives_the_positive_arm(self):
        """The idle action is a MODE property, so swapping the phrasing must not
        turn a listened turn back into a parse failure."""
        ref = ChangelingReferee.new(5, seed=5, turn_mode=TURNS_RANDOM_ACTIVE,
                                    phrasing=PHRASINGS["positive"])
        out = parse_action('{"think": "x", "say": ""}', ref, 0)
        self.assertEqual(out["say"], "")


class LeaksInTheAsk(ChangelingReferee):
    """A referee that puts a seat-card association in the new ask."""

    def ask(self, seat: int) -> str:
        base = super().ask(seat)
        if self.phase is Phase.DISCUSS:
            return base + " " + self.reveal_forms(0, self.holds(0).key)[0]
        return base


class TestGateOneCoversTheNewAsk(unittest.TestCase):
    def test_the_honest_random_active_ask_is_clean(self):
        for seed in range(30):
            assert_no_leak(ref_for(seed, TURNS_RANDOM_ACTIVE))

    def test_a_leaky_random_active_ask_is_caught(self):
        ref = LeaksInTheAsk.new(5, seed=5, discussion_rounds=2,
                                turn_mode=TURNS_RANDOM_ACTIVE)
        leaks = leak_audit(ref)
        self.assertTrue(leaks)
        self.assertEqual({seat for _, seat, _ in leaks}, {0})
        self.assertEqual({viewer for viewer, _, _ in leaks},
                         {ref.speaking_order()[ref.turn_index]})


class TestTheControlPolicy(unittest.TestCase):
    def test_the_random_policy_can_both_speak_and_listen(self):
        ref = ref_for(5, TURNS_RANDOM_ACTIVE)
        policy = RandomPolicy(random.Random(0))
        said = {policy.act(ref, 0)["say"] for _ in range(200)}
        self.assertIn("", said)
        self.assertTrue(any(s for s in said))

    def test_the_random_policy_never_listens_under_fixed_order(self):
        ref = ref_for(5)
        policy = RandomPolicy(random.Random(0))
        said = {policy.act(ref, 0)["say"] for _ in range(200)}
        self.assertNotIn("", said)


class TestTheDriver(unittest.TestCase):
    def test_a_random_active_game_plays_to_a_winner_under_audit(self):
        for seed in range(12):
            ref = ref_for(seed, TURNS_RANDOM_ACTIVE)
            rng = random.Random(seed)
            rec = play_game(ref, {s: RandomPolicy(rng) for s in range(ref.n)})
            self.assertIsNone(rec.error)
            self.assertIn(rec.winner, ("village", "pack"))
            self.assertEqual(rec.fallbacks, 0)

    def test_the_record_carries_the_mode(self):
        rng = random.Random(0)
        fixed = play_game(ref_for(5), {s: RandomPolicy(rng) for s in range(5)})
        rand = play_game(ref_for(5, TURNS_RANDOM_ACTIVE),
                         {s: RandomPolicy(rng) for s in range(5)})
        self.assertEqual(fixed.turns, TURNS_FIXED)
        self.assertEqual(rand.turns, TURNS_RANDOM_ACTIVE)

    def test_a_listened_turn_is_recorded_as_a_decision(self):
        """The budget is decisions, and that is what makes the arm pair against
        the fixed one: a listened turn is a model call like any other."""
        rng = random.Random(3)
        rec = play_game(ref_for(3, TURNS_RANDOM_ACTIVE),
                        {s: RandomPolicy(rng) for s in range(5)})
        discuss = [d for d in rec.decision_log if d.phase == "discuss"]
        self.assertEqual(len(discuss), 5 * 2)
        self.assertLessEqual(len(rec.utterances), len(discuss))


# ---- simultaneous ---------------------------------------------------------
#
# The third mode, and a different axis from the second: the ORDER is the shipped
# one and every seat is still asked once a round. What moves is WHEN a round
# reaches the table. Each seat answers the board as the round opened, and the
# round is published together at close, in seat order.


class TestSimultaneousIsAThirdMode(unittest.TestCase):
    def test_it_is_a_registered_mode(self):
        self.assertIn(TURNS_SIMULTANEOUS, TURN_MODES)

    def test_the_order_is_the_shipped_one(self):
        self.assertEqual(ref_for(7, TURNS_SIMULTANEOUS).speaking_order(),
                         [0, 1, 2, 3, 4])

    def test_every_seat_is_asked(self):
        self.assertEqual(ref_for(7, TURNS_SIMULTANEOUS).acting_seats(),
                         (0, 1, 2, 3, 4))


class TestTheRoundIsWithheldUntilItCloses(unittest.TestCase):
    """The whole mode, stated as tests. A seat commits against the board as the
    round opened; nothing from the same round is in its render."""

    def test_an_earlier_seat_in_the_same_round_is_not_in_the_render(self):
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        ref.speak(0, "seat 3 worries me")
        self.assertNotIn("seat 3 worries me", ref.render_context(1))

    def test_the_fixed_control_shows_it_immediately(self):
        """The contrast the mode exists for. Without this the test above passes
        against a referee that publishes nothing at all."""
        ref = ref_for(5)
        ref.speak(0, "seat 3 worries me")
        self.assertIn("seat 3 worries me", ref.render_context(1))

    def test_a_speaker_does_not_read_its_own_line_back_mid_round(self):
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        ref.speak(0, "my own line")
        self.assertNotIn("my own line", ref.render_context(0))

    def test_the_last_seat_of_a_round_still_sees_none_of_it(self):
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        for seat in range(4):
            ref.speak(seat, "line from %d" % seat)
        for seat in range(4):
            self.assertNotIn("line from %d" % seat, ref.render_context(4))

    def test_the_whole_round_lands_at_close_in_seat_order(self):
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        for seat in range(ref.n):
            ref.speak(seat, "line from %d" % seat)
        ref.close_round()
        said = [t for tag, t in ref.public_events if tag == "speech"]
        self.assertEqual(said, ["Seat %d: line from %d" % (s, s)
                                for s in range(5)])

    def test_the_next_round_reads_the_previous_one(self):
        """Simultaneity is within a round, not across them: the second round is
        where a seat answers what the table actually said."""
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        for seat in range(ref.n):
            ref.speak(seat, "line from %d" % seat)
        ref.close_round()
        self.assertIn("line from 0", ref.render_context(4))

    def test_nothing_is_still_pending_when_the_vote_opens(self):
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        for _ in range(ref.discussion_rounds):
            for seat in range(ref.n):
                ref.speak(seat, "round line from %d" % seat)
            ref.close_round()
        self.assertIs(ref.phase, Phase.VOTE)
        self.assertEqual(
            len([t for tag, t in ref.public_events if tag == "speech"]), 10)

    def test_the_round_lands_before_the_vote_opens_not_after(self):
        """Order inside ``close_round``. Flushing after the phase event would put
        the round below "Discussion is over." in every seat's record."""
        ref = ref_for(5, TURNS_SIMULTANEOUS, rounds=1)
        for seat in range(5):
            ref.speak(seat, "line from %d" % seat)
        ref.close_round()
        texts = [t for _, t in ref.public_events]
        self.assertLess(
            texts.index("Seat 0: line from 0"),
            texts.index("Discussion is over. Everyone points at once."))


class TestTheSimultaneousPayloadDelta(unittest.TestCase):
    """The exact delta: the opening event line, and the absence of same-round
    speech. The ask does not move, and neither does the deal."""

    def test_the_render_differs_by_exactly_the_opening_line(self):
        for seed in range(20):
            a = ref_for(seed, TURNS_FIXED)
            b = ref_for(seed, TURNS_SIMULTANEOUS)
            for seat in range(a.n):
                left = a.render_context(seat).splitlines()
                right = b.render_context(seat).splitlines()
                self.assertEqual(len(left), len(right))
                differ = [i for i, (x, y) in enumerate(zip(left, right))
                          if x != y]
                self.assertEqual(len(differ), 1, (seed, seat, differ))
                self.assertIn("Discussion opens", left[differ[0]])

    def test_the_opening_line_states_the_mode(self):
        ref = ref_for(4, TURNS_SIMULTANEOUS)
        opening = [t for _, t in ref.public_events
                   if t.startswith("Discussion opens")][0]
        self.assertIn("seat 0 first", opening)
        self.assertIn("as the round opened", opening)

    def test_the_discuss_ask_is_byte_identical_to_fixed(self):
        for seed in range(20):
            a, b = ref_for(seed), ref_for(seed, TURNS_SIMULTANEOUS)
            for seat in range(a.n):
                self.assertEqual(a.ask(seat), b.ask(seat))

    def test_the_vote_ask_is_byte_identical(self):
        a, b = ref_for(3, TURNS_FIXED), ref_for(3, TURNS_SIMULTANEOUS)
        for ref in (a, b):
            ref.phase = Phase.VOTE
        for seat in range(a.n):
            self.assertEqual(a.ask(seat), b.ask(seat))

    def test_the_preamble_and_the_seat_line_are_byte_identical(self):
        for seed in range(20):
            a = ref_for(seed, TURNS_FIXED)
            b = ref_for(seed, TURNS_SIMULTANEOUS)
            self.assertEqual(a.preamble(), b.preamble())
            for seat in range(a.n):
                self.assertEqual(a.self_line(seat), b.self_line(seat))

    def test_same_seed_deals_the_same_night_under_simultaneous(self):
        for seed in range(30):
            a = ref_for(seed, TURNS_FIXED)
            b = ref_for(seed, TURNS_SIMULTANEOUS)
            self.assertEqual(a.night.dealt, b.night.dealt, seed)
            self.assertEqual(a.night.truth, b.night.truth, seed)
            self.assertEqual(a.night.belief, b.night.belief, seed)
            self.assertEqual(a.night.knowledge, b.night.knowledge, seed)


class TestFixedModeBytesAreUnmoved(unittest.TestCase):
    """Pinned as LITERALS, not as a diff against another mode. Every recorded
    changeling number was played under these two strings, and a mode-neutral
    rewrite of either would silently re-baseline the pair's own control."""

    def test_the_fixed_opening_event_is_the_shipped_literal(self):
        self.assertIn(("event", "Discussion opens: 2 round(s), seat 0 first."),
                      ref_for(4).public_events)

    def test_the_fixed_discuss_ask_is_the_shipped_literal(self):
        self.assertEqual(
            ref_for(4).ask(0),
            "Speak to the table. Reply as one JSON object: "
            '{"think": "your private reasoning", '
            '"say": "what the table hears"}. '
            "Keep `say` under %d characters." % MAX_UTTERANCE_CHARS)

    def test_fixed_publishes_as_it_speaks(self):
        ref = ref_for(4)
        ref.speak(0, "immediately public")
        self.assertIn(("speech", "Seat 0: immediately public"),
                      ref.public_events)


class TestSimultaneousHasNoIdleAction(unittest.TestCase):
    """The mode moves WHEN a round is heard, not whether a seat must fill its
    turn. Silence stays the other arm's variable, or the two are one change."""

    def test_listening_is_refused_under_simultaneous(self):
        with self.assertRaises(IllegalAction):
            ref_for(5, TURNS_SIMULTANEOUS).listen(0)

    def test_an_empty_say_is_refused_under_simultaneous(self):
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        with self.assertRaises(ParseError):
            parse_action('{"think": "x", "say": ""}', ref, 0)

    def test_the_random_policy_never_listens_under_simultaneous(self):
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        policy = RandomPolicy(random.Random(0))
        said = {policy.act(ref, 0)["say"] for _ in range(200)}
        self.assertNotIn("", said)

    def test_any_seat_may_speak_under_simultaneous(self):
        """The floor rule belongs to ``random-active``. Here the driver's loop is
        the order, exactly as under ``fixed``."""
        ref = ref_for(5, TURNS_SIMULTANEOUS)
        self.assertEqual(ref.speak(3, "hello"), "hello")


class TestGateOneCoversSimultaneous(unittest.TestCase):
    def test_the_honest_simultaneous_referee_is_clean(self):
        for seed in range(30):
            assert_no_leak(ref_for(seed, TURNS_SIMULTANEOUS))

    def test_it_is_clean_mid_round_with_a_round_still_pending(self):
        for seed in range(30):
            ref = ref_for(seed, TURNS_SIMULTANEOUS)
            ref.speak(0, "a held line")
            ref.speak(1, "another held line")
            assert_no_leak(ref)

    def test_a_leaky_simultaneous_ask_is_caught(self):
        ref = LeaksInTheAsk.new(5, seed=5, discussion_rounds=2,
                                turn_mode=TURNS_SIMULTANEOUS)
        leaks = leak_audit(ref)
        self.assertTrue(leaks)
        self.assertEqual({seat for _, seat, _ in leaks}, {0})
        # Every seat is on the clock under this mode, so every seat's ask is
        # audited and the leak is attributed to all of them.
        self.assertEqual({viewer for viewer, _, _ in leaks}, set(range(ref.n)))


class TestTheSimultaneousDriver(unittest.TestCase):
    def test_a_simultaneous_game_plays_to_a_winner_under_audit(self):
        for seed in range(12):
            ref = ref_for(seed, TURNS_SIMULTANEOUS)
            rng = random.Random(seed)
            rec = play_game(ref, {s: RandomPolicy(rng) for s in range(ref.n)})
            self.assertIsNone(rec.error)
            self.assertIn(rec.winner, ("village", "pack"))
            self.assertEqual(rec.fallbacks, 0)

    def test_the_record_carries_the_mode(self):
        rng = random.Random(0)
        rec = play_game(ref_for(5, TURNS_SIMULTANEOUS),
                        {s: RandomPolicy(rng) for s in range(5)})
        self.assertEqual(rec.turns, TURNS_SIMULTANEOUS)

    def test_every_utterance_reached_the_table_by_the_vote(self):
        """A withheld round that is never flushed is a transcript the seats were
        charged for and never read."""
        rng = random.Random(3)
        rec = play_game(ref_for(3, TURNS_SIMULTANEOUS),
                        {s: RandomPolicy(rng) for s in range(5)})
        published = [t for tag, t in rec.public_events if tag == "speech"]
        self.assertEqual(len(published), len(rec.utterances))
        self.assertEqual(len(rec.utterances), 10)

    def test_the_decision_count_matches_the_fixed_arm(self):
        """The pair's premise: same GPU bill, one variable."""
        rng = random.Random(3)
        a = play_game(ref_for(3), {s: RandomPolicy(rng) for s in range(5)})
        b = play_game(ref_for(3, TURNS_SIMULTANEOUS),
                      {s: RandomPolicy(rng) for s in range(5)})
        self.assertEqual(a.decisions, b.decisions)


if __name__ == "__main__":
    unittest.main()
