# Do changeling seats repeat each other? - `simultaneous` against `fixed`, long speeches sent back

Created: 2027-01-02T02:23:55Z, before any launch. Not editable after the first launch, the
control's included. Verdict tool `eval.repeat_verdict`, recipe
`eval/runs/changeling-repeat.cmd`.

**Why this exists.** On seeds 5000..5399 two seats accusing in the same round named
the same seat less often when they could not hear the round: 35.3% against 47.6%
over both rounds (`docs/measurements.md`, "changeling round agreement under a
BROADER matcher"). The matcher was written after those records were read, and 78% of
their speeches were cut mid-sentence. This plays the question again on fresh seeds,
with whole speeches and everything named first. Nothing here pools with that record.

## The question

Does hearing the round raise how often seats accuse the same seat? Under `fixed` a
seat speaks after hearing the seats before it. Under `simultaneous` it answers the
table as the round opened. Both arms deal the same cards, so the night gives both the
same reasons to agree.

**What a difference would mean, and what it would not.** It says hearing the others
moves whom a seat accuses. It does not say the seat is copying: following a Seer's
claim and echoing a guess look the same here. The free read on agreed-on seats is
where those two come apart, and it is not a verdict.

## The statistic

Two seats in one round that each accuse exactly one other seat, by `eval.accusations`,
form a pair; the pair agrees when they name the same seat. **Primary: the agreement
rate pooled over both rounds, `simultaneous` minus `fixed`, with a 95% bootstrap that
resamples games and keeps each seed's two plays together.**

- **INFORMS** if that interval excludes zero **and** each round's own difference has
  the same sign. The two arms spread their pairs over the rounds differently, so a
  pooled gap the rounds disagree on is a change in the mix.
- **NOT SHOWN** otherwise. Either direction counts. The expected one is down.
- Round 1 alone and round 2 alone print with intervals and are never called.

Chance is 18.75%, and no call rests on it: seats share a table, so they agree above it
without hearing each other.

## The matcher is checked before any rate is seen

The matcher is frozen at `aa1f1f5160858592`, as `eval.repeat_verdict.rules_sha` reads it.
It was right on 27 of 36 entering speeches, all of them on the cut text, so it is
checked again on this text:

1. When both runs are terminal, `eval.repeat_verdict --draw` prints 150 speeches from
   each arm, shuffled, without the arm or the matcher's answer.
2. Whoever labels them writes the seats each speech accuses, by the rule in
   `eval.accusations`' docstring, to `eval/repeat_labels.json`, and commits it.
3. Only then does the verdict print a rate. It withholds them until the file exists.

**REFUSED** if fewer than 60% of entering speeches are right on either arm, or if the
two arms' shares differ with a Newcombe 95% interval that excludes zero. At about 50
entering speeches an arm that second check sees a gap of about 18 points and misses a
smaller one. The labels are not redone once a rate has printed.

## Power, and the effect EXPECTED

Simulated by resampling the seed-5000 records, 300 games an arm, whose pooled gap was
-12.3 points:

| share of that gap that is real | 0 | 1/4 | 1/2 | 3/4 | all |
|---|---|---|---|---|---|
| mean gap, points | 0 | -3 | -5 | -9 | -12 |
| chance of INFORMS | 5% | 14% | 40% | 73% | 97% |

**Expected: a smaller gap than the first, since a pattern found by looking shrinks
when it is played again.** So NOT SHOWN means "no gap of about nine points", never
"seats do not repeat each other". Whole speeches may enter the matcher more or less
often than cut ones, which the simulation cannot see. Round 1 alone would catch the
full gap about half the time, which is why it is not the primary.

## The model, and the server

As `docs/changeling-turns2-criterion.md` binds them, unchanged: the same pack and
`basalt.exe` hashes, the same server flags with `--reproducible`, a fresh server for
every run, and nothing else sending it a request.

## Settings - binding

Control, played first: `py -3 -m eval.run_changeling --games 300 --arm llm
--backend local --model Qwen4-35B-A3B-STQ-2.750bpw-12GB --no-thinking --seats 5
--theme folk --rounds 2 --turns fixed --seed 30000 --overlong resend --timeout 240
--out eval/records/cl-repeat-fixed.json`.

Arm: the same command with `--turns simultaneous` and
`--out eval/records/cl-repeat-simul.json`.

Driver defaults otherwise, each PINNED at its value: `--register character`
`--phrasing as-is` `--retries 2` `--temperature 0.8` `--max-tokens 1536`,
`--briefing` off, `--notebook` off. An absent key is a disagreement, never "off".

Before the arm, the recipe replays the control through the checkout
(`eval.replay_prompts`) and plays seeds 30000..30002 again on a fresh server
(`eval.same_play`), and refuses on either.

**Price**: 83 s a game over five games, so about 7 h a run, one run a night.

## What voids it, decided in advance

- **Fallback above 10%** on either arm.
- **More than 5% of an arm's speeches still cut** after their resends.
- **A settings disagreement, an absent pinned key, an errored game, or a record that
  is not games 0..299.**
- **A changed matcher.**
- **Another client reached the server, or a run was resumed or restarted partway.**
  That run is played again from a fresh server.
- **Under 150 pairs** on either arm is REFUSED. The seed-5000 records gave 912 and
  1287 over 400 games.
- **The control no longer pairs, or the served model no longer plays its games**: the
  arm is not launched.

## Free reads, none a verdict

- **How often the agreed-on seat held pack at dawn**, per arm. Agreement that hearing
  adds and that lands on the pack no more often is echo; landing more often is
  information passing.
- Blind villager accuracy with its Wilson interval, for the record. These arms are
  not powered for it and no gate is called.
- The same agreement under `eval.round_agreement`'s narrow rule.
