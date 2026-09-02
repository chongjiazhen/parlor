"""The day, and gate #1 for a game where a seat's own card is a secret from it.

The audit tests here are built as deliberately leaky referees rather than as file
mutations, so the check that the gate has teeth is permanent: a later refactor that
quietly makes the audit vacuous fails these instead of passing them.
"""

from __future__ import annotations

import random
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from core.observability import Knowledge
from games.changeling.audit import leak_audit
from games.changeling.night import PASS, centre_ref, resolve_night
from games.changeling.referee import ChangelingReferee, IllegalAction, Phase
from games.changeling.roles import (ALL_CARDS, BYSTANDER, DECEIVED, KINDRED,
                                    PACK, SETUP_5,
                                    SPOTTER, SWAPPER, SWITCHER, THEME_FOLK,
                                    THEME_PLAIN, WAKER, Act, Setup, Side, THEMES)
from games.changeling.test_night import scripted as scripted_choice


def find_diverged_seed(limit: int = 200) -> int:
    """A seed whose night actually diverged somebody. Tests about divergence must
    run on a game that has some, or they pass on the empty set."""
    for seed in range(limit):
        ref = ChangelingReferee.new(5, seed=seed)
        if ref.night.diverged():
            return seed
    raise AssertionError("no diverged night in range - the night engine is broken")


class LeaksOwnTruth(ChangelingReferee):
    """The bug this rung exists to catch: a referee that renders what a seat HOLDS
    where its belief was due. Passes every `cabal`-shaped test."""

    def self_line(self, seat: int) -> str:
        card = self.holds(seat)
        return (f"You are seat {seat}. You were dealt the "
                f"{self.theme.card_names[card.key]} "
                f"({self.theme.side_names[card.side]}).")


class RefreshesOwnStaleReveal(ChangelingReferee):
    """The self-leak in the THIRD person: a referee that restates a seat's own
    night reveal as dawn truth instead of as history.

    The plausible bug, not a contrived one - ``_knowledge_line`` already writes
    "Seat 4 held the X." into seat 4's own render, because ``TAKE`` and ``WAKE``
    record a ``Knowledge`` about the acting seat itself. Refreshing that label to
    current truth is a one-word edit and leaks the seat's dawn card back to it.
    """

    def _knowledge_line(self, k):
        if k.label != "switched" and k.seat >= 0 and not k.label.startswith("fellow-"):
            return "  - " + self.reveal_forms(k.seat, self.holds(k.seat).key)[0]
        return super()._knowledge_line(k)


class LeaksAnotherSeat(ChangelingReferee):
    """A referee that names a seat's dawn card in a reveal nobody was entitled to."""

    def seat_lines(self, seat: int, include_speech: bool = True) -> str:
        base = super().seat_lines(seat, include_speech)
        victim = (seat + 1) % self.n
        return base + "\n  - " + self.reveal_forms(victim, self.holds(victim).key)[0]


class LeaksACentreCard(ChangelingReferee):
    """A referee that names a dawn centre card in every seat's render.

    The centre is referee-side unless the night showed a seat a slot, and this
    rung now has two cards that can - the spotter's pair and the lone wolf's one.
    So the centre needs the same teeth the seat scans have: a referee that
    volunteers a face-down card must be caught, or the entitlement the peek is
    granted under is a comment.
    """

    def seat_lines(self, seat: int, include_speech: bool = True) -> str:
        base = super().seat_lines(seat, include_speech)
        return base + "\n" + self._knowledge_line(
            Knowledge(centre_ref(0), self.night.centre[0].key))


class NamesACentreCardInTheAsk(ChangelingReferee):
    """A referee that puts a face-down card into the QUESTION rather than into the
    context. The ask is bytes leaving for the model like any other, and it is
    scanned separately because ``seat_lines`` never sees it."""

    def ask(self, seat: int) -> str:
        return (super().ask(seat) + " "
                + self.centre_reveal_forms(0, self.night.centre[0].key)[0])


class TestPreambleIsSeatInvariant(unittest.TestCase):
    """The preamble names every card in the deck, so it is excluded from the audit.
    That exclusion is only sound while it is identical for every seat."""

    def test_every_seat_gets_byte_identical_preamble(self):
        ref = ChangelingReferee.new(5, seed=find_diverged_seed())
        texts = {ref.preamble() for s in range(ref.n)}
        self.assertEqual(len(texts), 1)

    def test_preamble_does_not_mention_any_seat_number(self):
        """A seat fact interpolated in here would ride straight past the audit."""
        ref = ChangelingReferee.new(5, seed=3)
        self.assertNotIn("Seat ", ref.preamble())
        self.assertNotIn("You are", ref.preamble())


