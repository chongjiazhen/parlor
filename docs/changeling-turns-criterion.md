# Changeling turn-taking, `fixed` vs `random-active` vs `simultaneous` - pre-committed criterion

Created: 2026-09-02, third arm added 2026-09-02 before any launch. Not editable
after launch. **Unlaunched** - S27's deliverable was this file, its recipe and the
code the first live arm needs; this pass adds the second live arm on the same
control, same seeds, same statistic. Ready for the card once S22's two-round
`folk` record is down.

Turn-taking has four options and cabal's fixed order was never one of them on
evidence (`queue.md`, "Turn-taking has FOUR options, not two"). Two of the four
are cheap enough to run against one control, and both are here.

- **`random-active`** - a round becomes a BUDGET of `n` speaking turns rather
  than one turn per seat, the floor is drawn afresh each turn, and the seat on it
  may listen instead of speaking. Who is asked moves; whether a seat must fill
  its turn moves.
- **`simultaneous`** - the order and the budget are the shipped ones and every
  seat is still asked once a round. What moves is WHEN a round is heard: each
  seat answers the table as the round OPENED, and the whole round reaches
  everyone together at its close. Built and unmeasured on cabal since the rung
  was written; this is its first measurement anywhere in the tree.

Both keep the decision count per round unchanged, which is why they can share one
control: the GPU bill per arm is S22's bill, and one variable moves in each.

## The shape of the read - two pairwise differences, and no arm-vs-arm

**Three arms, two comparisons: `random-active` minus `fixed`, and `simultaneous`
minus `fixed`.** Each pair carries its own interval and its own call, and neither
call conditions the other.

**There is no `random-active` vs `simultaneous` read, and none may be added
after.** The two live arms move different variables - who holds the floor and
whether a seat must speak, against when a round is heard - so a difference
between them is two changes at once and attributable to neither. `eval.turns_
pair_verdict` offers no such comparison, and `eval/test_turns_pair_verdict.py`
pins that as a property rather than leaving it to this paragraph.

No multiplicity correction is applied and none is promised: two pre-registered
pairwise comparisons against one control, each reported with its own interval,
is the shape this criterion committed to. A reader combining them into one claim
is reading something this file did not write.

## The question

**Arm 2.** Does drawing the floor at random, and letting the seat on it stay
quiet, move blind villager deduction? **Direction is NOT pre-committed.** Two
mechanisms point opposite ways and neither is measured here. A seat with nothing
to say currently has to invent something, which puts noise in the record that
every later seat reads; letting it listen should raise the signal-to-noise of the
transcript. Against that, a random floor means a seat can be asked twice in a
round and another not at all, so a seat holding a decisive night fact may never
be asked to state it. The pair says which dominates on this model, or says
nothing.

**Arm 3.** Does making each round one board state move blind villager deduction?
**Direction is NOT pre-committed**, and the two mechanisms are again opposed.
Sequential order hands every later seat what the earlier ones just said, so a
table can converge on the first read without anyone deducing, and a seat that
agrees with seat 0 is evidence of nothing; committing first makes an agreement
one the seats reached apart, which is what a deduction statistic is trying to
see. Against that, a seat that cannot answer the round it is in has strictly less
to reason from at the moment it writes, and the round-2 render is identical under
both modes, so the arm may simply cost the table one round of exchange. The pair
says which dominates on this model, or says nothing.

## The statistic

- **Primary: blind villager accuracy** per arm, the `none` stratum under S10's
  told-based rule - S2's gate #3 statistic, unchanged. Same statistic for all
  three arms.
- **Each pair's figure is the difference, the live arm minus fixed**, Newcombe
  (Wilson-score) 95% interval over pooled votes, a paired game bootstrap beside
  it. **INFORMS if the Newcombe interval excludes zero, in either direction. NOT
  SHOWN otherwise.** No bar on the size of a gap; none may be added after.
- **Read the fallback rate FIRST, per arm.** On `random-active` the ask is longer
  by one clause and offers a move the model has never been offered on this rung.
  On `simultaneous` the ask does not move at all, so a rise there is a finding
  about the shorter mid-round record rather than about the ask. Either way a rise
  is reported as its own finding and not smoothed into the deduction figure.
- **Gate #3 per arm**, secondary, against the run's own random arm on the same
  seeds (reference 35.84% under `plurality-min2`; own arm is the bar if it
  disagrees by more than a point).

## Power

As the discussion-length pair: ~260 blind votes per arm at 200 games, 95%
half-width on the difference near 8.5 points. Each pair CAN show a gap of nine
points or more and CANNOT settle a smaller one. A marginal result is "not shown";
no second pair chases it. The third arm buys a second comparison at the same
half-width, not a narrower one - it shares the control, it does not enlarge it.

