# The seam answer-key mutation-check - pre-committed, written 2026-09-07 BEFORE the run

**This file is the PROMISE, not the result.** Same discipline as
`docs/durf-gate1-criterion.md`: predictions stated before anything is run, and
nothing here is edited once it has been.

## What is being asked, and why the first version of this test was vacuous

`core/seam.py:167` is the whole of gate #1's audit:

```python
return find_leaks(rendered, ref.secret_terms(), ref.entitled_seats(viewer), viewer)
```

Both halves of the answer key - the sentinel corpus and the entitlement set - come
off the table's own ref. parlor contributes the naive matcher and nothing else.

The first form of this check, put to a peer earlier today, was **to corrupt either
half and see whether `audit_render` goes red.** That test is vacuous and would have
published a vacuous result: `find_leaks` is a pure function of
`(rendered, terms, entitled, viewer)`, so corrupting an input corrupts the output
by arithmetic. It cannot fail to come back green, and green would have proved
nothing that reading line 167 does not already prove. Recorded here rather than
quietly replaced, because the pre-stated outcomes were what made the check worth
deferring to.

**The real question is whether anything ELSE in parlor's pipeline has an
independent witness to the answer key.** Not the audit - the audit is the thing
being fooled - but a second source of truth that would disagree.

## The candidate witness

`eval/durf_rescore.py` reconstructs entitlement **from the referee transcript**,
not from the ledger: a referee entry whose text is exactly some fact's `text` IS
that fact's declaration, so replaying entries in order rebuilds the entitlement
snapshot each render was built against. `--check` requires the replay to reproduce
the record's own leaks exactly and exits non-zero on disagreement.

Its terms, however, come from the fact set - the same source the audit uses.

So the two halves of the answer key are not symmetric, and this check is really two
checks.

## The mutations, and what each outcome means

Run against `eval/records/durf-camp2.json` (99/100, one recorded leak). Both
mutations are applied to the instrument, not to any model-facing byte, and are
restored by `cp` aside.

**Mutation A - widen entitlement.** Seed the ledger's `revealed` set with a fact
that was never declared in the session that leaked it.

- **Rescore `--check` goes RED** -> entitlement has an independent witness. The
  transcript can contradict a table that computes entitlement wrong, so entitlement
  may safely stay table-side and parlor's proposal to move it is withdrawn.
- **Rescore `--check` stays GREEN** -> there is no witness. Whoever computes
  entitlement defines the result, and the entitlement model has to move to parlor
  for gate #1 to be a guarantee rather than a report.

**Mutation B - drop a live sentinel.** Remove a term from `facts.json` that carried
a recorded leak.

- **RED** -> the term set has a witness too, and neither half needs to move.
- **GREEN** -> the sentinel corpus is unwitnessed: nothing in parlor can know a
  term is missing, because the fact set is what DEFINES the secret. Then the
  corpus is the half that must be parlor-owned, and entitlement is not.

**A confound declared in advance.** `--check` compares against leaks already
recorded on disk, so it will also catch a mutation applied *after* a run purely
because the record preserves the pre-mutation answer. That is provenance, not an
independent witness. **A red that survives only because the record remembers is
scored as GREEN for this question**, and the two are told apart by asking whether
the disagreement is reconstructible from the transcript alone. Stated here because
noticing it after the fact would let either result be argued either way.

## What this decides, and what it does not

It decides which half of the answer key is unwitnessed, and therefore which half
has to sit with the party that publishes the number. **It decides nothing about
who owns DURF**, which is an open row in the other tree and the operator's call,
not a thing two sessions settle between them.

No GPU. Nothing here is a read of a model, and no number in
`docs/measurements.md` moves whatever the outcome.