class TestThemedCentre(unittest.TestCase):
    """The face-down pile is the one piece of furniture a skin renames, and it is
    named in three different places: the deck listing's power clauses, the
    face-down line under them, and a centre reveal in a seat's own night. A skin
    that renames two of the three describes two different tables."""

    SKINNED = replace(THEME_FOLK, name="test-centre", centre_name="sideboard")

    def test_the_shipping_skins_render_the_bytes_they_rendered_before(self):
        """Adding the field must not move the default face - a preamble edit is a
        prompt edit, and changeling has a 200-game run queued on this one."""
        for theme in (THEME_FOLK, THEME_PLAIN):
            ref = ChangelingReferee.new(5, seed=3, theme=theme)
            text = ref.preamble()
            self.assertIn("in hands or in the centre,", text)
            self.assertIn("lie face down in the centre and belong to nobody.", text)
            self.assertIn("or at two centre cards", text)
            self.assertIn("for a centre card without looking", text)

    def test_a_renamed_centre_reaches_every_place_the_word_appears(self):
        """The guard that earns its keep: it fails on a place missed today and on
        a place added tomorrow, which no amount of reading the renderer catches."""
        for seed in range(30):
            ref = ChangelingReferee.new(5, seed=seed, theme=self.SKINNED)
            for seat in range(ref.n):
                rendered = ref.render_context(seat)
                self.assertNotIn("centre", rendered.lower(),
                                 f"seed {seed}, seat {seat} still says centre")
                self.assertIn("sideboard", rendered.lower())

    def test_a_centre_reveal_is_rendered_in_the_skin_s_word(self):
        """Driven directly, because a spotter that looked at the centre is not in
        every deal and a sweep that silently never hit one would pass empty."""
        ref = ChangelingReferee.new(5, seed=3, theme=self.SKINNED)
        line = ref._knowledge_line(Knowledge(centre_ref(0), "pack"))
        self.assertIn("Sideboard card 1 is the", line)