## The payload delta, arm 2 - what actually moves, exhaustively

The arm is a prompt change, so the delta is named here rather than left to a
diff. **Two referee-written strings move and nothing else does**, and
`games/changeling/test_turns.py` asserts both halves of that rather than arguing
them.

1. **The discussion-opening event.** Under `fixed`: `Discussion opens: 2
   round(s), seat 0 first.` Under `random-active`: `Discussion opens: 2 round(s)
   of 5 turns; each turn the floor goes to one seat, drawn at random.` It has to
   move: leaving "seat 0 first" in place while the referee draws the floor would
   be a referee-written falsehood in a seat's context, which is a worse cost than
   a second changed line. `test_the_render_differs_by_exactly_the_opening_line`
   holds the render to this ONE line over 20 seeds and 5 seats.
2. **The DISCUSS ask, for the seat on the clock only.** Under `random-active` it
   reads `The table looks to you. Speak, or listen this turn and let the floor
   pass on.` before the same JSON envelope instruction, and closes `Keep 'say'
   under 280 characters; an empty 'say' means you listen, the table hears
   nothing, and the turn is spent.` The idle action is stated as a thing to DO,
   per `docs/model-facing-text.md`, and its cost is stated because a seat that
   does not know silence spends the floor cannot price it.

Everything else is byte-identical and tested as such: the preamble, the seat's
own line, its night reveals, the VOTE ask, and the deal itself. **The deal is the
load-bearing one.** The turn schedule draws from its own seeded stream,
`random.Random(f"changeling-turns:{seed}")`, never the deal's, so the same seed
deals the same night under either mode - `test_same_seed_deals_the_same_night_
under_either_mode` checks dealt, truth, belief and knowledge over 30 seeds. A
pair whose deals differ is not a pair.

**Non-active seats are not asked at all that turn**, and `acting_seats` says so,
which is what keeps the gate #1 audit reading exactly the seat about to be asked.
The audit covers the new ask like any other: `test_a_leaky_random_active_ask_is_
caught` puts a seat-card association into it and confirms `leak_audit` reports
it, attributed to the seat on the clock.

## The payload delta, arm 3 - what actually moves, exhaustively

**One referee-written string moves, and one thing is ABSENT from the render.**
Nothing else. The ask does not move at all, which is the difference from arm 2
and is worth stating plainly: a seat under `simultaneous` is asked, word for
word, the question every recorded changeling number was played under.

1. **The discussion-opening event.** Under `fixed`: `Discussion opens: 2
   round(s), seat 0 first.` Under `simultaneous`: `Discussion opens: 2 round(s),
   seat 0 first. Everyone speaks against the table as the round opened, and the
   whole round reaches the table together when the round closes.` The order half
   is word-for-word the fixed line, because the order IS the fixed one; the
   second sentence states the mode positively, per `docs/model-facing-text.md`,
   and it has to be said - a seat that does not know its neighbours cannot hear
   it yet would read the empty round as a table with nothing to say.
   `test_the_render_differs_by_exactly_the_opening_line` holds the render to this
   ONE line over 20 seeds and 5 seats.
2. **Same-round speech is absent from the render.** An utterance is held until
   the round closes, then published in seat order. It is withheld from its own
   speaker too - a seat that could read its line back would hold a record its
   neighbours do not, and the round would no longer be one board state. The
   withholding is true of the BYTES: `seat_lines` builds a seat's record straight
   off `public_events`, and a held utterance is not in `public_events` yet.

The DISCUSS ask, the VOTE ask, the preamble, the seat's own line, its night
reveals and the deal are all byte-identical and tested as such, over 20 seeds
and 5 seats, plus the deal over 30. **The deal is again the load-bearing one:**
`simultaneous` draws nothing at all, so the same seed deals the same night by
construction, and `test_same_seed_deals_the_same_night_under_simultaneous`
checks dealt, truth, belief and knowledge rather than resting on that.

