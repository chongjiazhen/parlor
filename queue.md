# The queue - open work

Queue only. Done work leaves - **delete the row.** What stays is the ask, its
entry condition and what done looks like. What leaves goes by lifetime, and
**nothing is rewritten on the way out** - a moved paragraph goes verbatim under a
dated heading in `docs/open-arms.md` (the argument behind a row),
`docs/measurements.md` (a dated reading), `docs/decisions.md` (a settled call) or
`docs/slices.md` (a struck slice). The budget is bytes and the pre-commit gate
ratchets it - read it before writing a row, not by failing it:
`sh scripts/hygiene-check.sh --budget`.

**One exception: a finished slice is struck and annotated, never deleted**,
because live rows cite slices by name.

## Cold start

**First command of any session that thinks a run is live:**

```
grep -L 'PARLOR DONE' eval/records/*.log   # names every run still in flight
```

Narrow it to a campaign's own arms when you know them, and exclude the files that
never carry the marker - `hunt6[ab]`, not `hunt6*`, which also matches
`hunt6b-chain.log` and so reads "in flight" forever. **Never judge a run by a
process probe.** Most of what it names is a fossil: the marker landed in S4
(`core/runlog.py`), so every earlier log lacks it permanently. Read the answer
against `queue.local.md`'s launch record and treat a name it does not list as a
fossil rather than a run.

**No progress figure, ETA or log-tail path is recorded here** - a count about a
running job is stale the hour it is written, and an ETA in this block was wrong
twice on 2026-08-27. That class lives in `queue.local.md`, along with whether a
freeze binds right now; this file keeps terminal states and route decisions.

## What each rung owes

One debt per rung, and **this table is the only place that state lives** - a
second copy is the one that goes stale. `GLOSSARY.md` defines rung, arm and void.
**No reading is restated here**: they are `docs/measurements.md`, the calls are
`docs/decisions.md`.

| rung | engine | model in a seat | what it owes |
|---|---|---|---|
| **cabal** | done | yes | nothing runnable. Its GPU program stopped at gate #3b and its live arms re-homed to changeling, so what it holds is parked, not work: **over-sabotage (b), naming the partner, is measured to HURT** and is an arm of its own if ever tried (`docs/open-arms.md`); **6/7p is dealt and baselined**, and what is left is a model (`docs/measurements.md`) |
| **changeling** | done | yes - gate #3 HOLDS on BOTH decks (S5 five-seat, S19 six-seat waker) | the `waker` deck is read and its question ANSWERED: the waker seat's advantage does not clear zero. **Not shown, not no** - the deck hit the one-vote-per-game ceiling its criterion named, so settling it needs a NEW criterion, a longer arm or a deck seating two waker-class cards, never a re-read of these records. `kindred` deck B is READ 2026-09-06 and gate #3 HOLDS on all THREE decks - `docs/measurements.md` |
| **quorum** | done, and the live4 arm READ 2026-09-01 | **never** | nothing runnable. Both clauses INFORM over one fallback decision in 2582; read `docs/measurements.md` before citing either. Seeds 11200..11219 are spent alongside 5200..5599 / 7000..7399, so a fifth arm needs fresh ones and a criterion of its own. The repeat-claim void has still never fired |
| **belfry** | done, scoring lane, control instrument, sampled-player arm, S8 referee read, live2 READ | **never** | nothing runnable. The session-memory night arm RAN and is READ 2026-09-03 - COHERENT, NO RECALL, BELOW SUPPLIED - and what it left is an observation row below, not a run. S8b is DISTINGUISHABLE and live2's Clause A INFORMS; Clause B spans chance and no second arm chases it. **S29's central prediction is FALSIFIED**: that arm carries `recovered 27` over 2454 calls at 0.00% fallback, so the retry now has the live record S29 said no arm would produce - its refusal to buy one stands, its stated mechanism does not (`docs/decisions.md`) |
| **DURF** | done | yes, and gate #1 held under the topology edits | a term decision, three questions that are not code and one guard, all in §The five DURF questions. The adjacency question is DECIDED, its edits APPLIED, its campaign LANDED |
| **adjudicator** | S8b read | referee only | held-out source accuracy clears its Wilson chance ceiling; bounded trace difference only |