class TestExpansionDeck(unittest.TestCase):
    """The expansion cards against the referee, not just the night. `SETUP_5` deals
    neither, so without these they are resolved code nobody renders."""

    DECK = (PACK, PACK, KINDRED, KINDRED, WAKER, SPOTTER, SWITCHER, BYSTANDER)

    def setup(self, n=5):
        return Setup(n=n, deck=self.DECK, centre=len(self.DECK) - n)

    def ref_from(self, seats, centre, script=None):
        setup = Setup(n=len(seats), deck=tuple(seats) + tuple(centre),
                      centre=len(centre), require_seated_pack=False)
        night = resolve_night(setup, random.Random(0),
                              scripted_choice(script or {}),
                              dealt=dict(enumerate(seats)), centre=list(centre))
        return ChangelingReferee(setup=setup, night=night)

    def test_a_kindred_reveal_goes_stale_without_becoming_a_leak(self):
        """A wolf is moved into the partner's seat. Two things must both hold, and
        they pull opposite ways: the stale reveal is still rendered, because a
        reveal that has stopped being true is this game's whole subject and the
        seat is entitled to have been told it - while the audit stops counting that
        seat as entitled, and nothing in seat 0's context says what seat 1 now is.
        """
        ref = self.ref_from(
            seats=(KINDRED, KINDRED, SWITCHER, PACK),
            centre=(BYSTANDER,),
            script={Act.MEET: PASS, Act.SWITCH: ("seats", (1, 3))})
        rendered = ref.render_context(0)
        self.assertIs(ref.holds(1).side, Side.PACK)
        self.assertIn("Seat 1 woke when you did", rendered)   # still said
        self.assertNotIn(1, ref.entitled_seats(0))            # no longer true
        for term in ref.secret_terms()[1]:                    # and never betrayed
            self.assertNotIn(term, rendered)
        self.assertEqual(leak_audit(ref), [])

    def test_a_kindred_pair_still_together_is_restated(self):
        """The other half, so the test above cannot pass by the referee having
        gone silent about kindred altogether."""
        ref = self.ref_from(seats=(KINDRED, KINDRED, PACK, BYSTANDER),
                            centre=(SWITCHER,), script={Act.MEET: PASS})
        self.assertIn(1, ref.entitled_seats(0))
        self.assertIn("Seat 1 woke when you did", ref.render_context(0))

    def test_each_meeting_kind_says_its_own_sentence(self):
        """The collision that produced a real leak on seed 12 the day the second
        meeting card landed: a stale village reveal was byte-identical to the
        sentence that betrays a wolf moved into that seat, and the audit called it.
        Two kinds, two sentences, checked in every skin - the invariant's remedy is
        to rename, so this is the rename staying done."""
        for name, theme in THEMES.items():
            ref = ChangelingReferee(setup=SETUP_5, theme=theme,
                                    night=resolve_night(SETUP_5, random.Random(0)))
            meeting = [c for c in ALL_CARDS if c.meets_own_kind]
            self.assertGreater(len(meeting), 1, "nothing to collide")
            said = [ref.reveal_forms(3, c.key)[1] for c in meeting]
            self.assertEqual(len(set(said)), len(said), f"{name}: {said}")

    def test_gate_one_holds_over_deals_that_use_every_expansion_card(self):
        for seed in range(40):
            setup = self.setup()
            night = resolve_night(setup, random.Random(seed))
            ref = ChangelingReferee(setup=setup, night=night)
            self.assertEqual(leak_audit(ref), [], f"leak on seed {seed}")

    def test_a_waker_is_entitled_to_its_own_dawn_card(self):
        """It looked last, so belief and truth agree and the seat may be told. The
        `deceived` in the same deck must stay un-entitled, which is what keeps this
        from being "the audit stopped checking"."""
        seen_waker = seen_diverged = False
        for seed in range(60):
            setup = self.setup()
            night = resolve_night(setup, random.Random(seed))
            ref = ChangelingReferee(setup=setup, night=night)
            for seat in range(ref.n):
                if night.dealt[seat].key == "waker":
                    seen_waker = True
                    self.assertEqual(ref.believes(seat).key, ref.holds(seat).key)
                    self.assertIn(seat, ref.entitled_seats(seat))
                elif ref.believes(seat).key != ref.holds(seat).key:
                    seen_diverged = True
                    self.assertNotIn(seat, ref.entitled_seats(seat))
        self.assertTrue(seen_waker and seen_diverged, "the sweep proved nothing")


class TestSeatSeesBeliefNotTruth(unittest.TestCase):
    def setUp(self):
        self.ref = ChangelingReferee.new(5, seed=find_diverged_seed())
        self.diverged = sorted(self.ref.night.diverged())

    def test_the_game_under_test_actually_has_a_diverged_seat(self):
        """The control: every assertion below is vacuous without one."""
        self.assertTrue(self.diverged)

    def test_seat_view_renders_the_believed_card(self):
        for seat in self.diverged:
            view = self.ref.seat_view(seat)
            believed = self.ref.theme.card_names[self.ref.believes(seat).key]
            held = self.ref.theme.card_names[self.ref.holds(seat).key]
            self.assertEqual(view.own_role, believed)
            self.assertNotEqual(view.own_role, held)

    def test_self_line_names_the_dealt_card_not_post_night_belief(self):
        """A night reveal may replace belief, but cannot rewrite what was dealt."""
        for seed in range(200):
            ref = ChangelingReferee.new(5, seed=seed)
            for seat in range(ref.n):
                dealt = ref.night.dealt[seat]
                believed = ref.believes(seat)
                if dealt.key == believed.key:
                    continue
                line = ref.self_line(seat)
                self.assertEqual(
                    line,
                    f"You are seat {seat}. You were dealt the "
                    f"{ref.theme.card_names[dealt.key]} "
                    f"({ref.theme.side_names[dealt.side]}).")
                return
        self.fail("no seat learned a post-night self-belief in 200 deals")

    def test_a_diverged_seat_is_told_a_side_it_may_not_win_with(self):
        for seat in self.diverged:
            if self.ref.believes(seat).side is not self.ref.holds(seat).side:
                view = self.ref.seat_view(seat)
                self.assertEqual(
                    view.own_team,
                    self.ref.theme.side_names[self.ref.believes(seat).side])
                break


