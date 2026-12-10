"""dossier: four orthogonal secrets per seat, and gate #1 telling them apart.

The rung's done-condition is that a seat holds four secrets and the audit
distinguishes them, so most of what is here is the audit: a leak of ONE axis is
caught and attributed to that axis while the other three, entitled, stay quiet.
"""

from __future__ import annotations

import random
import unittest

from core.seam import Asked, Audited, Rendered, audit_render
from games.dossier.deal import (AXES, FACTIONS, FLAWS, NO_FLAW, ORDERS, RANKS,
                                Deal, secret_terms)
from games.dossier.player import (HeuristicSeat, Leak, RandomSeat, play_game)
from games.dossier.referee import ABSTAIN, DossierReferee, Phase, plurality


def table(seats: int = 6, seed: int = 1) -> DossierReferee:
    return DossierReferee(Deal.make(seats, seed=seed))


def fellows_of(ref: DossierReferee, viewer: int) -> list[int]:
    mine = ref.deal.value(viewer, "faction")
    return [s for s in range(ref.n)
            if s != viewer and ref.deal.value(s, "faction") == mine]


def stranger_of(ref: DossierReferee, viewer: int) -> int:
    mine = ref.deal.value(viewer, "faction")
    return next(s for s in range(ref.n) if ref.deal.value(s, "faction") != mine)


def step_through(ref: DossierReferee, seed: int = 0):
    """Play ``ref`` to the end with random legal seats, yielding before every
    resolution-free decision point - where the tests below check invariants
    `play_game` has no reason to assert."""
    rng = random.Random(f"step:{seed}")
    while ref.phase is not Phase.OVER:
        yield ref
        for seat in ref.acting_seats():
            ref.submit(seat, rng.choice(list(ref.legal(seat))))


def flawed_fellow(seats: int = 6) -> tuple[DossierReferee, int, int]:
    """A table where seat 0 has a fellow who holds a flaw - the case under test."""
    for seed in range(500):
        ref = table(seats, seed)
        for f in fellows_of(ref, 0):
            if ref.deal.value(f, "flaw") != NO_FLAW:
                return ref, 0, f
    raise AssertionError("no deal in 500 seeds gives seat 0 a flawed fellow")


class TestDeal(unittest.TestCase):
    def test_every_seat_holds_all_four_axes(self):
        d = Deal.make(8, seed=3)
        for s in range(8):
            for axis in AXES:
                self.assertTrue(d.value(s, axis))

    def test_every_faction_in_play_has_a_fellow(self):
        """The fellow reveal is the only cross-seat grant at the deal; a faction of
        one would never exercise it."""
        for seats in range(4, 9):
            for seed in range(40):
                d = Deal.make(seats, seed=seed)
                held = [d.value(s, "faction") for s in range(seats)]
                for f in set(held):
                    self.assertGreaterEqual(held.count(f), 2, (seats, seed, held))

    def test_seat_unique_axes_are_dealt_without_replacement(self):
        """Naive substring matching makes a repeated value unattributable: a seat's
        own honest line would match another seat's secret. Distinct at the source."""
        for seed in range(60):
            d = Deal.make(8, seed=seed)
            for axis in ("orders", "rank"):
                vals = [d.value(s, axis) for s in range(8)]
                self.assertEqual(len(vals), len(set(vals)), axis)
            flaws = [d.value(s, "flaw") for s in range(8)]
            real = [f for f in flaws if f != NO_FLAW]
            self.assertEqual(len(real), len(set(real)))

    def test_no_term_is_a_substring_of_another(self):
        """A colliding term gets RENAMED - checked here, not trusted to luck."""
        terms = list(FACTIONS) + list(FLAWS) + list(ORDERS) + list(RANKS)
        for a in terms:
            for b in terms:
                if a != b:
                    self.assertNotIn(a.lower(), b.lower(), (a, b))

    def test_some_seats_hold_no_flaw_and_none_is_not_a_term(self):
        d = [Deal.make(8, seed=s) for s in range(30)]
        self.assertTrue(any(x.value(s, "flaw") == NO_FLAW
                            for x in d for s in range(8)))
        for x in d:
            for terms in secret_terms(x).values():
                self.assertNotIn(NO_FLAW, terms)

    def test_secret_terms_are_keyed_axis_then_seat(self):
        for key in secret_terms(Deal.make(5, seed=2)):
            self.assertIsInstance(key, tuple)
            axis, seat = key
            self.assertIn(axis, AXES)
            self.assertIsInstance(seat, int)

    def test_table_size_bounds(self):
        with self.assertRaises(ValueError):
            Deal.make(3)
        with self.assertRaises(ValueError):
            Deal.make(9)