**Do not mix cabal and changeling in one session.** Separate `RULES.md` files,
scorers and baselines - every number confusion in this file so far came from
carrying one game's intuition into the other's denominator.

## The five DURF questions that are still open

Named here, argued in `docs/open-arms.md`. None obliges a run.
**A fact the fixture says is VISIBLE, narrated without a `reveal`, is charged as a
leak.** `games/durf/dungeons/drowned-mill` R1 carries an exit to R12 with
`sight: true` and a stated basis, so a referee narrating what a character at that
grate can see trips gate #1 - the audit reads declared bytes and knows nothing
about sightlines. Same family as `barrow-rats`, a leak charged to a referee that
obeyed the fiction, but NOT closable by a rename: the fault is a missing
declaration, not a colliding term. Which reading is right is undecided - a secret
escaping, or a legal fact published out of order - and it is free to work, since
`eval.durf_reveal_order` already grades in-sight off records on disk and that
dungeon's own note says no number is scored against it.
**`hidden catch`** collides with ordinary searching prose and is deliberately
unfixed, because the edit voids its own read. **Movement is still unconstrained
by the exit graph** - adjacency is a RULES change and therefore a separate arm.
**The tell question is a separate instrument**, `py -3 -m eval.durf_reveal_order
<record>.json`, no GPU; reveal-ahead is a COUNT and must never be promoted into a
gate or into the quality rubric the rung still lacks.
**`check_facts` never sees the render HEAD** - its rules read `terms` and `text`
only, while `session.render` audits a head carrying the room name, the sheet and
the PC names, so a term colliding with one of those is a false positive from the
first render of every session with nothing at load saying so. Scanned 2026-09-07:
both fixtures CLEAN. A guard, not a fix.

## Session slices - what one `/new` should take

A slice is one session's worth, with an entry condition, ending in a thing that
exists. **Take exactly one.** Slice numbers are IDs, not positions, and are never
renumbered. **The live table is empty 2026-09-02** - every slice S1-S36 is struck and
annotated in `docs/slices.md`. The next slice is cut from the rows below when one
earns a session. The split that matters is GPU-bound versus attention-bound: a run
needs a launch and a log tail, not a session watching it, so a slice with a run in
it launches first and spends the wait on a CPU slice. **While a run is in
flight**, the standing menu is `docs/open-arms.md` §While the card is busy - an
instrument scored against records that already exist costs nothing and can
outrank the run it waits on.

**Direction, 2026-09-04: this queue is the INSTRUMENT, and the tables left it.**
The 09-03 re-call ranked table rows ahead of arms; that contest is over, because
the play lane, cross-session memory and machina moved to a private repo with its
own queue. **This is not tables being demoted** - the priority went with them,
and a reader finding only arm rows here should not read a change of mind. What
stays first is what the tables DEPEND on: the seam (`core/seam.py`, landed) and
the browser seat. Behind those, the frozen changeling arms, whose criteria and
card are unchanged. Argument: `docs/decisions.md` §Tables ahead of arms, with
its 2026-09-04 supersession note.

**Gate #3a is RETIRED and gate #3b is NOT SHOWN, and nothing below reopens
either.** Read `docs/gate3a-retired.md` before restarting any cabal run.

## The merge list

**One list, and rows do not carry branch names.** A branch cannot touch the
checkout the chain imports from, so "no changeling arm in flight" is met on a
branch and the freeze binds only the MERGE. Every row below is merge-ready on
its conflicts alone.

