# Changeling gate #2 on deck B, as a pair - pre-committed

Created: 2026-09-06T03:25:58Z. **Not editable after launch. Unlaunched**; needs
one new arm.

`AGENTS.md` makes this file - not `queue.md`, not the launcher's defaults - the
only binding statement of N, temperature and flags.

## Why this arm, and what `kin1` could not say

`kin1` read gate #3 HOLDS on `SETUP_7_KIN` (`docs/measurements.md` 2026-09-06)
and gate #2 became readable with it: pack 56.35% [49.36%, 63.08%] live against
65.99% [59.12%, 72.24%] on the paired random arm. **That comparison moves BOTH
populations at once** - a live pack against a live village, versus a random pack
against a random village - so it is the all-random REFERENCE the S5 criterion
already refuses as a control, and it cannot say whether the pack got worse or the
village got better.

The design that separates them is `docs/changeling-gate2-pair-criterion.md`: hold
the village fixed and move only the side under test. On `SETUP_5` that pair READ
**-17.86%** [-27.10%, -8.15%] (2026-09-03) - the live pack costs itself 17.9
points against the same live village. **So "the pack does worse than random" is
already established on the five-seat deck and is not a deck B finding.** What is
unknown is whether deck B changes the size of it, and that is what this arm is
for.

## The question

Against the SAME live village on `SETUP_7_KIN`, does a live pack win more often
than a pack played at random? Both arms share seeds, deck, rounds, model and
settings; the only thing that moves is who is behind the pack seats.

**Direction is pre-committed for the READING, not for the call.** The interval
excluding zero in either direction INFORMS. Above zero reads "the pack's play
contributes"; below zero reads "the pack's play costs it against this village",
which is a finding about the model rather than a failure of the instrument.

## The statistic

- **Pack win rate on the scored denominator** (games with a wolf at dawn), per
  arm - the gate #2 statistic the scorer already publishes.
- **The pair's figure is the difference, live pack minus random pack**, Newcombe
  (Wilson-score) 95% interval over games, a paired game bootstrap beside it.
  **INFORMS if the Newcombe interval excludes zero. NOT SHOWN otherwise.** No bar
  on the size of the gap; `rate_ok`'s 5% CI-floor bar is not adopted here either.
- **Read the fallback rate FIRST, per arm.**
- **The all-random control is a REFERENCE beside it, never deciding**:
  `kin1-random`, the same seeds. It is what `kin1`'s own log compared against, and
  naming it a reference here is the correction that comparison needs.
- **Pairing is COUNTED, not assumed.** Same seed means the same deal - and on this
  deck the deal includes `require_seated_kin`'s retry loop, which is seeded too -
  so dawn truth should agree game by game. The verdict prints how many pairs
  share their dawn truth; a shortfall is reported as a weakening of the pair,
  never smoothed.

## The cross-deck contrast - stated in advance, with what it cannot do

The question this arm was raised by is whether the pack is losing more on deck B,
and if so whether the `kindred` pair narrows its cover or seven seats is simply a
harder table to lie at. **This design can answer the first and NOT the second.**

- **Deck B's difference against `SETUP_5`'s -17.86%** is the contrast, reported
  as two differences with their intervals and **no bar**. Its standard error is
  the two pairs' added in quadrature, ~6.9 points, so the 95% half-width is
  **~13.5 points**: it CAN see the pack's contribution change by more than that
  and CANNOT settle a modest deck effect. Say so in the read.
- **It confounds table size with the card**, because deck B differs from
  `SETUP_5` in both. Nothing here separates them and no sentence in the writeup
  may imply otherwise.
- **The deck's own control is underpowered and is pre-registered as such.**
  `require_seated_kin` centres both `kindred` in ~12.4% of deals, which is seven
  seats with no pair - the right internal contrast, at ~25 scored games per arm.
  At that N a pack-win-rate interval spans ~40 points. **It is reported as two
  rates and named NOT READABLE**, and may not be promoted after the fact. Powering
  it needs ~1500 games an arm, ~50 h of card each at this arm's measured rate, and
  the cheap answer is a seven-seat deck with no `kindred` - which does not exist,
  and would owe its own `--arm random` sweep and its own gate #3 before any gate
  #2 could be read on it.

## Power, and the effect this arm EXPECTS

Stating the MDE alone is what `docs/open-arms.md` flags as the gap in this
program, so both are here.

