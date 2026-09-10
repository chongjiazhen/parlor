"""The belief/truth split, which is the only reason this rung exists.

Every test here is about one property: a seat's knowledge of its own card can be
stale or false, and nothing in the night tells it. A referee that renders truth
where belief was due passes every `cabal`-era test and is wrong, so these assert on
the divergence directly rather than on the game's outcome.
"""

from __future__ import annotations

import random
import unittest

from games.changeling.night import (PASS, ImpossibleDeal, NightResult,
                                    centre_ref, deal, legal_targets,
                                    resolve_night)
from games.changeling.roles import (BYSTANDER, DECEIVED, KINDRED, PACK, SPOTTER,
                                    SWAPPER, SWITCHER, WAKER, Act, Setup, Side)


def scripted(script: dict):
    """A chooser that plays one exact night. ``script`` maps Act -> the option to
    take, so a test states the night it means instead of hunting for a seed."""
    def choose(seat: int, act: Act, options: list):
        assert act in script, (
            f"seat {seat} was asked for {act.value} and the script does not say - "
            "pin the deal, or script every act the deck can produce")
        want = script[act]
        assert want in options, f"scripted {act} target {want!r} is not legal"
        return want
    return choose


def recording(script: dict):
    """``scripted``, plus a record of every ask. A test about what a seat was
    OFFERED cannot read that off the result - a declined act and an act never
    offered leave the same empty knowledge - so the options list has to be
    captured at the moment the chooser is handed it."""
    inner = scripted(script)
    asked: list[tuple[int, Act, list]] = []

    def choose(seat: int, act: Act, options: list):
        asked.append((seat, act, list(options)))
        return inner(seat, act, options)

    choose.asked = asked                                    # type: ignore[attr-defined]
    return choose


def unvalidated(script: dict):
    """``scripted`` without its own legality assertion, so a test can hand the
    resolver a target the rules forbid and see the resolver refuse it. Without
    this the test would be asserting about the test helper."""
    def choose(seat: int, act: Act, options: list):
        return script[act]
    return choose


def night(deck, seats, centre, script=None, n=None):
    """One NAMED night: the deal is pinned, so a test asserts about the position it
    describes rather than about whatever a seed happened to deal."""
    setup = Setup(n=n or len(seats), deck=tuple(deck), centre=len(centre),
                  require_seated_pack=False)
    return resolve_night(setup, random.Random(0), scripted(script or {}),
                         dealt=dict(enumerate(seats)), centre=list(centre))


def keys(mapping) -> dict:
    return {s: c.key for s, c in mapping.items()}


class TestDeal(unittest.TestCase):
    def test_every_deal_seats_a_pack(self):
        """Unconstrained, 6/56 of deals seat no pack and the day is undefined."""
        from games.changeling.roles import SETUP_5
        for seed in range(300):
            seats, _ = deal(SETUP_5, random.Random(seed))
            self.assertTrue(any(c.side is Side.PACK for c in seats.values()),
                            f"seed {seed} seated no pack")

    def test_a_deck_that_cannot_seat_a_pack_RAISES(self):
        """The predicate is the policy; the bound beside it is what stops an
        unsatisfiable one spinning forever unattended."""
        packless = Setup(n=2, deck=(BYSTANDER, BYSTANDER, SPOTTER), centre=1)
        with self.assertRaises(ImpossibleDeal):
            deal(packless, random.Random(0))

    def test_deck_that_cannot_fill_the_table_is_refused_at_construction(self):
        with self.assertRaises(ValueError):
            Setup(n=5, deck=(PACK, PACK), centre=3)


