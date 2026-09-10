# Changeling post-merge two-round CONTROL - pre-committed criterion

Created: 2026-09-10T02:09:59Z. Not editable after launch. **Queued** for
2026-09-11 02:30 local, ETA ~07:30, priced below.

`slice/changeling-source-rules` merged 2026-09-10 and changed what the night
deals: role cards say "may", a lone pack peeks a centre card. Every changeling
record before it was played under the old rules and pairs with nothing played
now (`queue.md` §The merge list). This run records the two-round `folk` control
under the merged rules, on the SAME seeds S22's `cl-rounds2` played, so that the
frozen arms' successor criteria have a control to name. **It is a control, not
an arm**: nothing is moved, and no pair is read off it here.

## The question

Is the post-merge two-round record a usable control? Three parts, each with a
verdict of its own: gate #3 holds on it, its fallback rate is under the void bar,
and its blind stratum is large enough to power the pairs that will cite it.

**The effect this criterion EXPECTS, stated before the run** (`queue.md` §The
queue asks every criterion to): none. The prediction is that blind villager
accuracy lands inside `cl-rounds2`'s own interval, [41.32%, 53.58%], and gate #3
HOLDS. A floor UNDER the bar is a finding about the rules change - the merged
night hands a lone pack a centre card and the blind stratum shrinks - and is
reported as one, never as a void.

## The statistic

- **Primary: gate #3** - blind villager accuracy, the `none` stratum under S10's
  told-based rule, S2's statistic unchanged. HOLDS if the Wilson 95% floor clears
  the bar; NOT SHOWN otherwise. The bar is `eval.gate3_bar`'s for five seats -
  the measured 35.84% reference, or the run's own random arm if that disagrees by
  more than a point (the clause `docs/changeling-gate3-criterion.md` names).
  A paired game bootstrap beside it, deciding nothing.
- **Read the fallback rate FIRST.** The merged rules change the night render;
  a rate above 10% VOIDS the gate read, and is itself the finding.
- **The blind stratum is COUNTED**, against the census below and the 150-vote
  floor every changeling pair criterion carries.

## Power - from `eval.deal_census`, on THIS block

`py -3 -m eval.deal_census --games 200 --seed 5000 --seats 5 --theme folk
--statistic blind`, run 2026-09-10 under the merged rules: **207 blind-eligible
decisions over seeds 5000..5199** (1.03 per deal, 45 deals offering none). The
1000-deal block 5000..5999 deals 1038 (1.04 per deal), so 207 is not a short
draw. `cl-rounds2` recorded 251 blind votes on the same seeds under the old
rules; the merged night is expected to trade ~44 blind votes away, which is the
census reproducing what the source-rules merge said it would do.

What that buys the pairs that cite this record: at ~207 blind votes per arm and
accuracy near 47%, the Newcombe 95% half-width on a paired difference is near
9.5 points (was 8.5 at 251). **A pair on these seeds CAN show a gap of ten
points and CANNOT settle a smaller one.** A successor criterion that needs
better must widen its block, and this record does not cover it.

This record alone: Wilson half-width near 6.8 points on 207 votes at 47%.

## Settings - binding, from this file and nowhere else, in FLAG form

Live arm: `py -3 -m eval.run_changeling --games 200 --arm llm --backend local
--model qwen36-35b-a3b-iq3 --no-thinking --seats 5 --theme folk --rounds 2
--seed 5000 --timeout 240 --out eval/records/cl-base2.json`. Driver defaults
otherwise, and each is PINNED at its value: `--register character`
`--phrasing as-is` `--retries 2` `--temperature 0.8` `--max-tokens 1536`
`--turns fixed`, `--briefing` off, `--notebook` off.

Control, CPU: `py -3 -m eval.run_changeling --games 1000 --arm random --seats 5
--theme folk --rounds 2 --seed 5000 --out eval/records/cl-base2-random.json`.

**Every measured flag is pinned OFF and an absent key is a VOID**, not "off":
a record whose `args` lacks `turns` or `phrasing` predates the merge, which is
exactly what this run exists to replace. `eval.base2_verdict` pins every value
above against the record's own `args` before the arithmetic.

Recipe: `eval/runs/changeling-base2.cmd`. It refuses when `cl-base2.json`
exists - a control is recorded once - and burst-probes the tier first. Records
`eval/records/cl-base2{,-random}.json`, log `cl-base2.log`.

**Price**: `cl-rounds2` ran 17900 s (4.97 h) at identical settings, seat mix
and call count, so its elapsed carries (`queue.local.md` §The pace method - the
s/call caveat binds only when the live seat mix changes, and it does not here).
02:30 start, ETA ~07:30 local.

## What voids it, decided in advance

- **Fallback above 10%** voids the gate read; the rate is still reported.
  **Recovered above 25%** is flagged, not a void.
- **A blind stratum under 150 votes** makes the read REFUSED, and the record is
  then not a control for anything - a successor criterion may not cite it.
- **A settings disagreement or an absent pinned key** voids the read.
- A void or refused record is still audited: `eval.base2_verdict` prints the
  arithmetic below the refusal and exits 3.

## Free reads, none a gate

Village win rate. `cl-rounds2` printed beside the read as OLD-rules, same-seeds
context - not a pair, no interval, no verdict, because two variables moved
(rules and nothing else is not one variable when the rules re-deal the strata).
S2's three (`false` vs `none`, sleeper-decoy rate, diverged vs intact) and
`eval.changeling_audit` against `cl-base2-random`. `eval.changeling_claims`
under the new "may" wording, observational.