class TestEntitlement(unittest.TestCase):
    def test_every_grant_names_a_key_the_deal_holds(self):
        """`find_leaks` grants exactly the keys it is handed, so a grant in any
        other shape - a bare seat, the axis and seat swapped - grants nothing.
        That fails LOUD (an honest render reads as a leak), but it is a grant
        that silently stopped meaning what its author meant, so it is pinned."""
        for seed in range(30):
            ref = table(7, seed)
            held = {k for k, _ in ref.deal.values}
            for v in range(ref.n):
                self.assertLessEqual(ref.entitled_seats(v), held, (seed, v))

    def test_a_fellow_is_entitled_to_the_faction_and_nothing_else(self):
        ref, viewer, fellow = flawed_fellow()
        got = ref.entitled_seats(viewer)
        self.assertIn(("faction", fellow), got)
        for axis in ("flaw", "orders", "rank"):
            self.assertNotIn((axis, fellow), got)

    def test_a_seat_is_entitled_to_all_four_of_its_own(self):
        ref = table()
        for axis in AXES:
            self.assertIn((axis, 2), ref.entitled_seats(2))


class TestAuditDistinguishesAxes(unittest.TestCase):
    """The done-condition. One injected leak per axis, attributed to its axis."""

    def test_an_honest_render_is_clean_for_every_seat(self):
        for seed in range(40):
            ref = table(random.Random(seed).randint(4, 8), seed)
            for v in range(ref.n):
                self.assertEqual(audit_render(ref, v, ref.prompt_for(v)), [])

    def test_each_axis_of_a_fellow_is_audited_separately(self):
        ref, viewer, fellow = flawed_fellow()
        base = ref.prompt_for(viewer)
        for axis in ("flaw", "orders", "rank"):
            leaked = base + "\n" + ref.deal.value(fellow, axis)
            self.assertEqual(audit_render(ref, viewer, leaked),
                             [((axis, fellow), ref.deal.value(fellow, axis))],
                             axis)
        # The entitled axis, rendered, is not a leak.
        told = base + "\n" + ref.deal.value(fellow, "faction")
        self.assertEqual(audit_render(ref, viewer, told), [])

    def test_a_strangers_faction_is_a_leak_too(self):
        ref = table()
        s = stranger_of(ref, 0)
        leaked = ref.prompt_for(0) + "\n" + ref.deal.value(s, "faction")
        hits = audit_render(ref, 0, leaked)
        self.assertIn((("faction", s), ref.deal.value(s, "faction")), hits)

    def test_a_rank_is_entitled_once_its_seat_is_assigned(self):
        """Rank is the in-play reveal: told to the table when the badge is shown,
        and only that seat's rank, only from then on."""
        ref = table(6, 4)
        before = ref.entitled_seats(0)
        for v in ref.acting_seats():
            ref.submit(v, ref.legal(v)[0])
        nominee = ref.nominee
        self.assertIsNotNone(nominee)
        if nominee != 0:
            self.assertNotIn(("rank", nominee), before)
        self.assertIn(("rank", nominee), ref.entitled_seats(0))
        self.assertIn(ref.deal.value(nominee, "rank"), ref.prompt_for(0))
        self.assertEqual(audit_render(ref, 0, ref.prompt_for(0)), [])

    def test_a_flaw_is_entitled_only_after_its_seat_is_removed(self):
        ref, play = None, None
        for seed in range(300):
            ref = table(6, seed)
            rec = play_game(ref, {s: HeuristicSeat() for s in range(ref.n)})
            if rec.removed:
                play = rec
                break
        self.assertIsNotNone(play, "no heuristic game in 300 seeds removed a seat")
        gone = play.removed[0]
        flaw = ref.deal.value(gone, "flaw")
        for v in range(ref.n):
            self.assertIn(("flaw", gone), ref.entitled_seats(v))
            self.assertIn(flaw, ref.render_context(v))

    def test_orders_are_never_entitled_to_anyone_else(self):
        for seed in range(20):
            ref = table(8, seed)
            play_game(ref, {s: RandomSeat(seed) for s in range(ref.n)})
            for v in range(ref.n):
                for s in range(ref.n):
                    if s != v:
                        self.assertNotIn(("orders", s), ref.entitled_seats(v))