class TestKinDeal(unittest.TestCase):
    """Deck B's second constraint. On a free deal the `kindred` pair fails to form
    more often than it forms (RULES.md: lone 47.1% against pair 45.2%), and a lone
    kindred is a blind villager mislabelled `identity` - the S10 finding happening
    twice. `require_seated_kin` refuses the lone deal: both seated or both centre."""

    def seated_kin(self, seats) -> int:
        return sum(c.key == "kindred" for c in seats.values())

    def test_a_deal_with_exactly_one_kindred_seated_is_refused(self):
        from games.changeling.roles import SETUP_7_KIN
        self.assertTrue(SETUP_7_KIN.require_seated_kin)
        for seed in range(400):
            seats, _ = deal(SETUP_7_KIN, random.Random(seed))
            self.assertIn(self.seated_kin(seats), (0, 2),
                          f"seed {seed} seated a lone kindred")

    def test_both_seated_and_both_centre_are_each_accepted(self):
        """The 14% both-centre games are the deck's own control, not a refusal."""
        from games.changeling.roles import SETUP_7_KIN
        seen = {self.seated_kin(deal(SETUP_7_KIN, random.Random(s))[0])
                for s in range(400)}
        self.assertEqual(seen, {0, 2})

    def test_the_constraint_still_seats_a_pack(self):
        """It sits ON TOP of `require_seated_pack`, not instead of it."""
        from games.changeling.roles import SETUP_7_KIN
        for seed in range(400):
            seats, _ = deal(SETUP_7_KIN, random.Random(seed))
            self.assertTrue(any(c.side is Side.PACK for c in seats.values()),
                            f"seed {seed} seated no pack")

    def test_without_the_flag_the_same_deck_deals_lone_kindred(self):
        """The control for the tests above: a mutant that ignored the flag would
        pass them only if lone deals never occurred, and they do - about half."""
        from games.changeling.roles import SETUP_7_KIN
        from dataclasses import replace
        free = replace(SETUP_7_KIN, require_seated_kin=False)
        lone = sum(self.seated_kin(deal(free, random.Random(s))[0]) == 1
                   for s in range(400))
        self.assertGreater(lone, 100, f"only {lone}/400 lone deals unconstrained")

    def test_the_pair_forms_far_more_often_under_the_constraint(self):
        """RULES.md priced 86.0% under the constraint against 45.2% free, over 4000
        nights. This asserts the SHAPE with loose bounds - the figures belong to
        the criterion and move with the RNG."""
        from games.changeling.roles import SETUP_7_KIN
        from dataclasses import replace
        free = replace(SETUP_7_KIN, require_seated_kin=False)
        n = 2000
        pair = sum(self.seated_kin(deal(SETUP_7_KIN, random.Random(s))[0]) == 2
                   for s in range(n)) / n
        pair_free = sum(self.seated_kin(deal(free, random.Random(s))[0]) == 2
                        for s in range(n)) / n
        self.assertGreater(pair, 0.75, f"constrained pair rate {pair:.1%}")
        self.assertLess(pair_free, 0.60, f"free pair rate {pair_free:.1%}")

    def test_a_deck_that_cannot_satisfy_both_constraints_RAISES(self):
        """Two seats, one pack that must sit, two kindred that must sit together
        or not at all: every deal seats exactly one kindred."""
        stuck = Setup(n=2, deck=(PACK, KINDRED, KINDRED), centre=1,
                      require_seated_kin=True)
        with self.assertRaises(ImpossibleDeal):
            deal(stuck, random.Random(0))

    def test_the_kin_deck_is_exactly_the_deck_RULES_md_specifies(self):
        from collections import Counter
        from games.changeling.roles import SETUP_7_KIN, SETUPS
        self.assertEqual((SETUP_7_KIN.n, SETUP_7_KIN.centre, len(SETUP_7_KIN.deck)),
                         (7, 3, 10))
        self.assertEqual(Counter(c.key for c in SETUP_7_KIN.deck),
                         Counter(pack=2, kindred=2, spotter=1, swapper=1,
                                 switcher=1, deceived=1, bystander=2))
        self.assertIs(SETUPS[7], SETUP_7_KIN)

    def test_the_shipped_decks_do_not_carry_the_flag(self):
        """A live campaign runs under both. The default is off so their deals are
        byte-identical to what they were."""
        from games.changeling.roles import SETUP_5, SETUP_6_WAKER
        self.assertFalse(SETUP_5.require_seated_kin)
        self.assertFalse(SETUP_6_WAKER.require_seated_kin)
        self.assertNotIn("kindred", [c.key for c in SETUP_5.deck])
        self.assertNotIn("kindred", [c.key for c in SETUP_6_WAKER.deck])


