# dossier - rules and knowledge model

A hidden-role game inside an office. Every seat holds **four orthogonal
secrets** - `faction`, `flaw`, `orders`, `rank` - and each axis has its own
entitlement rule. That is the only reason the rung is in `games/`: every earlier
rung hid one thing per seat, so a render correct on three axes and wrong on the
fourth was a failure none of them could produce. The keys are functional and
the values are neutral labels; the setting is nobody's.

**Scripted seats only.** No model has sat here; the policies are the random
legal one and a hand-rule heuristic (`player.py`). Nothing below is a
measurement of a model.

## The deal

4-8 seats. Knowing a seat's value on one axis tells you nothing about another.

| axis | values | who else is entitled, and when |
|---|---|---|
| `faction` | `north wing`, `south wing`, `east wing` (2 in play below 6 seats, 3 from 6) | fellow members, from the deal |
| `flaw` | 8 seat-unique labels, or `none` for about a third of seats | everyone, once the seat is **removed** by accusation |
| `orders` | 8 seat-unique phrases; the first four loyal, the last four subversive | **nobody**, ever |
| `rank` | 8 seat-unique ranks, ordered `clerk` < `steward` < `warden` < `marshal` < `provost` < `regent` < `consul` < `prefect` | everyone, once the seat is **assigned** a task |

Two of the four grants happen in play, so entitlement is computed at render
time, never cached from the deal (DURF's finding: entitlement recomputed later
lets a fact declared later make an earlier render read clean).

**Seat-unique values are dealt without replacement.** `find_leaks` is naive
substring matching, so a repeated value would make a seat's own honest line
match another seat's secret. A faction is shared, which is safe only because
every holder is entitled to every other holder. No term is a substring of
another; `test_no_term_is_a_substring_of_another` holds that.

**What the substring audit cannot see**, stated rather than hidden: `none` is
not a term (it names an absence, and would flag every table with two
flawless seats), so "this seat has no flaw" is un-auditable by substring. The
eligible list on a task posting narrows ranks by inference without printing a
rank term; that is a derivable read, not a byte leak.

## The knowledge model - keys

Keys are `(axis, seat)`, and `core.observability.find_leaks` treats a key as
opaque: entitlement is membership of the exact key, and the self-skip fires only
on a key equal to the viewer. So `entitled_seats` grants every axis it means,
the viewer's own four included, and a grant in any other shape grants nothing -
`test_every_grant_names_a_key_the_deal_holds` pins that every grant is a key
the deal holds. A fellow's faction is granted as `("faction", fellow)` and
nothing else of that fellow's; `test_each_axis_of_a_fellow_is_audited_separately`
injects the other three and sees each reported under its own key. The rung owes
`core/` nothing.

## The loop

Deterministic referee, no resolution kernel. A round is three phases, each a
choice from a set the referee computes:

1. **ASSIGN** - the referee posts a task and lists the eligible seats (rank at
   or above a floor it draws from the living seats' ranks; the floor is not
   rendered, since a rank name would be a secret term). Every living seat names
   one; plurality carries, ties to the lowest seat. The nominee's rank is then
   shown to the table.
2. **ACT** - the nominee complies (the office scores) or diverts (the nominee's
   faction scores, unrendered). The outcome is public; whose faction gained is
   not, because rendering it would name the nominee's faction.
3. **ACCUSE** - every living seat names a suspect or abstains. A plurality
   suspect holding a flaw is removed, the flaw is shown, the office scores. One
   holding none stays and its faction scores, unrendered.

Four rounds, or fewer if fewer than three seats remain. The office wins ties.

The referee's task stream is seeded from the deal alone, so no seat policy's
draws can move it.

## Gate #1

`play_game` audits every prompt through `core.seam.audit_render` before the
seat's policy sees it, and a leak **raises**. There is no flag to switch it
off. Scripted seats decide from `private_view`, which is the deal filtered
through `entitled_seats` - the same set the audit uses - so a seat policy
cannot hold more than the audit allows.

## What is not decided

Balance: the office wins well over half of scripted games (`eval.run_dossier`).
Accusation is chance-level by construction - a flaw is orthogonal to everything
public - so the rung measures entitlement, not deduction. Whether a model seat
belongs here, and what its prompt says about the rank ladder (which cannot be
rendered whole), is a separate call.
