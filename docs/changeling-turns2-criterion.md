# Changeling turn-taking on Qwen4 - `simultaneous` and `random-active`, each against a fresh `fixed` control

Created: 2026-12-31T23:29:57Z. Rebound to a new model and control 2027-01-01T01:00:49Z, before
any launch. Not editable after the first launch, the control's included.
Verdict tool `eval.turns_pair_verdict`, recipe `eval/runs/changeling-turns2.cmd`.

Supersedes `docs/changeling-turns-criterion.md`, which was never launched and is
void by its own clause. That file still holds the design of the two modes, the
opposed mechanisms, and the payload delta of each arm. **This one binds the model,
the control, the bar, the power, the settings and the voids.**

**Why not `cl-base2`**, which this file first named: its weights left the box on
2026-11-20, so no arm can be played on its model. Nothing below pairs with it.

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

## The model, and the server that makes it repeat

`Qwen4-35B-A3B-STQ-2.750bpw-12GB` on Basalt v0.8.0, thinking off. Pack sha256
`67dd7dce59991038cd34e52a46a12ef51cebe9f1c5863a7328b127237de2518b`, `basalt.exe`
sha256 `ffe8d7317161e25120dbf016fb1603dc4bf2b211e9ad26a517b44179c8f3b057`, plus
the operator's tool-call patch, which no parlor request reaches. Server flags:
`--max-context 262144` `--kv nvfp4` `--ple-io direct` `--reasoning-effort none`
`--expert-cache 4400` `--vision dynamic` `--reproducible`. The driver sends a
temperature and no other sampler field, so the server's top-p 0.95 and top-k 20 apply.

**A seed repeats only from a fresh server.** Measured 2027-01-01 on seeds
5000..5002: with `--reproducible`, a restarted server returned the same three games
word for word, and the same server asked twice returned none. So every run starts
its own server, and nothing else may send it a request: it listens on a private
port, outside the shared router.

## The control is played first, by this recipe

`fixed`, 400 games, seeds 5000..5399. It is a control and not an arm: its gate #3 is
reported, and its blind accuracy is what both pairs subtract. **No live arm launches
before it is terminal.** Before each live arm the recipe checks two things and
refuses on either:

- **The code still writes the control's games**: `eval.replay_prompts` plays its
  moves back and compares every dawn truth and every prompt length.
- **The served model still plays them**: seeds 5000..5002 with `--games 3` and
  `--turns fixed` on a fresh server must equal the control's in every utterance, vote
  and thought (`eval.same_play`). The arm then gets a fresh server of its own.

## The statistic

- **Primary, per pair: blind villager accuracy**, the `none` stratum under S10's
  told-based rule, live arm minus the control. Newcombe 95% interval over pooled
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

`eval.deal_census` on this block: 412 blind-eligible votes over seeds 5000..5399, in
every arm. **The Newcombe half-width is about 6.7 points** if the control lands near
40%. Simulated on two independent arms of 415 from a true 41.55%, the last model's
rate, since this one's is unknown:

| true gap | 0 | 3 | 5 | 7 | 10 | 13 |
|---|---|---|---|---|---|---|
| chance of INFORMS | 5% | 15% | 30% | 53% | 81% | 96% |

**Expected: under five points on both pairs, so NOT SHOWN is likelier than not on
each.** The changeling prompt pairs read so far landed between one and four points,
on another model. **NOT SHOWN here means "no gap of about seven points", never "turn
order does not matter"**, and no second pair chases it.

What the card buys beyond that is the round-1 agreement read below, which is why
`simultaneous` goes first.

## Settings - binding, from this file and nowhere else, in FLAG form

Control: `py -3 -m eval.run_changeling --games 400 --arm llm --backend local
--model Qwen4-35B-A3B-STQ-2.750bpw-12GB --no-thinking --seats 5 --theme folk
--rounds 2 --turns fixed --seed 5000 --timeout 240
--out eval/records/cl-turns2-fixed.json`.

Arm A: the same command with `--turns simultaneous` and
`--out eval/records/cl-turns2-simul.json`. Arm B: `--turns random-active` and
`--out eval/records/cl-turns2-randact.json`.

Driver defaults otherwise, each PINNED at its value: `--register character`
`--phrasing as-is` `--retries 2` `--temperature 0.8` `--max-tokens 1536`,
`--briefing` off, `--notebook` off. `eval.turns_pair_verdict` checks all of them
against each record's own `args` before the arithmetic, and an absent key is a
disagreement, never "off".

**Price**: 57 to 66 s a game over nine games with `--reproducible`, so 6.3 to 7.3 h
a run.

## What voids it, decided in advance

- **The control no longer pairs with the code, or the served model no longer plays
  its games**: that arm is not launched. A rules or prompt change between the two
  arms voids only the later one.
- **Another client reached the server during a run, or the run was resumed or
  restarted partway**: that run is void and is played again from a fresh server.
- **Fallback above 10%** on a live arm voids its pair, and on the control both. Recovered above 25% is
  flagged, not a void.
- **A blind stratum under 150 votes** makes that pair REFUSED.
- **A settings disagreement or an absent pinned key** voids every pair that record
  is in.
- **An arm never launched is NOT RUN.** The other pair stands alone.

## Free reads, none a gate

- **Round-1 agreement, REQUIRED for `simultaneous`**, `eval.round_agreement`. Of
  two seats that each accuse exactly one seat in the same round, how often is it the
  same one? The rule is in that module's docstring and was fixed before any run here.
  Chance is 18.75%, and the last model's `fixed` record read 41/116 = 35.34% in round
  1. Under
  `simultaneous` no seat has read the round it is in, so **a fall toward 18.75%
  says the shipped order's round-1 agreement was seats repeating each other;
  holding at the control's own rate says it came from the night.** The matcher is
  narrow, so the count of speeches that entered is reported beside the rate.
- **`random-active`**: how often a seat listens, and whether seats left unasked in a
  round held night facts.
- Both: speech length per round, village win rate, S2's three (`false` vs `none`,
  sleeper-decoy rate, diverged vs intact), and `eval.changeling_audit` with
  `--reference eval/records/changeling-r5-two-decoupled-5000.json.jsonl`.