class TestNoSwapMeansNoDivergence(unittest.TestCase):
    """The control. Without it every divergence test below proves nothing - a night
    that diverged every seat would pass all of them."""

    def test_a_night_with_no_mover_leaves_belief_equal_to_truth(self):
        r = night(deck=(PACK, SPOTTER, BYSTANDER, BYSTANDER),
                  seats=(PACK, SPOTTER, BYSTANDER), centre=(BYSTANDER,),
                  script={Act.MEET: PASS, Act.LOOK: ("seat", 0)})
        self.assertEqual(keys(r.truth), keys(r.belief))
        self.assertEqual(r.diverged(), set())


class TestTake(unittest.TestCase):
    """The robber looks; its victim is never told. The first way the two split."""

    def setUp(self):
        self.r = night(deck=(SWAPPER, PACK, BYSTANDER),
                       seats=(SWAPPER, PACK), centre=(BYSTANDER,),
                       script={Act.MEET: PASS, Act.TAKE: ("seat", 1)})

    def test_the_robber_belief_follows_its_new_truth(self):
        self.assertEqual(self.r.truth[0].key, "pack")
        self.assertEqual(self.r.belief[0].key, "pack")
        self.assertNotIn(0, self.r.diverged())

    def test_the_victim_holds_swapper_and_still_believes_its_old_card(self):
        self.assertEqual(self.r.truth[1].key, "swapper")
        self.assertEqual(self.r.belief[1].key, "pack")
        self.assertIn(1, self.r.diverged())

    def test_the_victim_is_told_nothing(self):
        self.assertEqual(self.r.knowledge[1], ())


class TestSwitch(unittest.TestCase):
    """The switcher moves two other seats blind. Nobody involved learns a card -
    including the switcher, whose knowledge is a RELATION and must name no card."""

    def setUp(self):
        self.r = night(deck=(SWITCHER, PACK, BYSTANDER, SPOTTER),
                       seats=(SWITCHER, PACK, BYSTANDER), centre=(SPOTTER,),
                       script={Act.MEET: PASS,
                               Act.SWITCH: ("seats", (1, 2))})

    def test_both_victims_diverge_and_neither_is_told(self):
        self.assertEqual(self.r.diverged(), {1, 2})
        self.assertEqual(self.r.knowledge[1], ())
        self.assertEqual(self.r.knowledge[2], ())

    def test_the_switcher_learns_a_relation_and_NO_card(self):
        labels = [k.label for k in self.r.knowledge[0]]
        self.assertEqual(labels, ["switched", "switched"])
        card_keys = {"pack", "spotter", "swapper", "switcher", "deceived",
                     "bystander"}
        # The tell this guards: labelling the moved seats with what they now hold
        # would read as a richer reveal and would hand the switcher the one thing
        # the rules deny it. Assert on the CARD VOCABULARY, not on the count -
        # a count passes a label like "switched-to-pack".
        for label in labels:
            self.assertFalse(card_keys & set(label.split("-")),
                             f"positional knowledge leaked a card: {label!r}")

    def test_the_switcher_own_card_is_untouched(self):
        self.assertEqual(self.r.truth[0].key, "switcher")
        self.assertEqual(self.r.belief[0].key, "switcher")


class TestDrink(unittest.TestCase):
    """The seat whose entitled knowledge is wrong by construction. `cabal` has no
    such seat and cannot have one."""

    def setUp(self):
        self.r = night(deck=(DECEIVED, BYSTANDER, PACK),
                       seats=(DECEIVED, BYSTANDER), centre=(PACK,),
                       script={Act.DRINK: ("centre", 0)})

    def test_it_believes_deceived_and_holds_the_centre_card(self):
        self.assertEqual(self.r.belief[0].key, "deceived")
        self.assertEqual(self.r.truth[0].key, "pack")
        self.assertIn(0, self.r.diverged())

    def test_it_learns_nothing_at_all(self):
        self.assertEqual(self.r.knowledge[0], ())

    def test_it_can_be_moved_onto_the_losing_side_without_being_told(self):
        """The whole thesis in one assertion: side is read from truth, and the seat
        holding that truth believes something else."""
        self.assertIs(self.r.side_of(0), Side.PACK)
        self.assertIs(self.r.belief[0].side, Side.VILLAGE)

    def test_its_own_card_reaches_the_centre(self):
        self.assertEqual(self.r.centre[0].key, "deceived")