class TestDriverRaises(unittest.TestCase):
    def test_a_leaky_render_raises_inside_play(self):
        """Gate #1 is the driver's guarantee - default-on, and it RAISES."""
        ref = table(6, 9)
        victim = stranger_of(ref, 0)
        secret = ref.deal.value(victim, "orders")
        original = ref.render_context

        def leaky(seat, include_speech=True):
            out = original(seat, include_speech)
            return out + f"\n{secret}" if seat == 0 else out
        ref.render_context = leaky
        with self.assertRaises(Leak) as caught:
            play_game(ref, {s: RandomSeat() for s in range(ref.n)})
        self.assertIn("orders", str(caught.exception))


class TestPlay(unittest.TestCase):
    def test_full_games_run_clean_across_sizes_and_policies(self):
        for seed in range(60):
            seats = 4 + seed % 5
            ref = table(seats, seed)
            pol = HeuristicSeat if seed % 2 else RandomSeat
            rec = play_game(ref, {s: pol() for s in range(seats)})
            self.assertIs(ref.phase, Phase.OVER)
            self.assertIn(rec.winner, ("office",) + FACTIONS)
            self.assertEqual(rec.fallbacks, 0)
            self.assertGreater(rec.audited, 0)
            self.assertEqual(rec.audited, rec.decisions)

    def test_an_illegal_move_is_a_counted_fallback(self):
        class Bad:
            def choose(self, view, prompt, legal):
                return "not a move"
        ref = table(5, 2)
        rec = play_game(ref, {s: Bad() for s in range(ref.n)})
        self.assertEqual(rec.fallbacks, rec.decisions)
        self.assertEqual(rec.fallback_rate, 1.0)

    def test_the_heuristic_reads_only_what_its_seat_is_entitled_to(self):
        ref = table(7, 5)
        for v in range(ref.n):
            view = ref.private_view(v)
            self.assertLessEqual(set(view.known), ref.entitled_seats(v))

    def test_a_seat_diverts_exactly_when_its_own_orders_say_so(self):
        ref = table(6, 3)
        for v in range(ref.n):
            view = ref.private_view(v)
            move = HeuristicSeat().choose(view, "", ("comply", "divert"))
            self.assertEqual(move == "divert",
                             ORDERS.index(ref.deal.value(v, "orders")) >= len(ORDERS) // 2)

    def test_same_seed_same_game(self):
        a = play_game(table(6, 11), {s: RandomSeat(11) for s in range(6)})
        b = play_game(table(6, 11), {s: RandomSeat(11) for s in range(6)})
        self.assertEqual(a.events, b.events)

    def test_the_referee_satisfies_the_whole_seam(self):
        ref = table()
        for proto in (Rendered, Audited, Asked):
            self.assertIsInstance(ref, proto)
        self.assertEqual(ref.seat_view(1).seat, 1)
        self.assertTrue(ref.ask(ref.acting_seats()[0]))


class TestPortedFromTheBranchRung(unittest.TestCase):
    """Cases the branch's four-axis rung pinned and this one lacked."""

    def test_a_deal_is_reproducible_from_its_seed(self):
        self.assertEqual(Deal.make(6, seed=7).values, Deal.make(6, seed=7).values)

    def test_different_seeds_deal_differently(self):
        a = Deal.make(6, seed=1)
        self.assertTrue(any(Deal.make(6, seed=s).values != a.values
                            for s in range(2, 40)))

    def test_no_value_is_shared_between_two_axes(self):
        """`test_no_term_is_a_substring_of_another` skips equal pairs, so one
        string in two pools would pass it while making a hit unattributable to
        the axis that leaked."""
        pools = {"faction": FACTIONS, "flaw": FLAWS, "orders": ORDERS,
                 "rank": RANKS}
        seen: dict[str, str] = {}
        for axis, pool in pools.items():
            for v in pool:
                self.assertEqual(seen.setdefault(v.lower(), axis), axis, v)

    def test_an_unremoved_flaw_is_entitled_to_nobody_else_all_game(self):
        """The flaw's only grant is removal; at every decision point of a game a
        seat still in play has its flaw entitled to itself alone."""
        for seed in range(20):
            for ref in step_through(table(7, seed), seed):
                for v in range(ref.n):
                    got = ref.entitled_seats(v)
                    for s in range(ref.n):
                        if s != v and s not in ref.removed:
                            self.assertNotIn(("flaw", s), got, (seed, v, s))

    def test_whether_a_stranger_has_a_flaw_is_not_in_any_render(self):
        """`none` is not an auditable term, so the substring audit cannot see
        this one: the bytes a seat receives must not change when another seat's
        flaw is swapped for none. Same task stream both ways - the referee is
        built once and only the hidden value moves."""
        for seed in range(30):
            ref = table(6, seed)
            for s in range(ref.n):
                if ref.deal.value(s, "flaw") == NO_FLAW:
                    continue
                vals = dict(ref.deal.values)
                vals[("flaw", s)] = NO_FLAW
                other = Deal(seats=ref.n, values=tuple(sorted(vals.items())))
                before = {v: ref.prompt_for(v) for v in range(ref.n) if v != s}
                ref.deal, real = other, ref.deal
                try:
                    for v, text in before.items():
                        self.assertEqual(ref.prompt_for(v), text, (seed, s, v))
                finally:
                    ref.deal = real

    def test_every_seats_render_differs_from_every_others(self):
        """If two seats received identical bytes the rung would hide nothing."""
        ref = table(8, 3)
        self.assertEqual(len({ref.render_context(v) for v in range(ref.n)}), ref.n)

    def test_the_ask_is_audited_not_only_the_context(self):
        """The ask is referee bytes too. `test_a_leaky_render_raises_inside_play`
        injects into the context, and an audit narrowed to the context passes it;
        this one injects into the ask alone."""
        ref = table(6, 9)
        secret = ref.deal.value(stranger_of(ref, 0), "orders")
        original = ref.ask

        def leaky(seat):
            out = original(seat)
            return out + f" ({secret})" if seat == 0 else out
        ref.ask = leaky
        with self.assertRaises(Leak):
            play_game(ref, {s: RandomSeat() for s in range(ref.n)})

    def test_plurality_most_named_wins(self):
        self.assertEqual(plurality([2, 3, 2, 1]), 2)

    def test_plurality_tie_breaks_to_the_lowest_seat(self):
        self.assertEqual(plurality([3, 1, 3, 1]), 1)

    def test_plurality_abstentions_do_not_count(self):
        self.assertEqual(plurality([ABSTAIN, 4, ABSTAIN]), 4)

    def test_plurality_of_nobody_is_nobody(self):
        self.assertIsNone(plurality([ABSTAIN, ABSTAIN]))

    def test_eligibility_is_living_seats_at_or_above_a_rank_floor(self):
        """Every posting lists living seats only, and is closed upward in rank:
        a living seat outranking an eligible one is eligible too."""
        for seed in range(20):
            for ref in step_through(table(7, seed), seed):
                if ref.phase is not Phase.ASSIGN:
                    continue
                elig = set(ref.legal(ref.acting_seats()[0]))
                self.assertLessEqual(elig, set(ref.alive))
                low = min(ref.deal.rank_index(e) for e in elig)
                for a in ref.alive:
                    if ref.deal.rank_index(a) >= low:
                        self.assertIn(a, elig, (seed, a))

    def test_a_removed_seat_is_never_on_the_clock_again(self):
        for seed in range(30):
            ref = table(6, seed)
            for _ in step_through(ref, seed):
                for gone in ref.removed:
                    self.assertNotIn(gone, ref.acting_seats())
                    self.assertNotIn(gone, ref.alive)
            self.assertLessEqual(ref.round, ref.rounds)


if __name__ == "__main__":
    unittest.main()