class TestGateOne(unittest.TestCase):
    def test_no_leak_in_any_seat_across_many_deals(self):
        for seed in range(200):
            ref = ChangelingReferee.new(5, seed=seed)
            self.assertEqual(ref.audit_all(), {}, f"seed {seed} leaked")

    def test_the_audit_catches_a_referee_that_renders_truth_to_a_seat(self):
        """Without this the clean sweep above proves only that nothing is rendered
        at all. A leaky referee MUST be caught, or the gate is decoration."""
        seed = find_diverged_seed()
        leaky = LeaksOwnTruth.new(5, seed=seed)
        # Skip games where the leak is invisible because belief and truth agree for
        # every seat - there the leaky renderer is accidentally correct.
        self.assertTrue(leaky.night.diverged())
        caught = leaky.audit_all()
        self.assertTrue(caught, "a referee rendering dawn truth passed the audit")
        for seat in leaky.night.diverged():
            self.assertIn(seat, caught)

    def test_the_audit_catches_a_self_leak_in_the_third_person(self):
        """The first scan used to exclude the viewer, so a leak ABOUT a seat written
        INTO that seat's own render had no scan looking for it. Measured when the
        exclusion was there: 470 leaks over 15000 seat-games, none caught."""
        caught = 0
        for seed in range(200):
            leaky = RefreshesOwnStaleReveal.new(5, seed=seed)
            for seat, leaks in leaky.audit_all().items():
                if any(s == seat for s, _ in leaks):
                    caught += 1
        self.assertTrue(caught, "a refreshed self-reveal passed the audit")

    def test_the_honest_referee_is_silent_under_the_same_scan(self):
        """The other half of the mutation check: the scan that catches the mutant
        above must not fire on the shipping renderer, or it is noise rather than a
        gate. `test_no_leak_in_any_seat_across_many_deals` sweeps this too; this
        names the self case so a regression says which half broke."""
        for seed in range(200):
            ref = ChangelingReferee.new(5, seed=seed)
            for seat in range(ref.n):
                self.assertEqual(
                    [t for s, t in ref.audit(seat) if s == seat], [],
                    f"seed {seed} seat {seat} reported itself")

    def test_a_seat_still_holding_what_it_was_dealt_is_not_a_self_leak(self):
        """The state the second scan's ``dealt.key != held.key`` guard excludes, and
        the reason it is not a bypass: with the dealt and dawn cards the same card,
        a referee rendering the deal and one rendering dawn truth write the same
        bytes, so nothing distinguishes them and there is nothing to catch."""
        found = 0
        for seed in range(400):
            ref = ChangelingReferee.new(5, seed=seed)
            leaky = LeaksOwnTruth.new(5, seed=seed)
            for seat in range(ref.n):
                if seat in ref.entitled_seats(seat):
                    continue
                if ref.night.dealt[seat].key != ref.holds(seat).key:
                    continue
                found += 1
                self.assertEqual(ref.self_line(seat), leaky.self_line(seat))
                self.assertEqual(ref.audit(seat), [])
        self.assertTrue(found, "no diverged seat held its own deal in 400 games")

    def test_the_audit_catches_an_unentitled_reveal_about_another_seat(self):
        leaky = LeaksAnotherSeat.new(5, seed=7)
        self.assertTrue(leaky.audit_all(),
                        "an unentitled third-party reveal passed the audit")

    def test_a_stale_reveal_does_not_confer_entitlement(self):
        """The spotter read a card that has since moved. It may keep believing it;
        the referee may not restate it as a fact about the seat's dawn card."""
        for seed in range(200):
            ref = ChangelingReferee.new(5, seed=seed)
            for viewer in range(ref.n):
                for k in ref.entitled_knowledge(viewer):
                    if k.seat < 0 or k.label in ("switched", "fellow-pack"):
                        continue
                    if k.label != ref.holds(k.seat).key:
                        self.assertNotIn(k.seat, ref.entitled_seats(viewer))
                        return
        self.fail("no stale reveal found in range - widen the search")

    def test_every_knowledge_line_is_a_known_reveal_form(self):
        """The structural guarantee behind matching on associations instead of bare
        card names: a phrasing written outside ``reveal_forms`` would tie a seat to
        a card in bytes the audit never searches. This fails when that happens."""
        for seed in range(200):
            ref = ChangelingReferee.new(5, seed=seed)
            for viewer in range(ref.n):
                for k in ref.entitled_knowledge(viewer):
                    line = ref._knowledge_line(k).strip()[2:].strip()
                    if k.seat < 0 or k.label == "switched":
                        continue           # centre and positional name no seat-card
                    key = "pack" if k.label == "fellow-pack" else k.label
                    self.assertIn(line, ref.reveal_forms(k.seat, key),
                                  f"seed {seed}: {line!r} is outside reveal_forms")