class TestActingIsByDealtCard(unittest.TestCase):
    """You act on the card you were dealt; you win with the card you hold. A seat
    handed `swapper` mid-night must NOT act, and the robber that gave it away must
    still have acted."""

    def test_a_seat_handed_swapper_does_not_act(self):
        r = night(deck=(SWAPPER, BYSTANDER, PACK, SPOTTER),
                  seats=(SWAPPER, BYSTANDER, PACK), centre=(SPOTTER,),
                  script={Act.MEET: PASS, Act.TAKE: ("seat", 1)})
        self.assertEqual(r.truth[1].key, "swapper")     # seat 1 now holds it
        self.assertEqual(r.knowledge[1], ())            # and never acted
        take_lines = [ln for ln in r.log if ln.startswith("take:")]
        self.assertEqual(len(take_lines), 1, "swapper acted more than once")


class TestPackMeeting(unittest.TestCase):
    def test_two_seated_pack_see_each_other_and_no_one_else(self):
        r = night(deck=(PACK, PACK, BYSTANDER, SPOTTER),
                  seats=(PACK, PACK, BYSTANDER), centre=(SPOTTER,))
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[0]],
                         [(1, "fellow-pack")])
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[1]],
                         [(0, "fellow-pack")])
        self.assertEqual(r.knowledge[2], ())

    def test_a_lone_seated_pack_that_declines_learns_nothing(self):
        """It cannot tell this from being one of two. That ambiguity is the deal
        constraint's cost and it is deliberate - and since 2026-09-02 the lone
        wolf is OFFERED a centre card, so the empty night is a choice it made
        rather than the only night available to it."""
        r = night(deck=(PACK, BYSTANDER, PACK),
                  seats=(PACK, BYSTANDER), centre=(PACK,),
                  script={Act.MEET: PASS})
        self.assertEqual(r.knowledge[0], ())


class TestKindredMeeting(unittest.TestCase):
    """The village pair. Same step as the pack, and the whole point is that they
    are not in the same meeting."""

    DECK = (KINDRED, KINDRED, PACK, PACK, BYSTANDER)

    def test_the_pair_see_each_other_and_the_wolves_see_each_other(self):
        r = night(deck=self.DECK, seats=(KINDRED, KINDRED, PACK, PACK),
                  centre=(BYSTANDER,))
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[0]],
                         [(1, "fellow-kindred")])
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[2]],
                         [(3, "fellow-pack")])

    def test_neither_meeting_can_see_the_other(self):
        """The regression this grouping exists to prevent: MEET used to group by
        ACT, so a second meeting card would have sat down with the wolves and been
        told who they were - entitled, unauditable, and wrong."""
        r = night(deck=self.DECK, seats=(KINDRED, KINDRED, PACK, PACK),
                  centre=(BYSTANDER,))
        for seat, forbidden in ((0, {2, 3}), (1, {2, 3}), (2, {0, 1}), (3, {0, 1})):
            seen = {k.seat for k in r.knowledge[seat]}
            self.assertFalse(seen & forbidden,
                             f"seat {seat} was told about {seen & forbidden}")

    def test_a_lone_kindred_learns_nothing(self):
        r = night(deck=(KINDRED, PACK, BYSTANDER, KINDRED),
                  seats=(KINDRED, PACK, BYSTANDER), centre=(KINDRED,),
                  script={Act.MEET: PASS})
        self.assertEqual(r.knowledge[0], ())