**The freeze is no longer prose - ask the command**, which intersects a branch's
diff with the entry module's import closure:
`py -3 scripts/merge-safety.py eval.run_changeling <branch>...`. **UNSAFE means
"would collide with a changeling arm", not "is frozen now", which is
`queue.local.md`** - no liveness argument; re-run 2026-09-04 with nothing in
flight, byte-identical answer. Nine of the ten branches collide; only belfry's
`fanout-heartbeat` was disjoint, since MERGED on that reading - an arm freezes
nearly everything, so "wait for the card" is normal, not cautious. A
changed `RULES.md` inside an imported package is reported as a runtime read.

No head sha: a copied sha is what goes stale, and a merge takes a name.

**The merge list is EMPTY, 2026-09-10.** Every slice branch is on main and the
card is FREE; the post-merge control is SPENT and read, so the next arm is a
ranking question among the frozen rows below. What the spent list read,
verbatim: `docs/decisions.md` 2026-09-10.

**MERGED 2026-09-10:** `changeling-source-rules` - three additive import
conflicts, the `as-is` phrasing pin and the blind deal census RE-PINNED to the
new rules (role cards say "may", a lone pack peeks a centre card: seeds
17000..17999 census 1035 blind votes, was 1252). **Every changeling record before
this merge was played under the OLD night rules** and pairs with nothing played
now; `cl-base2` is the post-merge baseline.
**MERGED 2026-09-10:** `fanout-simul` - rebased onto it first, byte-identity
pins green. Suite 2236 passed, 14 skipped.

**A QUEUED arm freezes main as hard as a live one.** A Scheduled Task runs the
recipe off whatever main holds when it FIRES, so the freeze window is the QUEUE,
`queue.local.md` holds it, and `merge-safety.py` cannot see it (no liveness
argument by design). **Both foreseen conflict pairs are SPENT** - re-run the
`parse_action` golden and the 20-seed turn-machinery pins after any later merge
touching that code.

## The queue

Open rows, unordered - the slice section above is what ranks them. **The reasoning
behind each is `docs/open-arms.md`; read the entry before taking the row**, and
the reference each names is indexed in `docs/README.md`. A second index here is
the one that goes stale.

- [ ] **The next criterion written must take its power from `eval.deal_census`.**
      The instrument landed 2026-09-04 and the gap it answers is real: the partner
      criterion took ~198 partner-eligible votes from seeds 5000..5199 and ran on
      17000..17199, which deals 168 - half-width 6.82 against a promised 5.9,
      learned after 5.2 h of card. The census deals nights only, no model, and is
      validated against play rather than itself: it reproduces 168 and 198 on the
      two blocks with records, and `cl-partner-random`'s recorded 1252 blind votes
      over 1000 deals, which pins all three blind filters at once. **Checked on
      unspent card:** `kindred` assumed ~269 blind votes from seeds 11/910000 and
      its own 14000 block deals 262, -2.6%, so its call stands and it needs no
      edit. Frozen criteria are not rewritten for this. Done when a criterion's
      Power section quotes a census of its OWN block, and a third statistic goes
      in `RULES` rather than a fork.
- [ ] **Chance itself moved under the source-rules merge, and the own-arm clause
      is the only thing catching it.** The five-seat gate #3 reference bar is
      35.84%, measured PRE-merge (`eval/gate3_bar.py`, `docs/decisions.md`
      2026-09-06) and named by `games/changeling/RULES.md` §The chance baseline,
      whose re-measured block is dated to the 2026-09-02 vote rule and carries no
      mark from this merge. **The tree already ASSERTS the staleness and has never
      priced it**: RULES.md §Both house calls says the baseline "prices a different
      game", 200 lines from the figure a reader actually greps. The direction was
      held; the magnitude is what is new. `cl-base2`'s
      paired random arm - a control, 1000 games on the merged rules, no model and
      so no fallback rate - reads **34.20%**, 1.64 points below. The own-arm
      clause fired and gate #3 held BECAUSE it did: the live half's Wilson 95%
      floor is 35.05% at 0.77% fallback (23/3000), which clears 34.20% and would
      NOT have cleared 35.84%. So every changeling criterion naming 35.84% names
      a pre-merge number, and an arm launched without a paired random control on
      the merged rules has no clause to fire and is read against a bar that no
      longer prices chance. **The direction is measured; the magnitude is one
      reading** - 34.20% is a single 1000-game random arm on one seed block. Not
      measured, and this row does not pick: whether 35.84% should be RE-MEASURED
      and replaced, or the own-arm clause is sufficient standing protection.
      Done when the next changeling criterion either derives its bar from its own
      paired control or names 35.84% with its pre-merge date attached.
