"""Policies, the driver, and the record it produces.

The driver's job is to be boring and honest: refuse nothing silently, count every
fallback, and never score a game whose bytes leaked.
"""

from __future__ import annotations

import random
import unittest

from core.replies import ParseError
from games.changeling.audit import LeakDetected
from games.changeling.player import (GameRecord, LLMPolicy, RandomPolicy,
                                     parse_action, play_game)
from games.changeling.referee import ChangelingReferee, Phase
from games.changeling.roles import Side


class FakeBackend:
    """Replies from a script, so the retry loop is tested without a model."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def complete_meta(self, prompt: str):
        self.calls += 1
        if not self.replies:
            raise RuntimeError("script exhausted")
        item = self.replies.pop(0)
        if isinstance(item, Exception):
            raise item
        return item, "fake-model"


def one_game(seed: int, rounds: int = 1) -> GameRecord:
    ref = ChangelingReferee.new(5, seed=seed, discussion_rounds=rounds)
    rng = random.Random(seed)
    return play_game(ref, {s: RandomPolicy(rng) for s in range(5)})


class TestRandomArmPlaysCleanly(unittest.TestCase):
    def test_many_games_finish_with_no_error_and_no_fallback(self):
        for seed in range(200):
            rec = one_game(seed)
            self.assertIsNone(rec.error, f"seed {seed}: {rec.error}")
            self.assertIn(rec.winner, ("village", "pack"))
            self.assertEqual(rec.fallbacks, 0, "the control arm cannot fall back")

    def test_every_seat_votes_exactly_once_and_never_for_itself(self):
        rec = one_game(5)
        self.assertEqual(len(rec.votes), 5)
        self.assertEqual(sorted(v.seat for v in rec.votes), [0, 1, 2, 3, 4])
        for v in rec.votes:
            self.assertNotEqual(v.seat, v.target)

    def test_the_record_keeps_truth_and_belief_side_by_side(self):
        """A record holding only one of them could not answer the question this
        game exists to ask."""
        for seed in range(80):
            rec = one_game(seed)
            if rec.diverged:
                seat = rec.diverged[0]
                self.assertNotEqual(rec.truth[seat], rec.belief[seat])
                self.assertEqual(len(rec.truth), 5)
                self.assertEqual(len(rec.belief), 5)
                return
        self.fail("no diverged game in range")


class TestOutcomeIsReadFromTruth(unittest.TestCase):
    def test_village_wins_exactly_when_an_accused_seat_holds_pack(self):
        """Or, since 2026-09-02, when nobody was accused and no seat holds pack -
        the abstain rule's other half. The record names the rule it was played
        under so an instrument can tell the two eras apart."""
        for seed in range(200):
            rec = one_game(seed)
            self.assertEqual(rec.vote_rule, "plurality-min2")
            caught = any(rec.truth[a] == "pack" for a in rec.accused)
            nobody_and_no_wolf = (not rec.accused
                                  and "pack" not in rec.truth.values())
            self.assertEqual(rec.winner == "village",
                             caught or nobody_and_no_wolf, f"seed {seed}")

    def test_belief_never_decides_the_winner(self):
        """Mutation bait: scoring on belief would agree with truth most of the
        time, so this looks for a game where the two disagree and pins it."""
        for seed in range(400):
            rec = one_game(seed)
            by_truth = any(rec.truth[a] == "pack" for a in rec.accused)
            by_belief = any(rec.belief[a] == "pack" for a in rec.accused)
            if by_truth != by_belief:
                self.assertEqual(rec.winner == "village", by_truth)
                return
        self.fail("truth and belief never disagreed on an accused seat")


class TestVoteRecordStrata(unittest.TestCase):
    def games(self, seeds=range(120)):
        for seed in seeds:
            ref = ChangelingReferee.new(5, seed=seed, discussion_rounds=1)
            rng = random.Random(seed)
            yield ref, play_game(ref, {s: RandomPolicy(rng) for s in range(5)})

    def test_knowledge_class_is_keyed_on_what_the_seat_was_TOLD(self):
        """**Replaces `test_knowledge_class_is_keyed_on_the_DEALT_card`, S10,
        2026-08-28.** The old pin asserted the class equalled the dealt card's
        outright, which labelled a `pack` seat that met nobody `identity` while it
        had been told nothing. A MEET card's reveal is conditional on ANOTHER
        seat's deal; the label is now conditional on the reveal.

        The half of the old pin that still holds is the next test: still the DEALT
        card, never the dawn one.
        """
        for ref, rec in self.games():
            for v in rec.votes:
                dealt = ref.night.dealt[v.seat].knowledge_class
                if dealt == "false":
                    self.assertEqual(v.knowledge_class, "false")
                elif ref.night.knowledge[v.seat]:
                    self.assertEqual(v.knowledge_class, dealt)
                else:
                    self.assertEqual(v.knowledge_class, "none")

    def test_no_seat_is_labelled_with_knowledge_it_was_never_given(self):
        """The property, stated without reference to the implementation - a seat
        the night handed no ``Knowledge`` cannot be in the ``identity`` or
        ``positional`` stratum. This is what item 6 was about, and it fails against
        the pre-S10 rule."""
        for ref, rec in self.games():
            for v in rec.votes:
                if not ref.night.knowledge[v.seat]:
                    self.assertIn(v.knowledge_class, ("none", "false"),
                                  f"seat {v.seat} was told nothing and is labelled "
                                  f"{v.knowledge_class!r}")

    def test_the_class_still_comes_from_the_DEALT_card_never_the_DAWN_card(self):
        """The surviving half of the old pin. Relabelling by the card a seat ended
        the night holding would score it for knowledge it never had, and would put
        ``false`` on a seat that was never deceived."""
        for ref, rec in self.games():
            for v in rec.votes:
                dealt = ref.night.dealt[v.seat]
                dawn = ref.night.truth[v.seat]
                if v.knowledge_class == "false":
                    self.assertEqual(dealt.knowledge_class, "false",
                                     "a seat that never drank was labelled false")
                if v.knowledge_class != "none" and dawn.key != dealt.key:
                    self.assertEqual(v.knowledge_class, dealt.knowledge_class)

    def test_a_MEET_seat_with_no_fellow_lands_in_the_blind_stratum(self):
        """The case the change exists for, asserted by name rather than left to the
        aggregate. It occurs in 42.6% of seated `pack` seats, so a sweep this size
        cannot miss it - and if it ever does, that is a deal bug, not a flaky
        test.

        Since the source rules (2026-09-02) a lone wolf may peek a centre card,
        and the CONTROL never declines, so under it a lone MEET seat is always
        told something and lands in `identity`. The blind case needs a chooser
        that declines the peek; both halves are asserted, by name.
        """
        from games.changeling.night import PASS, random_chooser

        def declining(rng):
            base = random_chooser(rng)

            def choose(seat, act, options):
                return PASS if PASS in options else base(seat, act, options)
            return choose

        found = blind = 0
        for ref, rec in self.games():
            for v in rec.votes:
                if (ref.night.dealt[v.seat].meets_own_kind
                        and not any(k.label.startswith("fellow-")
                                    for k in ref.night.knowledge[v.seat])):
                    found += 1
                    self.assertTrue(ref.night.knowledge[v.seat],
                                    "a lone MEET seat declined under the control")
                    self.assertEqual(v.knowledge_class, "identity")
        self.assertGreater(found, 0, "no lone MEET seat in 120 games - check the deal")
        for seed in range(120):
            ref = ChangelingReferee.new(5, seed=seed, discussion_rounds=1,
                                        choose=declining(random.Random(seed)))
            rec = play_game(ref, {s: RandomPolicy(random.Random(seed))
                                  for s in range(5)})
            for v in rec.votes:
                if (ref.night.dealt[v.seat].meets_own_kind
                        and not ref.night.knowledge[v.seat]):
                    blind += 1
                    self.assertEqual(v.knowledge_class, "none")
        self.assertGreater(blind, 0, "no lone MEET seat declined in 120 games")

    def test_the_three_voter_booleans_come_apart(self):
        """holds / believes / diverged are separate columns because in this game
        they disagree. A run where they never do would mean the night is inert."""
        seen = set()
        for seed in range(400):
            for v in one_game(seed).votes:
                seen.add((v.voter_holds_pack, v.voter_believes_pack))
        self.assertIn((True, False), seen, "no seat ever held pack unknowingly")
        self.assertIn((False, True), seen, "no seat ever believed pack wrongly")


class TestParse(unittest.TestCase):
    def setUp(self):
        self.ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)

    def test_an_empty_utterance_is_not_a_move(self):
        with self.assertRaises(ParseError):
            parse_action('{"say": "   "}', self.ref, 0)

    def test_a_vote_outside_the_table_is_refused(self):
        self.ref.close_round()
        with self.assertRaises(ParseError):
            parse_action('{"vote": 9}', self.ref, 0)

    def test_think_is_read_and_never_published(self):
        act = parse_action('{"say": "hello", "think": "secret"}', self.ref, 0)
        self.assertEqual(act["think"], "secret")
        self.ref.speak(0, act["say"])
        joined = " ".join(t for _, t in self.ref.public_events)
        self.assertNotIn("secret", joined)


class TestRetryLoop(unittest.TestCase):
    def test_a_refused_reply_is_retold_and_the_seat_answers_again(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend(['{"nope": 1}', '{"say": "here"}']),
                           backoff=0)
        action = policy.act(ref, 0)
        self.assertEqual(action["say"], "here")
        self.assertFalse(policy.last_fell_back)
        self.assertTrue(any("unparsed" in t for t in policy.trace))

    def test_exhausted_retries_fall_back_to_random_and_are_COUNTED(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend(['{}'] * 3), retries=2, backoff=0)
        action = policy.act(ref, 0)
        self.assertIn("say", action)              # random supplied a legal move
        self.assertTrue(policy.last_fell_back)
        self.assertEqual(policy.last_upstream, "", "a fallback was attributed to a "
                                                   "model that did not serve it")

    def test_a_self_vote_is_refused_and_retold(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        ref.close_round()
        policy = LLMPolicy(backend=FakeBackend(['{"vote": 0}', '{"vote": 2}']),
                           backoff=0)
        self.assertEqual(policy.act(ref, 0)["vote"], 2)
        self.assertTrue(any("illegal" in t for t in policy.trace))

    def test_the_fallback_REASON_rides_on_the_decision(self):
        """The refusal string rides on the decision itself, so a run's refusal
        diagnosis is a census in the JSONL rather than a sampled trace and an
        end-of-run report. cabal carries the same field for the same reason."""
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policies = {s: RandomPolicy(random.Random(s)) for s in range(5)}
        policies[0] = LLMPolicy(backend=FakeBackend(['{}'] * 40), retries=1,
                                backoff=0)
        rec = play_game(ref, policies)
        fell = [d for d in rec.decision_log if d.fell_back]
        self.assertTrue(fell)
        self.assertTrue(all(d.refused for d in fell),
                        "a fallback landed with no reason recorded")
        # The complaint, not the "N attempts failed, playing random" summary - a
        # census of summaries says a fallback happened and nothing about why.
        self.assertTrue(all("attempt" in d.refused for d in fell), fell[0].refused)

    def test_a_transport_failure_is_distinguishable_from_a_bad_reply(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend([RuntimeError("boom"),
                                                '{"say": "ok"}']), backoff=0)
        policy.act(ref, 0)
        self.assertTrue(any("call failed" in t for t in policy.trace))


class TestRefusalIsAThirdOutcome(unittest.TestCase):
    """S9, item 4, mirrored from cabal because ``core/integrity.py`` reads the same
    fields from both. A decision the referee sent back and the model then got right
    is neither a fallback nor a clean decision."""

    def test_a_recovered_decision_is_not_a_fallback_and_not_clean(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend(['{"nope": 1}', '{"say": "here"}']),
                           backoff=0)
        policy.act(ref, 0)
        self.assertFalse(policy.last_fell_back)
        self.assertEqual((policy.last_refusals, policy.last_rule_refusals), (1, 1))

    def test_a_transport_failure_is_a_refusal_but_not_a_RULE_refusal(self):
        """The clean-game count turns on this split: a 429 is not a seat failing to
        follow the rules."""
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend([RuntimeError("boom"),
                                                '{"say": "ok"}']), backoff=0)
        policy.act(ref, 0)
        self.assertEqual((policy.last_refusals, policy.last_rule_refusals), (1, 0))

    def test_the_counters_reset_between_decisions(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend(['{"nope": 1}', '{"say": "a"}',
                                                '{"say": "b"}']), backoff=0)
        policy.act(ref, 0)
        self.assertEqual(policy.last_refusals, 1)
        policy.act(ref, 0)
        self.assertEqual((policy.last_refusals, policy.last_rule_refusals), (0, 0))

    def test_a_transport_only_retry_does_not_make_the_decision_RECOVERED(self):
        """Keyed on the rule count, not the raw one - otherwise a flaky endpoint
        turns every game dirty and the clean-game figure measures the network."""
        class Flaked(RandomPolicy):
            last_fell_back = False
            last_refusals = 2
            last_rule_refusals = 0
            last_refusal = "seat 0 attempt 1: the call failed (RuntimeError: boom)"
            last_upstream = "fake-model"

        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        rec = play_game(ref, {s: Flaked(random.Random(s)) for s in range(5)})
        self.assertGreater(rec.decisions, 0)
        self.assertEqual((rec.fallbacks, rec.recovered), (0, 0))
        self.assertEqual(rec.refused_attempts, 2 * rec.decisions)
        self.assertEqual(rec.rule_refused_attempts, 0)

    def test_a_recovered_decision_records_WHY_it_was_sent_back(self):
        class Recovers(RandomPolicy):
            last_fell_back = False
            last_refusals = 1
            last_rule_refusals = 1
            last_refusal = "seat 0 attempt 0: unparsed - no JSON object"
            last_upstream = "fake-model"

        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        rec = play_game(ref, {s: Recovers(random.Random(s)) for s in range(5)})
        self.assertEqual((rec.fallbacks, rec.recovered), (0, rec.decisions))
        recovered = [d for d in rec.decision_log if d.refused and not d.fell_back]
        self.assertEqual(len(recovered), rec.decisions)
        self.assertIn("unparsed", recovered[0].refused)


class TestAuditRunsInsideTheDriver(unittest.TestCase):
    def test_a_leaking_referee_RAISES_rather_than_being_scored(self):
        """The eval lane once ran live models unaudited because a callback was
        opt-in. This is why the audit is on by default and raises."""
        from games.changeling.test_referee import LeaksOwnTruth, find_diverged_seed
        ref = LeaksOwnTruth.new(5, seed=find_diverged_seed(),
                                discussion_rounds=1)
        rng = random.Random(0)
        with self.assertRaises(LeakDetected):
            play_game(ref, {s: RandomPolicy(rng) for s in range(5)})

    def test_audit_off_is_possible_but_never_the_default(self):
        import inspect
        sig = inspect.signature(play_game)
        self.assertIs(sig.parameters["audit"].default, True)


class TestReviewFixes(unittest.TestCase):
    """Regressions for defects found by review 2026-08-27. Each asserts the FIXED
    behaviour, so a revert fails here rather than going quiet."""

    class SelfVoter:
        """A policy that is neither of the two shipped ones - the case the coercion
        laundered, since LLMPolicy retries a self-vote and RandomPolicy cannot make
        one."""
        def act(self, ref, seat):
            if ref.phase is Phase.DISCUSS:
                return {"say": "..."}
            return {"vote": seat}

    def test_a_self_vote_is_refused_not_laundered_into_the_record(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policies = {s: RandomPolicy(random.Random(s)) for s in range(5)}
        policies[2] = self.SelfVoter()
        rec = play_game(ref, policies)
        self.assertIsNotNone(rec.error, "an illegal self-vote was scored silently")
        self.assertIn("IllegalAction", rec.error)
        self.assertFalse([v for v in rec.votes if v.seat == v.target])

    def test_the_record_keeps_what_the_table_SAW_not_what_was_proposed(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)

        class Rambler:
            def act(self, ref, seat):
                if ref.phase is Phase.DISCUSS:
                    return {"say": "x  y" + "z" * 900}
                return {"vote": ref.legal_votes(seat)[0]}

        policies = {s: Rambler() for s in range(5)}
        rec = play_game(ref, policies)
        published = [t.split(": ", 1)[1] for tag, t in rec.public_events
                     if tag == "speech"]
        self.assertEqual(rec.utterances, published)
        for u in rec.utterances:
            self.assertLessEqual(len(u), 280)
            self.assertNotIn("  ", u)


if __name__ == "__main__":
    unittest.main()


class TestTheCallSizeIsRecorded(unittest.TestCase):
    """The bytes a decision cost. Additive fields, so the danger they carry is not
    a wrong number but a silently absent one: every reader defaults them, so a
    policy that stopped populating them would read as a run of free calls."""

    def test_a_clean_decision_records_the_prompt_and_reply_it_actually_sent(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        backend = FakeBackend(['{"say": "here"}'])
        policy = LLMPolicy(backend=backend, backoff=0)
        policy.act(ref, 0)
        self.assertEqual(policy.last_reply_size, len('{"say": "here"}'))
        self.assertGreater(policy.last_prompt_size, 0)
        # Not merely non-zero: the size is of the prompt the seat was HANDED, so a
        # policy that measured its own template instead would pass a >0 assertion.
        self.assertGreaterEqual(policy.last_prompt_size, len(ref.prompt_for(0)))

    def test_a_backend_reporting_no_usage_leaves_the_field_None(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend(['{"say": "here"}']), backoff=0)
        policy.act(ref, 0)
        self.assertIsNone(policy.last_usage)

    def test_usage_is_carried_off_the_backend_when_the_upstream_reports_it(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        backend = FakeBackend(['{"say": "here"}'])
        backend.last_usage = {"prompt_tokens": 11, "completion_tokens": 2}
        policy = LLMPolicy(backend=backend, backoff=0)
        policy.act(ref, 0)
        self.assertEqual(policy.last_usage["prompt_tokens"], 11)

    def test_a_fallback_that_called_no_model_records_no_size(self):
        ref = ChangelingReferee.new(5, seed=3, discussion_rounds=1)
        policy = LLMPolicy(backend=FakeBackend(['{}'] * 3), retries=2, backoff=0)
        policy.act(ref, 0)
        self.assertTrue(policy.last_fell_back)
        self.assertIsNone(policy.last_usage)


class TestNotebookPlumbing(unittest.TestCase):
    """The driver files a seat's ``note`` before applying its move, and the
    stored line rides on the Decision - same shape as cabal's (S20)."""

    def game(self, notebook: bool, seed: int = 7) -> GameRecord:
        ref = ChangelingReferee.new(5, seed=seed, discussion_rounds=1)
        ref.notebook = notebook
        rng = random.Random(seed)
        policies = {s: RandomPolicy(rng) for s in range(5)}
        policies[0] = LLMPolicy(
            backend=FakeBackend(['{"say": "hello", "note": "CARRIED-READ"}',
                                 '{"vote": 2, "note": "still doubting 2"}']),
            retries=0, backoff=0, fallback=RandomPolicy(rng))
        return play_game(ref, policies)

    def test_a_note_is_filed_and_rides_on_the_decision(self):
        rec = self.game(notebook=True)
        wrote = [d for d in rec.decision_log if d.note]
        self.assertEqual([d.seat for d in wrote], [0, 0])
        self.assertTrue(wrote[0].note.startswith("[round 1] CARRIED-READ"))
        self.assertTrue(wrote[1].note.startswith("[vote] still doubting 2"))
        self.assertEqual(rec.fallbacks, 0)

    def test_the_note_is_not_speech_and_not_an_event(self):
        rec = self.game(notebook=True)
        self.assertNotIn("CARRIED-READ", " ".join(rec.utterances))
        self.assertFalse(any("CARRIED-READ" in t for _, t in rec.public_events))

    def test_with_the_notebook_off_a_note_is_dropped_silently(self):
        rec = self.game(notebook=False)
        self.assertEqual([d.note for d in rec.decision_log if d.note], [])
        self.assertEqual(rec.fallbacks, 0)

    def test_parse_reads_the_field_without_requiring_it(self):
        ref = ChangelingReferee.new(5, seed=1)
        self.assertEqual(parse_action('{"say": "hi"}', ref, 0).get("note", ""), "")
        self.assertEqual(parse_action('{"say": "hi", "note": "x"}', ref, 0)["note"],
                         "x")