class TestWakerActsLast(unittest.TestCase):
    """The only seat whose belief is guaranteed to match its truth at dawn, which
    is the one thing no other card in this deck can give a player."""

    def test_it_sees_what_it_holds_after_the_night_not_what_it_was_dealt(self):
        r = night(deck=(WAKER, SWAPPER, BYSTANDER, PACK),
                  seats=(WAKER, SWAPPER, BYSTANDER), centre=(PACK,),
                  script={Act.TAKE: ("seat", 0)})
        self.assertEqual(r.truth[0].key, "swapper")
        self.assertEqual(r.belief[0].key, "swapper")
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[0]],
                         [(0, "swapper")])

    def test_it_sees_a_move_made_by_a_step_that_tells_nobody(self):
        """SWITCH is blind and its victims are never told - except this one, who
        looks afterwards and finds a different card in its hands."""
        r = night(deck=(WAKER, SWITCHER, BYSTANDER, PACK),
                  seats=(WAKER, SWITCHER, BYSTANDER), centre=(PACK,),
                  script={Act.SWITCH: ("seats", (0, 2))})
        self.assertEqual(r.truth[0].key, "bystander")
        self.assertEqual(r.belief[0].key, "bystander")

    def test_an_untouched_waker_confirms_itself(self):
        """A null result is a result: it ends the night certain, which no other
        village card manages."""
        r = night(deck=(WAKER, BYSTANDER, PACK, PACK),
                  seats=(WAKER, BYSTANDER, PACK), centre=(PACK,),
                  script={Act.MEET: PASS})
        self.assertEqual(r.truth[0].key, "waker")
        self.assertEqual(r.belief[0].key, "waker")
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[0]],
                         [(0, "waker")])

    def test_belief_matches_truth_for_this_seat_on_every_random_night(self):
        """The property, over nights nobody chose. It is what makes the card an
        instrument rather than another source of noise."""
        setup = Setup(n=4, deck=(WAKER, SWAPPER, SWITCHER, DECEIVED, PACK, PACK),
                      centre=2, require_seated_pack=False)
        for seed in range(200):
            r = resolve_night(setup, random.Random(seed),
                              dealt={0: WAKER, 1: SWAPPER, 2: SWITCHER,
                                     3: DECEIVED},
                              centre=[PACK, PACK])
            self.assertEqual(r.belief[0].key, r.truth[0].key, f"seed {seed}")


class TestLook(unittest.TestCase):
    def test_looking_at_a_seat_reads_the_card_it_holds_AT_THAT_MOMENT(self):
        """The spotter acts before TAKE and SWITCH, so its reading is true when
        made and can be false by dawn. Nothing tells it which."""
        r = night(deck=(SPOTTER, PACK, SWITCHER, BYSTANDER),
                  seats=(SPOTTER, PACK, SWITCHER), centre=(BYSTANDER,),
                  script={Act.MEET: PASS, Act.LOOK: ("seat", 1),
                          Act.SWITCH: ("seats", (0, 1))})
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[0]],
                         [(1, "pack")])
        self.assertNotEqual(r.truth[1].key, "pack")     # true when read, not now

    def test_looking_at_the_centre_addresses_slots_not_seats(self):
        r = night(deck=(SPOTTER, PACK, BYSTANDER, DECEIVED),
                  seats=(SPOTTER, PACK), centre=(BYSTANDER, DECEIVED),
                  script={Act.MEET: PASS, Act.LOOK: ("centre", (0, 1))})
        seen = [(k.seat, k.label) for k in r.knowledge[0]]
        self.assertEqual([s for s, _ in seen], [centre_ref(0), centre_ref(1)])
        self.assertTrue(all(s < 0 for s, _ in seen))


class TestLegalTargets(unittest.TestCase):
    def test_no_action_ever_offers_the_actor_itself(self):
        for act in (Act.LOOK, Act.TAKE, Act.SWITCH):
            for opt in legal_targets(2, act, 5, 3):
                kind, target = opt
                seats = target if isinstance(target, tuple) else (target,)
                if kind in ("seat", "seats"):
                    self.assertNotIn(2, seats, f"{act} offered seat 2 itself")

    def test_switch_offers_unordered_pairs_of_others_only(self):
        opts = legal_targets(0, Act.SWITCH, 4, 3)
        self.assertEqual([t for _, t in opts], [(1, 2), (1, 3), (2, 3)])