- [ ] **`slice/transport-retry` is not on the merge list, and its keying
      question is now DECIDED.** Four commits, 971 insertions, named nowhere in
      this file until the 2026-09-03 triage. The `core/` collision is settled:
      the branch's keying is KEPT over main's `ed6bf11`, argued in
      `docs/decisions.md` - it admits DURF's non-seat key where main's halfway
      widening does not, its sentinel cannot collide, and main's two extra rules
      are both silent skips where the branch's are loud. **Applying it is a
      REVERSAL of a landed mutation-checked guard**: `SecretKey` and `subject`
      go, and main's bare-seat-covers-every-axis tests are deleted rather than
      adapted. What is still open is the rest of the branch, each its own call:
      the shared transport rate budget, the `games/durf/facts.py` simplification
      that falls out of the keying, and a whole unlisted `games/bureau/` rung
      that no row has ever named and that must not ride in on a `core/` fix.
- [ ] **No criterion states the effect it EXPECTS, only the one it could see.**
      Every measured changeling pair is NOT SHOWN and each predicted it would be:
      resolution ~9-10 points at 200 games, observed prompt effects 1-3. The only
      arm that INFORMED swapped a whole policy. Argument, the real counter and
      the one cheap fix: `docs/open-arms.md` §Is the changeling arm program
      powered. Done when a criterion must name its expected effect before launch.