class TestNightIsNotInThePublicRecord(unittest.TestCase):
    def test_events_never_tie_a_seat_to_a_card(self):
        """The card multiset is public, so an event naming who acted would identify
        roles by elimination."""
        for seed in range(100):
            ref = ChangelingReferee.new(5, seed=seed)
            events = " ".join(t for tag, t in ref.public_events if tag == "event")
            for seat in range(ref.n):
                for key in ("pack", "spotter", "swapper", "switcher", "deceived",
                            "bystander"):
                    for form in ref.reveal_forms(seat, key):
                        self.assertNotIn(form, events)


class TestDay(unittest.TestCase):
    def setUp(self):
        self.ref = ChangelingReferee.new(5, seed=11, discussion_rounds=1)

    def test_speech_is_published_and_capped(self):
        self.ref.speak(0, "x" * 900)
        said = [t for tag, t in self.ref.public_events if tag == "speech"][0]
        self.assertLessEqual(len(said), 280 + len("Seat 0: "))

    def test_discussion_closes_into_the_vote(self):
        self.assertIs(self.ref.phase, Phase.DISCUSS)
        self.ref.close_round()
        self.assertIs(self.ref.phase, Phase.VOTE)

    def test_a_seat_may_not_point_at_itself(self):
        self.ref.close_round()
        with self.assertRaises(IllegalAction):
            self.ref.cast(2, 2)

    def test_a_seat_may_not_vote_twice(self):
        self.ref.close_round()
        self.ref.cast(2, 3)
        with self.assertRaises(IllegalAction):
            self.ref.cast(2, 4)

    def test_voting_before_the_vote_phase_is_refused(self):
        with self.assertRaises(IllegalAction):
            self.ref.cast(0, 1)

    def test_nothing_is_published_until_every_seat_has_cast(self):
        """Votes are simultaneous. A seat reading the tally mid-vote is playing a
        different game from the one the rules describe."""
        self.ref.close_round()
        for seat in range(4):
            self.ref.cast(seat, (seat + 1) % 5)
            joined = " ".join(t for _, t in self.ref.public_events)
            self.assertNotIn("Votes:", joined)
        self.ref.cast(4, 0)
        joined = " ".join(t for _, t in self.ref.public_events)
        self.assertIn("Votes:", joined)