class TestDeterminism(unittest.TestCase):
    def test_same_seed_same_night(self):
        from games.changeling.roles import SETUP_5
        a = resolve_night(SETUP_5, random.Random(7))
        b = resolve_night(SETUP_5, random.Random(7))
        self.assertEqual(keys(a.truth), keys(b.truth))
        self.assertEqual(keys(a.belief), keys(b.belief))
        self.assertEqual(a.log, b.log)

    def test_different_seeds_do_not_all_collapse_to_one_night(self):
        """Guards the mutation where the rng is ignored and every game is the same
        deal - which would read as perfect determinism."""
        from games.changeling.roles import SETUP_5
        seen = {tuple(sorted(keys(resolve_night(SETUP_5, random.Random(s)).truth)
                             .items()))
                for s in range(40)}
        self.assertGreater(len(seen), 1)


class TestDivergenceHappensAtAll(unittest.TestCase):
    """A run of ordinary nights must actually produce diverged seats. If it never
    does, the whole rung is `cabal` with fewer phases and every test above is
    passing on scripted nights that the real game never deals."""

    def test_random_nights_produce_divergence_often(self):
        from games.changeling.roles import SETUP_5
        diverged = sum(1 for s in range(200)
                       if resolve_night(SETUP_5, random.Random(s)).diverged())
        self.assertGreater(diverged, 100, f"only {diverged}/200 nights diverged")