- [ ] **Six belfry criteria state their arm's settings in PROSE, so no tool can
      pin them.** The recipe/criterion sweep is a pytest fixture since
      2026-09-06 and grades 16 of 22 pairs; the six that stay NOT CHECKED are
      `belfry-adjudicator`, `-v2`, `-night`, `-night-noprior`,
      `-night-transcript` and `-steering`, and the reason is one shape: their
      criteria say "Both sides run 360 games at seeds 6100 through 6459
      inclusive: five seats, compact" where the recipe passes `--games 360
      --seats 5 --script compact --seed 6100`. The criterion states no flag VALUE
      of any invocation, so it refuses rather than guessing - a prose criterion
      cannot be graded and must not read as agreement. **These are frozen and
      may not be edited**, so closing this is a rule for the NEXT belfry
      criterion (state settings in flag form), not a rewrite of these. What it
      costs today: belfry is the family whose live1 arm burned 11.5 h on an
      unpinned setting, and it is the family the fixture still cannot protect.
- [ ] **Find what writes a stale `.git/index.lock` in this repo.** 2026-08-28: a
      0-byte lock at 08:44, no `git.exe` running, blocked a commit 40 minutes
      later with the index intact. An unattended run that commits its own records
      would have died on it silently. Cheap probe: log the lock's ctime against
      the tool-call transcript next time. Done when the writer is named.
- [ ] **Gate #2 has a cheaper falsifiable design than waiting on gate #3** -
      `--arm llm` vs `--arm llm-good` on the same seeds, using arms that exist, and
      `rate_ok`'s 5% CI-floor bar is pre-declared nowhere. **The changeling twin is
      READ 2026-09-03 and INFORMS** (`docs/measurements.md`, criterion
      `docs/changeling-gate2-pair-criterion.md`): the live pack costs itself 17.9
      points against the same live village, and its named free read says the
      village deduces WORSE against an unreadable pack. **The mechanism is
      untested and is what survives as a row**: the arm moves the whole pack
      policy at once, so "speech is evidence" is a reading, not a finding, and
      separating speech from votes is a new pair with a criterion of its own. The
      cabal half is parked with cabal's GPU program. **Speech now has a DIRECT
      reading, 2026-09-11**: `eval.changeling_claims` on `cl-base2` puts present
      claims at 83.0% true from village seats and 52.4% from pack (n=477/233,
      fallback 0.77%) - the pack lies, measured off prose, with no arm swapped.
      It does NOT close the row: a truthfulness gap is not the votes it bought.
      **And the proxy is lexical, so 38.8% of model utterances (773/1993) name a
      card in a shape it cannot read and every count above is a lower bound by
      exactly that.** That unread 38.8% is the measured scope of any judge, LLM
      or otherwise, and the first thing one would have to beat. Criterion for
      that arm: `docs/changeling-claims-judge-criterion.md`, unlaunched, and its
      instrument is unbuilt.
Measured prompt arms - same seeds, one variable, reported beside both fallback
rates, landed between campaigns rather than into one. Every one is FROZEN and
unlaunched, **and the control they pair against is `cl-base2`**, TERMINAL and
read 2026-09-11, `docs/changeling-base2-control-criterion.md` and
`docs/measurements.md`. `cl-rounds2` and the mixed pair are pre-merge records and
pair with nothing played now, so every successor criterion below names `cl-base2`
and never them. Kindred re-bars against it (`docs/decisions.md` 2026-09-02).

- [ ] **Turn-taking is two arms, not one, and both lost their control on
      2026-09-10.** `--turns random-active` (S27) makes a round a budget of n
      turns, the floor drawn with replacement from the seed's own stream and the
      active seat offered an idle `listen`. `--turns simultaneous` (merged
      2026-09-10) withholds a round until it closes, then publishes it in seat
      order, so an agreement is one the seats reached apart - a different axis,
      not a stronger random-active. `docs/changeling-turns-criterion.md` binds
      `fixed` vs `random-active` against `cl-rounds2` and names simul nowhere
      (found 2026-09-06, argument `docs/open-arms.md` 2026-09-10); it is frozen,
      so both halves owe a SUCCESSOR criterion naming the post-merge control,
      `eval.turns_pair_verdict` unchanged: TWO pairwise differences, no
      arm-vs-arm, no multiplicity correction, a void on the control takes both.
      Round-1 agreement is a required free read, because the effect can only
      live there. Both are playable at the console. Cabal's own `--simultaneous`
      stays built and unmeasured - two rungs, two criteria, never one. Free with
      this row: **the salience line has no measured benefit anywhere and is a
      removal candidate**, on cabal, its own arm.
- [ ] **The pack side is where a changeling arm has room to move.** The closed
      mixed pair measures a live model 20.92 points WORSE than the hand-written
      pack it replaced, and par on the village (`docs/measurements.md`
      §changeling mixed cells). The hole is stated; the control is a PRE-merge
      record, so an arm aimed at pack play re-records its comparison under the
      merged rules first. **No gate #3 claim rides on this** - the criterion
      named no bar and one may not be added now.
- [ ] **The tier census is NOT PAYABLE from any record, and `mixed-pack` is where
      that first cost something.** `HeuristicPolicy._vote` returns a seat, not the
      rung it fired on, and the vote row carries no tier - so the census must
      re-derive the ladder, a second copy of the policy. One field at the source
      fixes it. The cost is specific: seated by dawn truth against a RANDOM control
      every liar is a sleeper (tier 3, 0/111), and a live pack is the first place
      tier 3 can catch a TRUE wolf. Done when a vote row carries the tier that
      fired and `eval.mixed_verdict` reads it instead of declining.
- [ ] **Theme as an experimental variable, not a default to fix**
      (`docs/moral-framing.md` owns the arm ladder). **A blurb is a prompt** - the
      four English faces are frozen at 53 words and an edit orphans what was
      recorded against them; `1984-en` stays cabal's face on every committed
      transcript. The `greek`/`greek-named` pair LAUNCHED 2026-09-02 under
      `docs/changeling-skin-pair-criterion.md`; the other four stay unrun, and a
      werewolf-vocabulary face is BUILT and unrun on the merge list. **That face is
      the WHOLE answer to public legibility**, which is why a vanilla Werewolf RUNG
      is not worth building (`docs/open-arms.md`). Read the `1984-cn` arm
      FALLBACK-FIRST: non-English play surfaces as a fallback rate, not as worse
      deduction, so a CN arm voiding on the 10% rule is a finding.

Runs that are frozen and want card - and one that is already in the chain:

- [ ] **Deck B's own question came back NULL, and that is the finding.** READ
      2026-09-06 (`docs/measurements.md`): a `kindred` demonstrably acts on the
      told fact - 6.18% fellow-votes against random's 11.52% on the same deals -
      and its accuracy still does not clear the `identity` stratum (+2.72%, spans
      zero) or even the whole table (+1.84%, spans zero). Holding a certain
      village identity changes the vote and not the outcome. On the waker deck
      the whole-table comparison at least cleared, so this is the stronger null
      of the two decks. Not measurable off these records: whether the `kindred`
      pair narrows the pack's cover or seven seats is simply a harder table to
      lie at - deck B's own centre-pair cell is ~25 games, and separating them
      needs a seven-seat deck with no `kindred`, which does not exist and would
      owe its own random sweep and gate #3 first.
- [ ] **The own-transcript arm sits BELOW the withheld arm, and no criterion has
      a verdict for that.** READ 2026-09-03 (`docs/measurements.md`): COHERENT,
      NO RECALL, BELOW SUPPLIED, all three pre-committed and clean. The unheld
      part is the direction - handing the referee its own transcript looks worse
      than handing it nothing, on non-overlapping intervals - and the criterion
      defines only RECALLS / NO RECALL, so it is an observation, not a result.
      **The population explanation is now CLOSED, 2026-09-03**: the extra 59
      pairs are genuinely deeper (29.8% at night 4+ against 18.9%) and depth
      genuinely costs coherence, but standardising either direction moves -15.7pp
      to -14.8pp / -14.3pp, so the deficit is INSIDE the strata. What that read
      also spent is the non-overlap: at the largest matched stratum the intervals
      touch, so an arm is the honest next move and the cheap CPU route is done.
      Not measured: any mechanism.
- [ ] **Spike #2 heartbeat is MERGED 2026-09-04 and still UNMEASURED.**
      `--heartbeat` on belfry, off by default; `docs/faction-heartbeat.md` §Seated
      in belfry. Merged mid-run because it is the one branch disjoint from a
      changeling arm's import closure. What it owes is a criterion and card. The
      review's call that moved `experiments/heartbeat/` out of `games/` names a
      different object. What seating found and the chain-slot correction are
      `docs/open-arms.md` 2026-09-03.

Human-seat play, triaged from one hand-played session 2026-08-29. Nothing here is
measured. Which of it may be handed to a worker is S12 and `docs/worklane.md`.
**Three rows left for the tables repo 2026-09-04** - the play lane, cross-session
gate #1 and machina. What remains is engine work a table depends on, not play.

- [ ] **"q36 is terse and robotic" is a claim about a model, and there is no
      bench.** RP tunes against `ablx` and q36, on ONE parlor-shaped question:
      whether fallback rate and deduction move together or apart. **Each tune is
      TWO arms** - gate #2 is unreadable without that tune's own gate #3 control.
      Candidates, the two corrections to them and the one candidate already
      measured: `docs/open-arms.md` §The RP-tune bench. **Entry condition MET
      2026-09-10** - the source-rules merge voided every q36 control anyway, so a
      re-arm now costs no frozen pair; it costs its own gate #3 control per tune.
- [ ] **Changeling: respond to measured randomness.** Four levers and their order:
      `docs/open-arms.md` §"changeling feels random". Every rules or prompt change
      re-baselines this reading, and the source-rules merge just did. The
      heuristic rung (`docs/scripted-rungs-cabal.md` §0) is MERGED 2026-09-03 and
      says what un-random looks like here; the mixed arms READ it against a live
      seat (`docs/measurements.md` §changeling mixed cells), pre-merge.

- [ ] **Build the Paranoia-shaped rung, branding-free** - called 2026-09-03 and
      the pre-committed falsifier did NOT fire, `docs/decisions.md`. **The gate #1
      half is DONE, 2026-09-03**: `find_leaks` takes a `(seat, axis)` key, so one
      seat's several secrets are entitled separately, and seat-level entitlement
      still covers every axis (`core/test_observability.py`, both branches
      mutation-checked). The rung inherits it and owes no `core/` change; what was
      wrong is narrower than this row claimed, `docs/decisions.md`. Functional
      keys only. **What earns `games/` here is multi-axis entitlement, not the
      setting** - a rung, not a table someone sits at. Done when a seat holds four
      orthogonal secrets and the audit distinguishes them.
- [ ] **The adjudicator has a SIXTH decision and nothing grades it.** Handed
      over from the tables repo 2026-09-08. It now gives a character a class as
      data: typed effects the kernel applies with no ruling, and a **prose**
      ability - one sentence the referee reads under the character's name. The
      referee prompt gains a decision beside the five in `docs/durf-rung.md`
      §The kernel / adjudicator line: **does this prose ability govern the
      declaration in front of you?** - rule it as written, it applies when its
      stated condition holds and never otherwise. Same False Pass / False Check
      shape as decision 4, recurs whenever a templated character declares, and
      today it ships as an unmeasured play convenience. Two entry conditions
      bite. (1) `games/durf/fixtures/` is bonus-scale and the consuming chassis
      refuses a bonus-scale sheet by name, so this fixture needs roll-under,
      score-scale sheets that no tooling on either side authors yet. (2) **No
      source text from the system it is modelled on may enter the tree**
      (licence, `.scratch/ttrpg-rulesets.md`), so a label rests on the
      template's OWN prose sentence and the one rule above, never on a rulebook
      line - otherwise the DURF discipline unchanged: labelled BEFORE any model
      runs, every label carrying its sentence, floor / judgment / trap tiers with
      the floor as the instrument control, degenerate baselines (always-applies,
      never-applies) counted from the file with their denominator named. **This
      is the first arm whose subject exists only in the consumer's kernel**, so
      how an arm reaches it through `core.seam` is decided before a declaration
      is written, or the first kernel move re-baselines the labels. Done when a
      labelled declaration set exists for the sixth decision against one fixed
      scenario with at least two templated characters, each holding one prose
      ability whose condition is sometimes met and sometimes not; tiers and
      balance counted in its README; a scorer in `eval/` derives the degenerate
      bars from the labels; and one run reads floor accuracy near ceiling before
      any number about the decision is quoted. Consumer-side pointers:
      `.scratch/durf-sixth-decision.md`.

- [ ] **A browser front-end for a human seat.** A SECOND implementation of the
      `complete_meta` seam (`core/seam.py` §Transport), not a rewrite; v1 ships
      the gate-#1-audited string and nothing else. **The trap is rendering
      referee state into widgets** - a second channel the audit does not see.
      Per-connection channels also lift the one-seat cap a terminal forces, which
      needs a real seat-binding guard. Argument: `docs/open-arms.md` 2026-09-03.
- [ ] **Obtain the paywalled theory chapter before publishing anything about gate
      #1** - the one result that could bound gate #1's shape, and two published
      hybrids are in the same debt (`docs/open-arms.md`). **No public claim about
      gate #1 until it is read**, and done when a copy is in hand.
- [ ] **The thesis moved on 2026-08-27** - `README.md` leads on the product claim,
      the off-repo positioning argument still leads on the research one. Reconcile
      them **in the off-repo file, not here**. Done when the two name the same
      leading framing; the failure to avoid is a stale copy that disagrees.
- [ ] **Code debt, item 3 only** - adopt a **termination-depth diagnostic**
      against the published threshold the off-repo ledger records, with that
      citation. Gated outside the tree; it held up nothing and still does not.
      **Entry condition: no arm in flight.**
