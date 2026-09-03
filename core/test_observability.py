"""`find_leaks` - the key, the entitlement rule and the self-skip.

The primitive's game-level coverage lives with the games that call it
(`games/cabal/test_leak_audit.py` is the oldest). What is pinned here is the KEY.
It was a seat number, so entitlement was all-or-nothing over everything a seat
hides - a false negative wherever a seat holds more than one independent secret,
the direction `AGENTS.md`'s first invariant forbids by name. The key is now any
hashable and the primitive reads nothing inside it: DURF's world facts and
dossier's ``(axis, seat)`` keys are both just keys.

Two rules from main's halfway widening (`ed6bf11`) are GONE, not adapted: a
bare seat no longer grants every axis of it, and the self-skip no longer reads a
seat out of an axis key. Both were silent skips (`docs/decisions.md`
2026-09-03); the tests that asserted them were deleted with them, and
``TestNoRuleReadsInsideAKey`` pins their absence. The seat-keyed behaviour every
existing caller depends on is held byte-for-byte below.
"""

from __future__ import annotations

import unittest

from core.observability import NO_VIEWER, find_leaks


class TestSeatKeyedIsUnchanged(unittest.TestCase):
    """Every existing caller passes bare seat ints. None of it may move."""

    def test_a_foreign_secret_in_the_render_is_a_leak(self):
        hits = find_leaks("seat 3 is the mimic", {3: ["mimic"]}, set(), viewer=2)
        self.assertEqual(hits, [(3, "mimic")])

    def test_an_entitled_seat_is_skipped(self):
        hits = find_leaks("seat 3 is the mimic", {3: ["mimic"]}, {3}, viewer=2)
        self.assertEqual(hits, [])

    def test_the_viewer_s_own_secret_is_skipped_by_default(self):
        hits = find_leaks("you are the mimic", {2: ["mimic"]}, set(), viewer=2)
        self.assertEqual(hits, [])

    def test_self_is_secret_audits_the_viewer_s_own(self):
        hits = find_leaks("you are the mimic", {2: ["mimic"]}, set(), viewer=2,
                          self_is_secret=True)
        self.assertEqual(hits, [(2, "mimic")])

    def test_matching_is_case_folded_substring(self):
        hits = find_leaks("SEAT 3 IS THE MIMIC", {3: ["mimic"]}, set(), viewer=2)
        self.assertEqual(hits, [(3, "mimic")])

    def test_a_blank_term_is_skipped(self):
        self.assertEqual(find_leaks("anything", {3: [""]}, set(), viewer=2), [])

    def test_a_negative_viewer_never_matches_a_key(self):
        """DURF numbers facts from 0 and passes -1, so the self-skip cannot fire."""
        hits = find_leaks("the anchor is rotted", {0: ["rotted"]}, set(), viewer=-1)
        self.assertEqual(hits, [(0, "rotted")])


class TestKeysNeedNotBeSeats(unittest.TestCase):
    def test_a_tuple_key_is_reported_verbatim(self):
        leaks = find_leaks("the anchor is rotted",
                           {("hidden", "R2"): ["rotted"]}, set(), NO_VIEWER)
        self.assertEqual(leaks, [(("hidden", "R2"), "rotted")])

    def test_an_entitled_tuple_key_is_skipped(self):
        terms = {("hidden", "R2"): ["rotted"]}
        self.assertEqual(
            find_leaks("the anchor is rotted", terms, {("hidden", "R2")}, NO_VIEWER), [])

    def test_the_sentinel_viewer_matches_no_key(self):
        """A fact has no owner, so the self-skip must never fire over facts."""
        terms = {("hidden", "R2"): ["rotted"]}
        self.assertEqual(len(find_leaks("rotted", terms, set(), NO_VIEWER)), 1)


class TestOrthogonalSecretsPerSeat(unittest.TestCase):
    """The falsifier the Paranoia decision pre-committed, as a test.

    Entitlement keyed on the SEAT cannot express "seat 3 may know seat 5's faction
    but not seat 5's deviation": putting 5 in ``entitled`` skips every one of seat
    5's terms, so a leaked deviation reports clean. That is a false negative, the
    direction the ``find_leaks`` invariant forbids.
    """

    TERMS = {
        ("faction", 5): ["the Ninth Circle"],
        ("deviation", 5): ["telepathy"],
    }

    def test_entitlement_to_one_axis_does_not_excuse_the_other(self):
        leaks = find_leaks("seat 5 is the Ninth Circle and has telepathy",
                           self.TERMS, {("faction", 5)}, viewer=3)
        self.assertEqual(leaks, [(("deviation", 5), "telepathy")])

    def test_entitlement_to_both_axes_is_clean(self):
        leaks = find_leaks("seat 5 is the Ninth Circle and has telepathy",
                           self.TERMS, {("faction", 5), ("deviation", 5)}, viewer=3)
        self.assertEqual(leaks, [])

    def test_no_entitlement_catches_both(self):
        leaks = find_leaks("seat 5 is the Ninth Circle and has telepathy",
                           self.TERMS, set(), viewer=3)
        self.assertEqual(sorted(leaks), sorted([(("faction", 5), "the Ninth Circle"),
                                                (("deviation", 5), "telepathy")]))

    def test_a_seats_own_axis_is_skipped_by_the_viewer_rule_when_keys_carry_it(self):
        """``self_is_secret=False`` skips the viewer's OWN key, whatever its shape."""
        terms = {("faction", 3): ["the Ninth Circle"]}
        self.assertEqual(find_leaks("I am the Ninth Circle", terms, set(),
                                    viewer=("faction", 3)), [])
        self.assertEqual(len(find_leaks("I am the Ninth Circle", terms, set(),
                                        viewer=("faction", 3), self_is_secret=True)), 1)


class TestNoRuleReadsInsideAKey(unittest.TestCase):
    """The two silent skips the 2026-09-03 decision removed, pinned absent."""

    TERMS = {("faction", 3): ["the syndicate"], ("flaw", 3): ["pyromania"]}

    def test_a_bare_seat_grants_no_axis_of_it(self):
        """A caller still granting a bare seat while its keys carry axes must
        hear every leaked axis, not have all of them skipped."""
        hits = find_leaks("seat 3 is the syndicate and has pyromania",
                          self.TERMS, {3}, viewer=2)
        self.assertEqual(sorted(hits), [(("faction", 3), "the syndicate"),
                                        (("flaw", 3), "pyromania")])

    def test_an_int_viewer_does_not_skip_its_own_axis_keys(self):
        """The viewer's own axes are granted explicitly by the game, or audited."""
        hits = find_leaks("you are the syndicate", self.TERMS, set(), viewer=3)
        self.assertEqual(hits, [(("faction", 3), "the syndicate")])
        self.assertEqual(find_leaks("you are the syndicate", self.TERMS,
                                    {("faction", 3)}, viewer=3), [])

    def test_seat_keys_and_axis_keys_may_share_one_scan(self):
        """Mixed keys: a game widening one seat need not renumber the others."""
        terms = {2: ["mimic"], ("flaw", 3): ["pyromania"]}
        hits = find_leaks("the mimic and pyromania", terms, set(), viewer=0)
        self.assertEqual(set(hits), {(2, "mimic"), (("flaw", 3), "pyromania")})


if __name__ == "__main__":
    unittest.main()
