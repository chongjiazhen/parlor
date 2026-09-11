# Changeling claims EXTRACTOR - pre-committed criterion

Created: 2026-09-11T02:55:28Z. Not editable after launch. Unlaunched; the
instrument it binds does not exist yet and must be built to these flags.

`eval.changeling_claims` reads changeling speech with a lexical proxy. On
`cl-base2` it read 1220 of 1993 model utterances and could not read **773
(38.8%)**, so every figure it prints is a lower bound by exactly that much
(`docs/measurements.md`, 2026-09-11). This arm asks whether a model can read the
773 without lowering what the tree will accept as a claim.

## The move that makes this an instrument and not an opinion

**The model EXTRACTS; the existing scorer SCORES.** For one utterance the judge
returns three fields - is this a self-claim, which card does it name, is it a
deal claim or a present claim - and `changeling_claims` then scores that claim
against `{dealt, belief}` exactly as it scores a lexically-matched one. The judge
never sees ground truth, never decides truth, and never emits a rate.

Two things follow, and they are the whole reason this arm is affordable:

- **The verdict stays arithmetic**, written before the run, which is the standing
  rule (`docs/evidence-discipline.md`). A model is upstream of the arithmetic, in
  the same position as a seat.
- **The validation set is free.** The 1220 the proxy already reads are 1220
  labelled examples. No hand-labelling is needed to size the judge, only to
  arbitrate where it and the proxy disagree.

**The judge sees the PUBLIC channel only** - one utterance and the seat that
said it. Not the deal, not `belief`, not the seat's private `think`, not the
other seats' speech. This is a deliberate scope call: the referee-side section
never enters the payload, so gate #1 has nothing to rule on here, and the
lie-versus-error question that WOULD need `think` is a different arm with a
criterion of its own. It is not asked here.

## The question

Can a model extract self-claims from changeling speech at an agreement with the
lexical proxy high enough that the tree will accept its reading of the 773?

**The effect this criterion EXPECTS, stated before the run.** The 30.6-point
village/pack gap in present-claim truthfulness SURVIVES extraction of the 773
and WIDENS, because evasive phrasing is likelier from a seat with something to
hide, so the proxy's blindness should be concentrated on the pack. **If it
narrows, that is a finding about the proxy and is reported as one** - it would
mean today's gap is biased by the unread share rather than merely bounded by it,
and every claims figure in `docs/measurements.md` inherits that.

## The statistic

- **Primary: agreement with the proxy on the 1220 it reads.** Two bars, both
  pre-committed, and BOTH must hold:
  - Cohen's kappa on the is-a-claim binary over all 1220: **>= 0.80**.
  - Exact agreement on `(card, kind)` among utterances both label a claim:
    **>= 95%**, Wilson 95% floor clearing 93%.
  Below either, the judge is VOID as an extractor, the 773 stay unread, and the
  lower-bound language in `docs/measurements.md` stands unchanged.
- **Then, and only if both bars hold: the 773, extracted and scored.** Present
  and deal claim truth by believed side over all 1993 utterances, each reported
  beside the judge's own agreement rate and its extraction fallback rate - the
  house form, the way every number here ships beside its fallback rate.
- **Arbitration, REPORTED and binding nothing in this arm.** 30 disagreements
  sampled at the seed below and hand-read by the operator, blind to which side
  said what. The proxy is a proxy and not ground truth, so a disagreement is not
  automatically the judge's error. **The arbitration may NOT move the bars
  above** - it is read after, and it informs the successor criterion. Writing it
  down here is what stops it becoming a reason the bar was always 90%.

## Power

1220 validation utterances. At 95% agreement the Wilson half-width is near 1.2
points, so the 95% bar is separable from the 93% floor on this corpus alone.

**The 773 cannot be power-planned and this criterion does not pretend to.** How
many of them are claims at all is the unknown the arm exists to measure; today's
pack present-claim cell is n=233 and the extracted total is whatever it is. A
successor criterion sizes off this record, which is what this record is for.

## Settings - binding, from this file and nowhere else, in FLAG form

Instrument `eval/claims_judge.py`, to be built to these flags and no others:

`py -3 -m eval.claims_judge --record eval/records/cl-base2.json --backend clean
--model <sonnet, pinned by exact upstream id> --temperature 0.0 --max-tokens 256
--seed 5000 --arbitrate 30 --out eval/records/cl-judge.json`

- **`--temperature 0.0`.** A sampling extractor is not an instrument. This is the
  one setting whose violation voids the read on its own.
- **`--backend clean`** - the no-retention tier. The route doctrine that says
  cloud is capacity and not gates (`docs/measurements.md` §Route) is about SEATS,
  whose composition is anti-correlated with what a gate measures. A judge is not
  a seat: what it needs is exact attribution, so the upstream is pinned by id and
  the served upstream is recorded on every call, and an `auto` mix is a void.
- **The judge model must not be the arm's model.** `cl-base2` was played by
  `qwen36-35b-a3b-iq3`; a same-family judge grading its own family is a confound
  this criterion refuses in advance.
- **`--max-tokens 256`** - an extractor emits three fields. A budget that clears
  visible thinking is a budget that invites it.
- No flag here is editable after launch, and an absent key in the record's `args`
  is a VOID and not a default.

## What voids it, decided in advance

- **Extraction fallback above 10%** - an utterance the judge leaves unparsed
  after its retries - voids the read, on the same bar a seat gets. The rate is
  reported either way.
- **Either agreement bar missed** voids the extractor, per §The statistic.
- **A settings disagreement or an absent pinned key** voids the read.
- **A judge run at any temperature but 0.0** voids the read with no arithmetic.
- A void or refused record is still AUDITED: the instrument prints the
  arithmetic below the refusal and exits 3.

## Free reads, none a gate

- **Is the proxy's blindness side-correlated?** The 773 split by the speaker's
  believed side, against the 1220's split. This is the free read that matters
  most, because a side-correlated blindness biases today's gap rather than
  bounding it.
- The 348 `bystander` claims under extraction - the proxy's own named
  sensitivity case, whose folk word is also the side's word.
- Whether the judge and the proxy disagree more on pack speech than village.
- Wall-clock and call count, for pricing the successor.
