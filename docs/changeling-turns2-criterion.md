# Changeling turn-taking on the merged rules - `simultaneous` and `random-active`, each against `cl-base2`

Created: 2026-12-31T23:29:57Z. Not editable after the first launch. Unlaunched.
Amended before launch, 2027-01-01: the served-model gate.
Verdict tool `eval.turns_pair_verdict`, recipe `eval/runs/changeling-turns2.cmd`.

Supersedes `docs/changeling-turns-criterion.md`, which was never launched and is
void by its own clause: it paired against `cl-rounds2`, and the source-rules merge
of 2026-09-10 landed first. That file still holds the design of the two modes, the
opposed mechanisms, and the payload delta of each arm. **This one binds the
control, the bar, the power, the settings and the voids.**

## The question

Two arms, two pairs, one control:

- **`simultaneous` minus `fixed`.** Every seat answers the table as the round
  opened, and the round publishes at its close.
- **`random-active` minus `fixed`.** A round is five turns, the floor is drawn
  each turn, and the seat on it may listen.

Does either move blind villager accuracy? Direction is not pre-committed. There is
no arm-vs-arm read and none may be added: the two move different variables. No
multiplicity correction is applied, so a reader joining the two calls into one
claim is reading something this file did not write.

## The control is `cl-base2`, already played

200 games, seeds 5000..5199, 197 scored, fallback 0.77%, blind accuracy
**86/207 = 41.55%** [35.05%, 48.35%]. It is reused, not replayed.

- **Its gate #3 HOLDS is withdrawn** (`docs/measurements.md`, 2027-01-01) and that
  does not touch these pairs: a pair is a difference on identical deals and the bar
  cancels out of it.
- **It pairs with today's code, checked and not assumed.** `eval.replay_prompts`
  plays its recorded moves back through the referee: 200/200 dawn truths match, and
  2769/2769 prompts match in length (231 more carried a refusal and were skipped).
  The recipe runs that check before every launch and refuses on a mismatch.
- **The served model must play the control's games, not only carry its name.** A
  local run is a function of its seed, so before each arm the recipe replays seeds
  5000..5002 with `--games 3` `--turns fixed` into `<record>-probe.json`, and
  `eval.same_play` requires every utterance, vote and thought to equal
  `cl-base2`'s. The control's weights are
  `Qwen3.6-35B-A3B-Claude-4.7-Opus-Reasoning-Distilled-APEX-I-Mini.gguf`, sha256
  `ce6f5471...d952c3`, on llama.cpp b10342.
- One difference is known and accepted: its 23 fallback decisions drew from the
  deal's own random stream, and a live arm's now draw from their own.

## The statistic

- **Primary, per pair: blind villager accuracy**, the `none` stratum under S10's
  told-based rule, live arm minus `cl-base2`. Newcombe 95% interval over pooled
  votes; a paired game bootstrap prints beside it and never decides. **INFORMS if
  the Newcombe interval excludes zero in either direction, NOT SHOWN otherwise.**
- **Read the fallback rate FIRST, per arm**, and report a rise as its own finding.
- **Gate #3 per arm, secondary.** HOLDS if the Wilson 95% floor clears the bar. The
  bar is `eval.gate3_bar.control_bar` on 4000 random games, and those are already
  measured: 1499/4194 = 35.74% [34.30%, 37.20%] at five seats and two rounds
  (`docs/measurements.md`, "changeling random baselines, DECOUPLED"). It does not
  separate from 35.84%, so **the bar is 35.84% for every arm**. No arm runs its own
  random control: a random vote reads neither the order nor the transcript, and
  1000 games under `simultaneous` returned `fixed`'s 387/1038 exactly.

## Power, and the effect EXPECTED

Same deals, so each arm holds 207 blind votes. Against 86/207 a live arm INFORMS at
106/207 (51.21%) or above, or at 66/207 (31.88%) or below: **a gap of 9.7 points
either way**. Simulated on two independent arms of 207:

| true gap | 0 | 3 | 5 | 10 | 13 | 15 |
|---|---|---|---|---|---|---|
| chance of INFORMS | 5% | 10% | 19% | 55% | 79% | 87% |

**Expected: under five points on both pairs, so NOT SHOWN on both.** The changeling
prompt pairs read so far landed between one and four points (skin +1.2, notebook
-3.6, rounds under three). Turn order is a bigger change than a wording, which is
an argument and not a measurement. **NOT SHOWN here means "no gap of about ten
points", never "turn order does not matter"**, and no second pair chases it.

What the card buys beyond that is the round-1 agreement read below, which is why
`simultaneous` goes first.

## Settings - binding, from this file and nowhere else, in FLAG form

Arm A: `py -3 -m eval.run_changeling --games 200 --arm llm --backend local
--model qwen36-35b-a3b-iq3 --no-thinking --seats 5 --theme folk --rounds 2
--turns simultaneous --seed 5000 --timeout 240
--out eval/records/cl-turns2-simul.json`.

Arm B: the same command with `--turns random-active` and
`--out eval/records/cl-turns2-randact.json`.

Driver defaults otherwise, each PINNED at its value: `--register character`
`--phrasing as-is` `--retries 2` `--temperature 0.8` `--max-tokens 1536`,
`--briefing` off, `--notebook` off. `eval.turns_pair_verdict` checks all of them
against each record's own `args` before the arithmetic, and an absent key is a
disagreement, never "off".

**Price**: `cl-base2` ran 16910 s (4.70 h) at the same call count, so about 4.7 h
an arm. A listened turn still costs its call.

## What voids it, decided in advance

- **`cl-base2` no longer pairs with the code at launch**: `eval.replay_prompts`
  exits nonzero. That arm is not launched, and a rules or prompt change between the
  two arms voids only the later one.
- **The served model does not reproduce the control's three games**: that arm is
  not launched.
- **Fallback above 10% on a live arm** voids its pair. Recovered above 25% is
  flagged, not a void.
- **A blind stratum under 150 votes** makes that pair REFUSED.
- **A settings disagreement or an absent pinned key** voids every pair that record
  is in.
- **An arm never launched is NOT RUN.** The other pair stands alone.

## Free reads, none a gate

- **Round-1 agreement, REQUIRED for `simultaneous`**, `eval.round_agreement`. Of
  two seats that each accuse exactly one seat in the same round, how often is it the
  same one? The rule is in that module's docstring and was fixed before any live arm
  played. The control reads round 1 **41/116 = 35.34%** [26.26%, 45.16%] and round
  2 213/508 = 41.93% [37.04%, 46.95%], against 18.75% by chance. Under
  `simultaneous` no seat has read the round it is in, so **a fall toward 18.75%
  says the shipped order's round-1 agreement was seats repeating each other;
  holding near 35% says it came from the night.** The matcher reads only 203 of the
  control's 1000 round-1 speeches, so this resolves a collapse and not a dip, and
  the count of speeches that entered is reported beside the rate.
- **`random-active`**: how often a seat listens, and whether seats left unasked in a
  round held night facts.
- Both: speech length per round, village win rate, S2's three (`false` vs `none`,
  sleeper-decoy rate, diverged vs intact), and `eval.changeling_audit` with
  `--reference eval/records/changeling-r5-two-decoupled-5000.json.jsonl`.