class TestLoneWolfPeek(unittest.TestCase):
    """The source's option for a wolf that wakes with nobody: view ONE centre card.

    Built to the source 2026-09-02, having been a declared house call. It is the
    only reveal in this game that is about a CENTRE card and about nothing else,
    and it is the one that moves the lone-pack stratum: that seat used to be
    ``none`` by the deal and can now be ``identity`` by its own choice.
    """

    #: A lone wolf and nothing else that acts, so MEET is the only ask and a test
    #: about the offer cannot be reading somebody else's turn.
    SEATS = (PACK, BYSTANDER, BYSTANDER)
    CENTRE = (SWITCHER, SPOTTER)
    DECK = SEATS + CENTRE

    def lone(self, script):
        choose = recording(script)
        setup = Setup(n=len(self.SEATS), deck=self.DECK, centre=len(self.CENTRE),
                      require_seated_pack=False)
        r = resolve_night(setup, random.Random(0), choose,
                          dealt=dict(enumerate(self.SEATS)),
                          centre=list(self.CENTRE))
        return r, choose.asked

    def test_a_lone_pack_is_offered_every_centre_card_and_the_decline(self):
        _, asked = self.lone({Act.MEET: PASS})
        meets = [(seat, options) for seat, act, options in asked
                 if act is Act.MEET]
        self.assertEqual(len(meets), 1, f"the lone wolf was asked {meets}")
        seat, options = meets[0]
        self.assertEqual(seat, 0)
        self.assertEqual(options, [("centre", 0), ("centre", 1), PASS])

    def test_the_peek_reveals_exactly_the_chosen_centre_card(self):
        r, _ = self.lone({Act.MEET: ("centre", 1)})
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[0]],
                         [(centre_ref(1), "spotter")])

    def test_the_peek_names_a_centre_slot_and_never_a_seat(self):
        """The reveal is about a card, not about a holder. A peek that named a seat
        would hand the wolf the one thing this option does not give it."""
        r, _ = self.lone({Act.MEET: ("centre", 0)})
        for k in r.knowledge[0]:
            self.assertTrue(k.seat < 0, f"the peek named seat {k.seat}")

    def test_a_peek_makes_the_lone_wolf_identity_class(self):
        r, _ = self.lone({Act.MEET: ("centre", 0)})
        self.assertEqual(r.knowledge_class(0), "identity")

    def test_a_declined_peek_leaves_the_lone_wolf_in_none(self):
        """Keyed on the reveal, per the S10 rule: the card supplies the label and
        the night supplies whether there is one. A declined peek is no reveal."""
        r, _ = self.lone({Act.MEET: PASS})
        self.assertEqual(r.knowledge[0], ())
        self.assertEqual(r.knowledge_class(0), "none")

    def test_the_peek_moves_no_card_and_tells_nobody_else(self):
        r, _ = self.lone({Act.MEET: ("centre", 0)})
        self.assertEqual(keys(r.truth), keys(r.belief))
        self.assertEqual(r.diverged(), set())
        self.assertEqual([c.key for c in r.centre], ["switcher", "spotter"])
        self.assertEqual(r.knowledge[1], ())
        self.assertEqual(r.knowledge[2], ())

    def test_a_pack_that_met_a_fellow_is_offered_nothing(self):
        """The option is for the wolf that wakes ALONE. A pair that already knows
        each other is not asked, so neither of them can also read the centre."""
        choose = recording({})
        seats = (PACK, PACK, BYSTANDER)
        centre = (SWITCHER, SPOTTER)
        setup = Setup(n=3, deck=seats + centre, centre=2,
                      require_seated_pack=False)
        r = resolve_night(setup, random.Random(0), choose,
                          dealt=dict(enumerate(seats)), centre=list(centre))
        self.assertEqual([a for _, a, _ in choose.asked], [])
        for seat in (0, 1):
            self.assertEqual([(k.seat, k.label) for k in r.knowledge[seat]],
                             [(1 - seat, "fellow-pack")])

    def test_a_lone_kindred_is_offered_nothing(self):
        """The peek is the PACK card's option, carried as card data rather than
        derived from ``meets_own_kind`` - a village pair that woke alone reading a
        centre card is a different card from the one the source describes."""
        choose = recording({Act.MEET: PASS})
        seats = (KINDRED, PACK, BYSTANDER)
        centre = (KINDRED, SPOTTER)
        setup = Setup(n=3, deck=seats + centre, centre=2,
                      require_seated_pack=False)
        r = resolve_night(setup, random.Random(0), choose,
                          dealt=dict(enumerate(seats)), centre=list(centre))
        kindred_asks = [a for s, a, _ in choose.asked if s == 0]
        self.assertEqual(kindred_asks, [])
        self.assertEqual(r.knowledge[0], ())
        self.assertEqual(r.knowledge_class(0), "none")