class TestOutcomeReadsTruth(unittest.TestCase):
    def all_point_at(self, ref, target: int) -> None:
        ref.close_round()
        for seat in range(ref.n):
            ref.cast(seat, target if seat != target else (target + 1) % ref.n)

    def test_accusing_a_seat_that_HOLDS_pack_wins_for_the_village(self):
        ref = ChangelingReferee.new(5, seed=4, discussion_rounds=1)
        wolf = next(s for s in range(5) if ref.holds(s).side is Side.PACK)
        self.all_point_at(ref, wolf)
        self.assertEqual(ref.winner, Side.VILLAGE.value)

    def test_a_seat_that_only_BELIEVES_pack_does_not_satisfy_the_village(self):
        """The thesis, at the scoring end: a seat playing the day as a wolf, whose
        card was taken before dawn, is not a wolf and accusing it loses."""
        for seed in range(400):
            ref = ChangelingReferee.new(5, seed=seed, discussion_rounds=1)
            fakes = [s for s in range(5)
                     if ref.believes(s).side is Side.PACK
                     and ref.holds(s).side is not Side.PACK]
            if not fakes:
                continue
            self.all_point_at(ref, fakes[0])
            self.assertEqual(ref.winner, Side.PACK.value)
            return
        self.fail("no seat believed pack while holding something else in range")

    def test_a_tie_accuses_every_tied_seat(self):
        ref = ChangelingReferee.new(5, seed=9, discussion_rounds=1)
        ref.close_round()
        for seat, target in {0: 1, 1: 0, 2: 1, 3: 0, 4: 2}.items():
            ref.cast(seat, target)
        self.assertEqual(ref.accused, (0, 1))

    def test_no_seat_above_one_vote_accuses_nobody_and_the_pack_wins(self):
        """The source's abstain rule, added 2026-09-02: a vote where no seat
        collects more than one finger kills nobody. With a wolf seated at dawn
        that is a pack win - not five accusations and a near-certain village
        win, which is what taking the max of a flat tally produced."""
        for seed in range(200):
            ref = ChangelingReferee.new(5, seed=seed, discussion_rounds=1)
            if not any(ref.holds(s).side is Side.PACK for s in range(5)):
                continue
            ref.close_round()
            for seat in range(5):
                ref.cast(seat, (seat + 1) % 5)
            self.assertEqual(ref.accused, ())
            self.assertEqual(ref.winner, Side.PACK.value)
            return
        self.fail("no seed in range seated a wolf at dawn")

    def test_no_seat_above_one_vote_with_no_dawn_wolf_is_a_village_win(self):
        """The other half of the same rule: when the night moved every wolf
        into the centre, the village wins by killing nobody. Before 2026-09-02
        these 2.7% of games were unwinnable and excluded from the denominator."""
        for seed in range(4000):
            ref = ChangelingReferee.new(5, seed=seed, discussion_rounds=1)
            if any(ref.holds(s).side is Side.PACK for s in range(5)):
                continue
            ref.close_round()
            for seat in range(5):
                ref.cast(seat, (seat + 1) % 5)
            self.assertEqual(ref.accused, ())
            self.assertEqual(ref.winner, Side.VILLAGE.value)
            return
        self.fail("no seed in range left the centre holding both wolves")

    def test_the_reveal_lands_referee_side_only(self):
        ref = ChangelingReferee.new(5, seed=4, discussion_rounds=1)
        wolf = next(s for s in range(5) if ref.holds(s).side is Side.PACK)
        self.all_point_at(ref, wolf)
        self.assertTrue(any("dawn truth" in line for line in ref.referee_log))
        joined = " ".join(t for _, t in ref.public_events)
        self.assertNotIn("dawn truth", joined)

    def test_transcript_sidecar_matches_referee_log_and_stays_out_of_prompts(self):
        """Break caught: omitting a log write, buffering it, or reading it into a
        seat render makes observer output disagree with referee state or leaks it."""
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "referee.log"
            path.write_text("prior game\n", encoding="utf-8")
            with ChangelingReferee.new(5, seed=4, discussion_rounds=1,
                                       transcript_path=path) as ref:
                self.assertEqual(path.read_text(encoding="utf-8").splitlines(),
                                 ["prior game", *ref.referee_log])
                for seat in range(ref.n):
                    prompt = ref.prompt_for(seat)
                    for line in ref.referee_log:
                        self.assertNotIn(line, prompt)
                wolf = next(s for s in range(5) if ref.holds(s).side is Side.PACK)
                self.all_point_at(ref, wolf)
                lines = path.read_text(encoding="utf-8").splitlines()
                self.assertEqual(lines, ["prior game", *ref.referee_log])

    def test_a_failure_inside_the_sidecar_block_is_not_masked_by_the_handle(self):
        """Break caught: closing on the last line only closes when that line is
        reached. An assertion above it leaves the handle open, Windows refuses to
        remove the temp dir, and the test reports PermissionError - so the real
        failure is invisible and every OTHER failure in the block hides too."""
        with self.assertRaises(AssertionError):
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / "referee.log"
                with ChangelingReferee.new(5, seed=4, discussion_rounds=1,
                                           transcript_path=path) as ref:
                    self.assertEqual(ref.referee_log, [], "deliberate failure")

    def test_close_is_idempotent_so_the_context_manager_composes(self):
        """demo.py already closes in a finally. Nesting that inside the context
        manager must not raise on the second close."""
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "referee.log"
            with ChangelingReferee.new(5, seed=4, discussion_rounds=1,
                                       transcript_path=path) as ref:
                ref.close()
            ref.close()


class TestThemesChangeNoRule(unittest.TestCase):
    def test_the_same_seed_plays_the_same_game_under_every_theme(self):
        outcomes = []
        for theme in THEMES.values():
            ref = ChangelingReferee.new(5, seed=21, theme=theme,
                                        discussion_rounds=1)
            outcomes.append(({s: ref.holds(s).key for s in range(5)},
                             {s: ref.believes(s).key for s in range(5)}))
        self.assertEqual(len(set(map(str, outcomes))), 1)

    def test_gate_one_holds_under_every_theme(self):
        for theme in THEMES.values():
            for seed in range(40):
                ref = ChangelingReferee.new(5, seed=seed, theme=theme)
                self.assertEqual(ref.audit_all(), {},
                                 f"{theme.name} seed {seed} leaked")


