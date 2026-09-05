# Changeling notebook pair, `--notebook` vs without - pre-committed criterion

Created: 2026-09-02T11:22:00Z. Not editable after launch. **Unlaunched**; needs one new arm.
S20's deliverable is this file, its recipe, and the port it measures.

The per-seat notebook was built for cabal 2026-08-26 and never measured
(`docs/open-arms.md` §A per-seat private notebook). It is a prompt change, so it
is a MEASURED change; nothing about it is quotable until this arm has read. It was
re-homed to changeling (S1) because a memory that survives the turn is the
largest prompt change on the shelf and this rung measures it at 1/26th of cabal's
GPU cost.

## The question

Does a read a seat wrote down in round 1 change how it votes? A changeling seat
speaks once per round and then points; `think` is dropped every call, so today a
seat re-derives its read from the transcript alone at the vote. The notebook hands
it back its own words. **Direction is NOT pre-committed** - the measured pattern
on this box is that more context is not monotonically good (`AGENTS.md`, the
`_night_against_the_table` inversion), so a notebook that anchors a seat on a
wrong first read is as live as one that carries a right one.

**The sharper hypothesis, recorded before the read:** tracking who moved what is
a working-memory task, so the notebook should move blind villager DEDUCTION more
than the village win rate (`docs/open-arms.md` §"changeling feels random"). The
win rate is printed as a free read so that prediction can be seen to hold or fail;
it decides nothing.

## The statistic

- **Primary: blind villager accuracy** per arm, the `none` stratum under S10's
  told-based rule - S2's gate #3 statistic, unchanged.
- **The pair's figure is the difference, notebook minus without**, Newcombe
  (Wilson-score) 95% interval over pooled votes, a paired game bootstrap beside it.
  **INFORMS if the Newcombe interval excludes zero, in either direction. NOT SHOWN
  otherwise.** No bar on the size of a gap; none may be added after.
- **Read the fallback rate FIRST, per arm.** The notebook adds a field to the ask
  and up to ~1.1 kB to the render at full notebook; a fallback rise on the
  notebook arm is a finding about payload budget, reported as one.
- **Gate #3 per arm**, secondary, against the shared random control on the same
  seeds. Random play writes no notebook, so one control serves both arms.

## Power

As the discussion-length pair: ~260 blind votes per arm at 200 games, 95%
half-width on the difference near 8.5 points. The pair CAN show a gap of nine
points or more and CANNOT settle a smaller one. A marginal result is "not shown";
no second pair chases it.

## Settings - binding, from this file and nowhere else

**The control arm IS S22's two-round record**, `eval/records/cl-rounds2.json`:
`eval.run_changeling --games 200 --arm llm --backend local --model
qwen36-35b-a3b-iq3 --no-thinking --seats 5 --theme folk --rounds 2 --seed 5000
--timeout 240`, driver defaults otherwise (`docs/changeling-rounds-pair-criterion.md`).
This file is written before that record exists; it is cited, not chosen. Its
`args` predates the `--notebook` flag and carries no such key; the scorer reads
that absence as off, and a test holds the reading.

**The one new arm**: identical, plus `--notebook`, record
`eval/records/cl-notebook.json`. Seeds 5000..5199, the same seeds. Control:
`eval/records/cl-rounds2-random.json`, S22's, shared.

Notebook caps are `core/notebook.py`'s: 160 characters a line, the last 6 lines,
stamped with the round they were written in. The ask names the field in both
phases and is byte-identical across seats; `test_referee` holds both, and holds
that the notebook leaves the audit view with speech.

`eval.notebook_pair_verdict` pins every setting above against each record's own
`args` and VOIDS the read on any disagreement, before the arithmetic.

Recipe: `eval/runs/changeling-notebook-arm.cmd <predecessor-log>`. It refuses
while `cl-rounds2.log` lacks `PARLOR DONE rc=0 games=200/200` or the predecessor
log lacks a PARLOR done marker - one card, one lane. Hand it to the chain waiter.

**Run it BEFORE the changeling source rules merge** (`slice/changeling-source-rules`).
That merge changes what a lone pack learns at night, which moves the strata and
the control's meaning; a notebook arm played under the new rules against a control
played under the old ones has two variables and is VOID. The verdict cannot see a
rules change in `args`, so this is a launch-order obligation, not a pin.

## What voids it, decided in advance

- **Fallback above 10% on either arm** voids the pair's difference; the rates
  are still reported. **Recovered above 25%** is flagged, not a void.
- **A blind stratum under 150 votes on either arm** makes the pair REFUSED.
- **A settings disagreement on either record** voids the read.
- **Launched after the source-rules merge** voids the read; the row that
  launches it says so.

## Free reads, none a gate

Village win rate per arm, printed by the verdict against the hypothesis above.
Per arm, S2's three (`false` vs `none`, sleeper-decoy rate, diverged vs intact)
and `eval.changeling_audit`. One this pair alone can make: what seats WRITE -
the `note` field rides on every Decision in the JSONL, so how often a note names
a seat, and whether the vote follows the last note, are both readable off the
record with no further GPU. Observational.