class TestDeclinableActs(unittest.TestCase):
    """The source says "may" for the spotter, the swapper and the switcher, and
    "must" for the one that swaps itself blind. Built to the source 2026-09-02.

    A declined act is a no-op leaving the seat with no reveal, which is a real
    position rather than an absence: the seat knows it chose not to look, and every
    other seat holds a card whose claim it can no longer check.
    """

    def one(self, dealt_card, act, target, others=(BYSTANDER, BYSTANDER),
            validate=True):
        seats = (dealt_card,) + tuple(others)
        centre = (SPOTTER, BYSTANDER)
        setup = Setup(n=len(seats), deck=seats + centre, centre=len(centre),
                      require_seated_pack=False)
        script = {Act.MEET: PASS, act: target}
        choose = recording(script) if validate else unvalidated(script)
        r = resolve_night(setup, random.Random(0), choose,
                          dealt=dict(enumerate(seats)), centre=list(centre))
        return r, getattr(choose, "asked", [])

    def test_the_decline_is_offered_for_the_three_may_acts(self):
        for card, act in ((SPOTTER, Act.LOOK), (SWAPPER, Act.TAKE),
                          (SWITCHER, Act.SWITCH)):
            with self.subTest(card=card.key):
                _, asked = self.one(card, act, PASS)
                options = [o for _, a, o in asked if a is act][0]
                self.assertIn(PASS, options, f"{card.key} may not decline")

    def test_the_decline_is_NOT_offered_for_the_must_act(self):
        _, asked = self.one(DECEIVED, Act.DRINK, ("centre", 0))
        options = [o for _, a, o in asked if a is Act.DRINK][0]
        self.assertNotIn(PASS, options, "the blind swap became optional")

    def test_a_declined_LOOK_leaves_the_spotter_with_nothing(self):
        r, _ = self.one(SPOTTER, Act.LOOK, PASS)
        self.assertEqual(r.knowledge[0], ())
        self.assertEqual(r.knowledge_class(0), "none")
        self.assertEqual(r.diverged(), set())

    def test_a_declined_TAKE_moves_no_card_and_reveals_nothing(self):
        r, _ = self.one(SWAPPER, Act.TAKE, PASS, others=(PACK, BYSTANDER))
        self.assertEqual(keys(r.truth), {0: "swapper", 1: "pack", 2: "bystander"})
        self.assertEqual(keys(r.belief), keys(r.truth))
        self.assertEqual(r.knowledge[0], ())
        self.assertEqual(r.knowledge_class(0), "none")

    def test_a_declined_SWITCH_moves_no_card_and_reveals_nothing(self):
        r, _ = self.one(SWITCHER, Act.SWITCH, PASS, others=(PACK, BYSTANDER))
        self.assertEqual(keys(r.truth), {0: "switcher", 1: "pack", 2: "bystander"})
        self.assertEqual(r.diverged(), set())
        self.assertEqual(r.knowledge[0], ())
        self.assertEqual(r.knowledge_class(0), "none")

    def test_a_declined_DRINK_is_REFUSED(self):
        """"Must" is a rule, so a pass at this step is an illegal action and the
        night refuses it exactly as it refuses any other illegal target. It is not
        coerced into a legal slot: a coerced move is a policy bug laundered into
        the scored data.
        """
        with self.assertRaises(ValueError) as caught:
            self.one(DECEIVED, Act.DRINK, PASS, validate=False)
        self.assertIn("drink", str(caught.exception))

    def test_a_declined_act_logs_the_decline(self):
        """The referee-side narrative has to distinguish a seat that declined from
        a seat that never acted, or the transcript cannot be read back."""
        r, _ = self.one(SPOTTER, Act.LOOK, PASS)
        self.assertTrue(any("declin" in line for line in r.log),
                        f"the decline is not in the log: {r.log}")

    def test_an_act_taken_still_works(self):
        """The other half, so the declines above cannot pass by the act having
        stopped working altogether."""
        r, _ = self.one(SPOTTER, Act.LOOK, ("seat", 1), others=(PACK, BYSTANDER))
        self.assertEqual([(k.seat, k.label) for k in r.knowledge[0]],
                         [(1, "pack")])
        self.assertEqual(r.knowledge_class(0), "identity")


if __name__ == "__main__":
    unittest.main()


class TestTheControlNeverDeclines(unittest.TestCase):
    """The merge condition for the source rules (queue.md, 2026-09-02). A decline
    is a CHOICE, and the control chooses nothing - it draws a target at random so
    the night stays a chance figure. Drawing PASS at a fixed rate would make the
    control decline more often than any model, and the refused `deceived` pass is
    unreachable from it anyway. So the control skips PASS; the SLOT it peeks at
    stays random. A decline exists only once a model chooses its night.
    """

    def test_random_chooser_never_returns_pass_when_offered(self):
        from games.changeling.night import random_chooser
        choose = random_chooser(random.Random(7))
        options = [("centre", 0), ("centre", 1), PASS]
        drawn = {choose(0, Act.MEET, options) for _ in range(400)}
        self.assertNotIn(PASS, drawn)
        self.assertEqual(drawn, {("centre", 0), ("centre", 1)})

    def test_a_random_night_on_the_source_deck_records_no_decline(self):
        setup = Setup(n=5, deck=(PACK, PACK, SPOTTER, SWAPPER, SWITCHER,
                                 DECEIVED, BYSTANDER, BYSTANDER),
                      centre=3)
        for seed in range(300):
            r = resolve_night(setup, random.Random(seed))
            self.assertFalse(any("declined" in line for line in r.log),
                             f"seed {seed}: {r.log}")