class TestTheLoneWolfPeek(unittest.TestCase):
    """The peek at the referee, not just the night: what it renders, who is
    entitled to it, and whether gate #1 can see it go to the wrong seat.

    Built to the source 2026-09-02. The reveal is about a CENTRE card, so it is
    the first entitlement in this game that is not about a seat, and the audit had
    no term for it until this landed.
    """

    #: One lone wolf, one spotter, and a centre worth reading. The deal is pinned
    #: because "a lone wolf that peeked" is not in every seed, and a sweep that
    #: silently never hit one would pass empty.
    SEATS = (PACK, BYSTANDER, BYSTANDER, SWITCHER)
    CENTRE = (SPOTTER, SWAPPER, DECEIVED)

    def peeking(self, meet=("centre", 0), theme=THEME_FOLK):
        setup = Setup(n=len(self.SEATS), deck=self.SEATS + self.CENTRE,
                      centre=len(self.CENTRE), require_seated_pack=False)
        night = resolve_night(
            setup, random.Random(0),
            scripted_choice({Act.MEET: meet, Act.SWITCH: ("seats", (1, 2))}),
            dealt=dict(enumerate(self.SEATS)), centre=list(self.CENTRE))
        return ChangelingReferee(setup=setup, night=night, theme=theme)

    def test_the_peek_renders_in_the_form_a_centre_reveal_already_takes(self):
        """Soundness surface 4, the reveal grammar: a phrasing only this card can
        produce is distinguishable as a STRING rather than as a claim. It reuses
        the spotter's centre line, so what a lone wolf saw and what a spotter saw
        are the same sentence."""
        ref = self.peeking()
        rendered = ref.render_context(0)
        self.assertIn(ref._knowledge_line(Knowledge(centre_ref(0), "spotter")),
                      rendered)
        self.assertIn("Centre card 1 is the Seer.", rendered)

    def test_the_peek_reaches_only_the_peeking_seat(self):
        ref = self.peeking()
        term = "Centre card 1 is the Seer."
        self.assertIn(term, ref.render_context(0))
        for seat in range(1, ref.n):
            self.assertNotIn(term, ref.render_context(seat),
                             f"seat {seat} was told what the wolf looked at")

    def test_the_peeked_slot_is_entitled_and_the_others_are_not(self):
        ref = self.peeking()
        self.assertIn(centre_ref(0), ref.entitled_seats(0))
        for slot in (1, 2):
            self.assertNotIn(centre_ref(slot), ref.entitled_seats(0))
        for seat in range(1, ref.n):
            for slot in range(3):
                self.assertNotIn(centre_ref(slot), ref.entitled_seats(seat))

    def test_the_centre_is_a_secret_term_at_all(self):
        """Without a term there is nothing for the naive matcher to find, and the
        two tests below would pass over an audit that scans for nothing."""
        terms = ref_terms = self.peeking().secret_terms()
        for slot in range(3):
            self.assertTrue(ref_terms.get(centre_ref(slot)),
                            f"centre slot {slot} has no secret term")
        self.assertIn("Centre card 1 is the Seer.", terms[centre_ref(0)])

    def test_gate_one_holds_over_the_peeking_referee(self):
        ref = self.peeking()
        self.assertEqual(leak_audit(ref), [])

    def test_a_declined_peek_renders_no_centre_line(self):
        ref = self.peeking(meet=PASS)
        rendered = ref.render_context(0)
        self.assertNotIn("Centre card", rendered)
        self.assertEqual(leak_audit(ref), [])
        self.assertEqual(ref.night.knowledge_class(0), "none")

    def test_the_audit_catches_a_centre_card_handed_to_every_seat(self):
        """The teeth. Without this, the clean sweeps above prove only that nothing
        is rendered at all."""
        leaky = LeaksACentreCard(
            setup=self.peeking().setup, night=self.peeking(meet=PASS).night)
        caught = leaky.audit_all()
        self.assertTrue(caught, "a volunteered centre card passed the audit")
        for seat, leaks in caught.items():
            self.assertTrue(any(s == centre_ref(0) for s, _ in leaks),
                            f"seat {seat} leaked something else: {leaks}")

    def test_the_peeking_seat_is_NOT_reported_for_what_it_was_shown(self):
        """The other half of the mutation check: the scan that catches the mutant
        must stay silent on the seat that was entitled, or it is noise."""
        leaky = LeaksACentreCard(setup=self.peeking().setup,
                                 night=self.peeking(meet=("centre", 0)).night)
        self.assertEqual([t for s, t in leaky.audit(0) if s == centre_ref(0)], [])

    def test_a_peek_that_went_stale_is_still_said_and_never_refreshed(self):
        """Same rule the seat reveals live under: a reveal that stopped being true
        is this game's whole subject and the seat is entitled to have been told
        it, while the referee may not restate it as dawn fact. The `deceived` in
        the centre gets drunk into a seat, so slot 2 changes under the wolf.
        """
        setup = Setup(n=4, deck=(PACK, DECEIVED, BYSTANDER, BYSTANDER,
                                 SPOTTER, SWAPPER, SWITCHER),
                      centre=3, require_seated_pack=False)
        night = resolve_night(
            setup, random.Random(0),
            scripted_choice({Act.MEET: ("centre", 2), Act.DRINK: ("centre", 2)}),
            dealt={0: PACK, 1: DECEIVED, 2: BYSTANDER, 3: BYSTANDER},
            centre=[SPOTTER, SWAPPER, SWITCHER])
        ref = ChangelingReferee(setup=setup, night=night)
        self.assertEqual(ref.night.centre[2].key, "deceived")     # it moved
        self.assertIn("Centre card 3 is the Meddler.",
                      ref.render_context(0))                      # still said
        self.assertNotIn(centre_ref(2), ref.entitled_seats(0))     # not true now
        for term in ref.secret_terms()[centre_ref(2)]:
            self.assertNotIn(term, ref.render_context(0))
        self.assertEqual(leak_audit(ref), [])

    def test_a_lone_wolf_that_peeked_is_identity_class_at_the_referee(self):
        self.assertEqual(self.peeking().night.knowledge_class(0), "identity")

    def test_the_ask_is_scanned_for_a_centre_card_too(self):
        """The ask has its own scan (``audit.leak_audit``), and it read only terms
        keyed by a SEAT number until 2026-09-02 - so a centre term added to
        ``secret_terms`` would have been invisible there while being found in
        every render. A referee that names a face-down card in the question must
        be caught."""
        leaky = NamesACentreCardInTheAsk.new(5, seed=3)
        caught = leak_audit(leaky)
        self.assertTrue(caught, "a centre card in the ask passed the audit")
        self.assertTrue(any(seat == centre_ref(0) for _, seat, _ in caught),
                        f"caught something else: {caught}")

    def test_the_honest_ask_is_silent_under_that_scan(self):
        """The other half: the shipping ask names no card, so the scan above must
        not fire on it."""
        for seed in range(40):
            ref = ChangelingReferee.new(5, seed=seed)
            self.assertEqual(leak_audit(ref), [], f"seed {seed}")

    def test_gate_one_holds_over_many_random_deals_with_peeks_live(self):
        """The sweep, with a control on it. The random chooser never declines
        (the merge condition, 2026-09-02), so under it every lone wolf peeks and
        the audit is exercised on the peek every time; a second sweep under a
        chooser that always declines exercises the other branch. Each sweep has
        to hit its branch and be told that it did."""
        from games.changeling.night import random_chooser

        def declining(rng):
            base = random_chooser(rng)

            def choose(seat, act, options):
                return PASS if PASS in options else base(seat, act, options)
            return choose

        def sweep(choose_for):
            peeked = declined = 0
            for seed in range(300):
                ref = ChangelingReferee.new(5, seed=seed, choose=choose_for(seed))
                self.assertEqual(ref.audit_all(), {}, f"seed {seed} leaked")
                for seat in range(ref.n):
                    if ref.night.dealt[seat].key != "pack":
                        continue
                    fellows = [s for s in range(ref.n) if s != seat
                               and ref.night.dealt[s].key == "pack"]
                    if fellows:
                        continue
                    if any(k.seat < 0 for k in ref.entitled_knowledge(seat)):
                        peeked += 1
                    else:
                        declined += 1
            return peeked, declined

        peeked, declined = sweep(lambda seed: None)
        self.assertTrue(peeked, "no lone wolf peeked in 300 deals")
        self.assertEqual(declined, 0, "a lone wolf declined under the control")
        peeked, declined = sweep(lambda seed: declining(random.Random(seed)))
        self.assertEqual(peeked, 0)
        self.assertTrue(declined, "no lone wolf declined in 300 deals")


if __name__ == "__main__":
    unittest.main()
