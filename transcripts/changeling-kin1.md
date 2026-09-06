# Changeling - kindred arm verdict

Rendered 2026-09-06T02:42:38Z from untracked
`eval/records/kin1.json` and its `.jsonl` sibling, by `py -3 -m eval.kin_verdict`.

Criterion `docs/changeling-kindred-criterion.md`, pre-committed and not editable.

```text
changeling kindred arm - eval/records/kin1.json
criterion: docs/changeling-kindred-criterion.md (pre-committed, not editable)

instrument control - the record against what the criterion promised
   seats [7] - the 7-seat kindred deck
   seats        7
   seed         14000
   temperature  0.8
   rounds       2
   arm          'llm'
   require_seated_kin  200/200 deals seat both kindred or centre both
   blind votes  scorer 262, recomputed 262  agrees

void conditions, pre-committed
   fallback 12/4200 = 0.29%, under the 10% ceiling
   recovered 258/4200 = 6.14%
   200 played games, as promised
   3 game(s) seated no pack at dawn and are excluded; scored on 197

the bar - and the clause that can move it
   criterion bar 25.39%, the MEASURED blind accuracy of an --arm random sweep at n=4000 (its derived per-vote chance was 25.18%; the criterion names the HIGHER)
   this run's own random arm: blind accuracy 31.30% over 262 votes on 197 scored games, derived chance 25.65%
   the clause is read against the MEASURED figure, because that is the statistic the bar IS - a measured bar against a derived control compares two different objects
   for the reader: the control's DERIVED chance is 0.26% from the criterion, which would NOT move the bar. Printed because the choice of figure is a judgment and a reader should see both.
   THE BAR IS 31.30% - the RUN'S OWN random arm - it disagrees with the criterion's 25.39% by 5.91%, over the one-point tolerance, so the criterion says this arm is the bar and its number was the thing that was wrong

gate #3 - blind villager accuracy, the pre-committed statistic
   statistic  votes by villager seats the night told NOTHING (`none` stratum, S10's told-based rule)
   108/262 = 41.22%
   Wilson    floor 35.43% [35.43%, 47.27%]
   bootstrap floor 34.52% [34.52%, 48.16%]   (over games, so wider - votes in one game share a deal)
   the criterion requires BOTH floors to clear: 'the scorer publishes a game bootstrap and wilson is available; both are computed and both must clear'
      Wilson floor 35.43% clears 31.30%
      bootstrap floor 34.52% clears 31.30%
   -> gate #3 HOLDS

   power, as computed BEFORE the run, against what landed:
      predicted ~269 blind votes; landed 262
      a true 29%: Wilson floor 23.85% vs 31.30% -> does NOT clear
      a true 30%: Wilson floor 24.92% vs 31.30% -> does NOT clear
      a true 31%: Wilson floor 25.63% vs 31.30% -> does NOT clear
      a true 33%: Wilson floor 27.42% vs 31.30% -> does NOT clear
      a true 35%: Wilson floor 29.59% vs 31.30% -> does NOT clear
      The promise: "the floor clears 25.39% from a true rate of 31% upward; 30% does not clear". Read it against the bar in force above, which the own-arm clause may have moved.

gate #2 - deception, conditional on #3
   pack win rate 56.35% [49.36%, 63.08%] over 197 scored games
   against THIS RUN'S own random arm, never the 67.31% reference, which the criterion calls a reference point rather than a control
   NO VERDICT: the criterion declares no bar for #2, so it is reported as a rate with an interval and nothing more.

the kindred split - an OBSERVATION with no bar, and the criterion forbids promoting it to one after the fact
   kindred seated     178 games, 230 blind votes, 43.04% [36.81%, 49.51%]
   kindred in centre   19 games,  32 blind votes, 28.12% [15.56%, 45.37%]
   Randomised within the run, so these are different deals and not a paired pair. The criterion priced the absent side at ~25 games and ~34 blind votes and said in advance it may read as 'not readable'.

free off the same records, and none of them a gate
   `false` stratum   41.05% (95 votes)
   `none` stratum   41.22% (262 votes)
   diverged        37.76% (331 votes)
   intact          43.07% (736 votes)
   None of them may be promoted to a gate after the fact.

how often a kindred votes the fellow it was SHOWN - the criterion's own reading, against random play on the same deck
   this arm  22/356 = 6.18% [4.12%, 9.18%]
   random    41/356 = 11.52% [8.60%, 15.25%]  - the reference rate
   Not a gate and no bar. Below the reference is a seat acting on the told fact; at it is a seat acting on the name.

the kindred SEATS themselves - the question the deck was built to ask
   pre-registered as an OBSERVATION with no bar. Differences carry a game bootstrap; two overlapping Wilson bands are not a comparison.
   kindred seat              43.36% [38.19%, 48.68%] (339 votes)
   every other villager      41.52% [37.74%, 45.41%] (631 votes)
   ...of those, identity     40.64% [34.35%, 47.25%] (219 votes)
   difference vs the whole table   1.84% [-2.30%, 5.88%]  - the interval SPANS zero
   difference vs identity only     2.72% [-3.11%, 8.50%]  - the interval SPANS zero
   kindred, card was moved   41.94% [30.48%, 54.33%] (62 votes)
   kindred, card untouched   43.68% [37.97%, 49.57%] (277 votes)
   No bar, no verdict, and not promotable to one - the criterion said so before the run.

**A dated snapshot of one model on one deck, never a claim about models.** Nothing here transfers from SETUP_5 or the waker deck: wolf density moves 2/5 to 2/7, so the bar was re-measured, not inherited.
```