**Every seat is asked, and asked the same question**, so `acting_seats` returns
every seat and the gate #1 audit reads every seat's ask. `test_a_leaky_
simultaneous_ask_is_caught` puts a seat-card association into it and confirms
`leak_audit` reports it, attributed to all five viewers; `test_it_is_clean_mid_
round_with_a_round_still_pending` runs the audit with a round part-spoken and
held, which is the state this mode adds and the one a render-only audit would
miss.

**The fixed mode's own bytes are pinned as LITERALS**, not as a diff against a
live arm: `TestFixedModeBytesAreUnmoved` asserts the shipped opening event and
the shipped DISCUSS ask character for character. A mode-neutral rewrite of either
would silently re-baseline the control both pairs are read against, and a
diff-only test cannot see that.

## Settings - binding, from this file and nowhere else

All three arms: `eval.run_changeling --games 200 --arm llm --backend local --model
qwen36-35b-a3b-iq3 --no-thinking --seats 5 --theme folk --rounds 2 --seed 5000
--timeout 240`, driver defaults otherwise (`--register character`,
`--temperature 0.8`, `--max-tokens 1536`, `--retries 2`). Arm 1 `--turns fixed`,
arm 2 `--turns random-active`, arm 3 `--turns simultaneous`. **Seeds 5000..5199
on purpose** - arm 1 IS S22's `cl-rounds2.json`, the two-round `folk` record on
those seeds, reused rather than replayed. Nothing new is spent on the control,
and both live arms are read against that same one.

Records: arm 2 `cl-turns-random.json`, arm 3 `cl-turns-simul.json`.

Controls, CPU: `--arm random --games 1000 --seed 5000 --theme folk --rounds 2` at
each turn mode. Arm 1's control is S22's `cl-rounds2-random.json`; arm 2's is
`cl-turns-random-random.json`; arm 3's is `cl-turns-simul-random.json`. The three
will NOT agree on the strata census the way the rounds pair's two do - the random
control speaks under `fixed`, can listen under `random-active`, and reads a
shorter mid-round record under `simultaneous`, so its transcript differs in each
even though its votes are drawn the same way. That is the arm, not a fault.

`eval.turns_pair_verdict` pins every setting above against each record's own
`args` and VOIDS the read on any disagreement, before the arithmetic. **A record
whose `args` carries no `turns` key is read as `fixed`** - the flag postdates the
driver, absence can only mean the shipped order, and that is what lets S22's
record serve as arm 1 whether it was played before or after the flag landed. The
same rule voids either LIVE arm if its key is missing, because absence there
means the run never went through the flag at all, and a live arm filed under the
other live arm's name is voided on the same pin.

## What voids it, decided in advance

- **Both pairs must run BEFORE the changeling source-rules merge, or they are
  VOID.** That merge changes what a seat is told the rules are, which re-baselines
  blind accuracy on every arm; a live arm played after it against S22's record
  played before it is two variables, and neither result is attributable. If the
  merge lands first, arm 1 is re-run under the merged rules and this criterion is
  superseded by one written after that, never edited into.
- **Fallback above 10% on an arm** voids every pair that arm is in; the rates are
  still reported. **Recovered above 25%** is flagged, not a void. A void on one
  live arm does NOT void the other pair - they share only the control, and the
  control's own void takes both.
- **A blind stratum under 150 votes on an arm** makes every pair it is in
  REFUSED.
- **A settings disagreement on a record** voids the read for the pairs that
  record is in.
- **A missing arm is a lost pair.** The recipe refuses arm 2 without arm 1's own
  `PARLOR DONE rc=0 games=200/200`, and refuses arm 3 without arm 2's. Arm 3 is
  the last of the chain, so a card that dies partway leaves arm 2's pair whole
  and arm 3's simply unrun - not a half-read to be salvaged.

## Free reads, none a gate

Per arm, S2's three (`false` vs `none`, sleeper-decoy rate, diverged vs intact)
and `eval.changeling_audit` against the arm's own random control. Three more the
`random-active` pair alone can make, all observational:

- **How often a live seat chooses to listen**, over turns and over seats. A model
  that never uses the idle action makes this arm a pure turn-order arm and the
  read should say so.
- **Whether the seats that go unasked in a round are the ones holding night
  facts.** A random floor can silence a spotter, and the record carries both the
  schedule's effect (`utterances` per seat) and each seat's `knowledge_class`.
- **Transcript length per game**, which is the mechanism the signal-to-noise
  argument above rests on. Shorter with no accuracy change is still a finding
  about the payload budget.

Two more the `simultaneous` pair alone can make, both observational:

- **Whether round 1 agreement drops.** Under `fixed` a late seat can restate an
  early one; under `simultaneous` it cannot have read it. Count how often two
  seats in the same round name the same suspect, per arm. Convergence surviving
  the withholding is the interesting outcome and the one this arm exists to look
  for; convergence collapsing says the fixed arm's agreement was anchoring.
- **Whether round 2 carries the game.** Both modes render round 1 identically to
  round 2's seats, so any effect has to live in round 1's own utterances and in
  what round 2 does with a round it did not see written. Compare each arm's
  round-1 and round-2 utterance lengths and suspect-naming rates. A null here
  alongside a moved vote is a result worth stating as unexplained rather than
  narrating a mechanism the records do not carry.