- **~197 scored games per arm** at 200 played (`kin1` landed exactly that).
- For two win rates near 56% and 68%, the standard error of the difference is
  ~4.9 points and the 95% half-width is **~9.5 points**. The pair CAN show a
  ten-point contribution and CANNOT settle a smaller one.
- **Expected effect: near -17.9 points**, the figure the same design measured on
  `SETUP_5`, and there is no reason on the table to expect deck B to shrink it.
  An expected effect at roughly twice the MDE is why this arm is worth the card;
  an arm whose expectation sat inside its own half-width would not be.
- **A marginal result is "not shown"** and no second pair chases it.

## Settings - binding, from this file and nowhere else

**The live-pack arm IS `kin1`**, `eval/records/kin1.json`, already on disk and
cited rather than chosen: `--games 200 --arm llm --backend local --model
qwen36-35b-a3b-iq3 --no-thinking --seats 7 --rounds 2 --seed 14000 --temperature
0.8 --max-tokens 1536 --timeout 240`, **no `--theme`** (its record carries
`theme: null`; the S5 pair ran `folk` and this one does not).

**The one new arm**: identical in every value above, `--arm llm-village`, record
`eval/records/kin-gate2-village.json`. Village seats by DAWN TRUTH are live, pack
seats are `RandomPolicy` - a random pack says one of the stock lines and votes a
random legal seat.

**Budget ~5.5 h**, and judge progress by the run's own log, never a process probe.
Priced from measured per-call cost rather than assumed: `kin1` spent 24000 s over
4498 upstream calls (5.34 s/call) and the `SETUP_5` pair's village arm made 69.5%
of its live twin's calls, so ~3150 calls at ~5.4 s is ~17000 s.

Recipe `eval/runs/changeling-kin-gate2.cmd`, every value a copy of this file's. It
refuses unless `kin1.log` carries `PARLOR DONE rc=0 games=200/200` - the record it
pairs against must exist - and unless the destination JSON is absent.

**Entry condition: no changeling arm in flight**, and the card is one GPU served
serially.

## What voids it, decided in advance

- **Fallback above 10% on either arm** voids the difference; the rates still
  print, with the arithmetic below the refusal (`AGENTS.md`).
- **Recovered above 25%** is FLAGGED beside the verdict, not a void.
- **Fewer than 190 scored games on either arm** makes the pair REFUSED.
- **A settings disagreement on either record** voids the read, checked before any
  figure.
- **Any leak raises.** Gate #1 audits every turn by default and a leak is never
  scored.
- **Gate #2 is conditional on gate #3, and the condition is met for the live
  arm**: `kin1` holds it. The village arm's own gate #3 is a free read below and
  is not a condition on this pair - if it fails to clear, that IS the reading,
  the way it was on `SETUP_5`.

## Free reads, none a gate

- **Blind villager accuracy per arm.** The village is the same population on
  both, so a gap says the pack's play changed what the village had to work with.
  On `SETUP_5` this was the read that carried the mechanism: 47.41% with a live
  pack against 31.08% with a random one. Read deck B's against the bar in force
  under `docs/changeling-kindred-criterion.md`'s own-arm clause, not against
  `SETUP_5`'s.
- **`eval.changeling_audit` on the village arm** - how a live village votes when
  the pack's speech carries no intent at all. Its `partner` rate on this arm is a
  RANDOM pack's rate and is therefore a baseline, not a behaviour.
- **The `kindred` fellow-vote rate on the village arm**, against `kin1`'s 6.18%
  and the random control's 11.52% on the same deals - whether a `kindred` still
  acts on the told fact when the pack is unreadable.

Each prints its interval and no verdict line, and none may be promoted to a gate
after the fact.

## The verdict tool

`eval.kin_gate2_verdict`, and nothing else. `eval.gate2_pair_verdict` is pinned
to the `SETUP_5` pair's records and settings and must NOT be pointed at these -
one verdict module per criterion, the reason `eval/kin_verdict.py` is not
`eval/waker_verdict.py` with a deck argument.

**Built 2026-09-06, before the arm exists**, against synthetic records
(`eval/test_kin_gate2_verdict.py`), so the arithmetic cannot be edited to agree
with a result. It prints `no record ... - the arm has not been run` at exit 1
until the record lands. Adding it to this file is not an edit to the promise: the
criterion named the tool it was owed and this says which name it took.
