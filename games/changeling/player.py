"""Player policies and the game driver.

Same shape as ``games/cabal/player.py`` and the same contract: a policy answers one
question per decision, the referee refuses an illegal move rather than coercing it,
the seat is told why, and every fallback to random is counted. Silently coercing a
bad move hides an agent bug; silently dropping one poisons the gate numbers.

**Night targets are chosen at random, not by a model.** A spotter that looks at a
random seat still gets real information and a swapper that robs at random still
creates divergence, so the day is unaffected in kind - and this keeps the night
reproducible from the seed alone, which is what makes two runs of one seed
comparable. It also holds the game at ~15 model calls, which is the throughput this
rung was queued for. Whether a model chooses its own night target is a variant axis
to MEASURE later, not a default to assume; see RULES.md.

**So the night's refusals reach no fallback count, and that is a gap rather than a
design.** The source rules of 2026-09-02 gave the night an illegal move it did not
have before: `deceived` MUST act, so a pass at its step is refused by
`resolve_night` exactly as any illegal target is. Every other illegal action in
this game is refused, retold and counted by ``LLMPolicy`` below, and every number
ships beside that count - but the night is chosen by ``random_chooser``, which
cannot propose an illegal move, so there is nothing in the loop to count. A
model-driven night chooser is what makes the refusal reachable, and it is the same
variant axis named above: it needs this loop, not a second one.
"""

from __future__ import annotations

import random
import time
from collections import Counter
from dataclasses import dataclass, field

from core import callcost
from core.backends import Backend
from core.replies import ParseError, parse_index, read_reply
from games.changeling.audit import assert_no_leak
from games.changeling.referee import (MAX_UTTERANCE_CHARS, OVERLONG_CUT,
                                      OVERLONG_RESEND, TURNS_FIXED,
                                      TURNS_RANDOM_ACTIVE,
                                      ChangelingReferee, IllegalAction,
                                      Phase)
from games.changeling.roles import Side


#: Every key the referee ever asks for, for the salvage path.
ACTION_KEYS = ("say", "vote", "think", "note")


#: What a seat reads when its speech comes back. It quotes the speech, because the
#: seat has no other record of what it wrote, and gives the target in words as well
#: as characters. Outside the phrasing table: both arms would hold these bytes.
RESEND = ('your "say" ran to {size} characters, and the table hears the first '
          '{cap}. You wrote: "{said}" Make the same point in {words} words or '
          "fewer, ending on a complete sentence.")


def parse_action(reply: str, ref: ChangelingReferee, seat: int) -> dict:
    """Reply text -> a normalised action for the referee's current phase.

    ``think`` is kept for the referee-side log and reaches no channel a seat can
    read. Only ``say`` is published.
    """
    # The shared parser's complaints are model-facing too: the retry loop feeds
    # one straight back into the next prompt. So they follow `--phrasing` like
    # every other steering string, and the four games that pass no table keep
    # `core.replies`' own default.
    obj = read_reply(reply, ACTION_KEYS,
                     complaints=ref.phrasing.complaints)
    out = {"think": str(obj.get("think", ""))[:400]}
    # Optional in every phase and never an error when absent: the referee asks
    # for a move, and the notebook is the seat's own business.
    if "note" in obj:
        out["note"] = str(obj.get("note", ""))[:400]
    if ref.phase is Phase.DISCUSS:
        if "say" not in obj:
            # A MISSING field is a malformed reply in either mode. Reading it as
            # the idle action would launder a parse failure into a legal move and
            # out of the fallback count, which is the one number every other
            # number in this repo ships beside.
            raise ParseError(ref.phrasing.missing_say)
        said = " ".join(str(obj["say"]).split())
        if not said and ref.turn_mode != TURNS_RANDOM_ACTIVE:
            # An EMPTY string is the listen action under random-active turns and
            # a malformed reply otherwise. Both refusals read the phrasing table
            # rather than a literal, so the as-is arm keeps the bytes every
            # recorded changeling run was played on.
            raise ParseError(ref.phrasing.missing_say)
        out["say"] = said
    elif ref.phase is Phase.VOTE:
        if "vote" not in obj:
            raise ParseError(ref.phrasing.missing_vote)
        out["vote"] = parse_index(obj["vote"], ref.n, noun="seat",
                                  complaints=ref.phrasing.complaints)
    else:
        raise ParseError(f"nothing to parse in phase {ref.phase.value}")
    return out


@dataclass
class RandomPolicy:
    """Legal noise. The control arm, and the only honest source of this game's
    chance baseline - RULES.md refuses to assert one by arithmetic."""

    rng: random.Random = field(default_factory=random.Random)

    def act(self, ref: ChangelingReferee, seat: int) -> dict:
        if ref.phase is Phase.DISCUSS:
            lines = [
                "I slept badly and I have nothing yet.",
                f"Seat {self.rng.choice(ref.legal_votes(seat))} is quiet.",
                "I am what I went to sleep as, for whatever that is worth.",
                "Someone here woke up and moved. Say who.",
            ]
            # The control has to be able to play every legal move, or the arm's
            # own baseline is a different game from the arm. Appended rather than
            # inserted so the draws under `fixed` are the ones they always were.
            if ref.turn_mode == TURNS_RANDOM_ACTIVE:
                lines.append("")
            return {"say": self.rng.choice(lines)}
        if ref.phase is Phase.VOTE:
            return {"vote": self.rng.choice(ref.legal_votes(seat))}
        raise IllegalAction(f"no action in phase {ref.phase.value}")


@dataclass
class LLMPolicy:
    """One model call per decision, with a bounded refuse-and-retell loop."""

    backend: Backend
    retries: int = 2
    #: Seconds after a TRANSPORT failure, doubling. Retrying instantly just burns
    #: the budget and lands the seat on random, which then reads as "the model
    #: played badly" in the eval.
    backoff: float = 2.0
    fallback: RandomPolicy = field(default_factory=RandomPolicy)
    trace: list[str] = field(default_factory=list)
    upstreams: Counter = field(default_factory=Counter)
    last_fell_back: bool = False
    last_upstream: str = ""
    #: the complaint that refused the most recent ATTEMPT. Not the trace's last
    #: line - that is the "N attempts failed, playing random" summary, which says a
    #: fallback happened and nothing about why.
    last_refusal: str = ""
    #: how many attempts on the most recent decision were refused, and how many of
    #: those the PARSER or the RULES refused rather than the network. Same fields
    #: and the same meaning as cabal's, because the integrity block that reads them
    #: is shared (``core/integrity.py``).
    last_refusals: int = 0
    last_rule_refusals: int = 0
    #: speeches sent back for length on the most recent decision. Never a refusal:
    #: the move was legal, and counting it as one would bury the parser's rate.
    last_resends: int = 0

    def act(self, ref: ChangelingReferee, seat: int) -> dict:
        self.last_fell_back = False
        self.last_refusal = ""
        self.last_refusals = 0
        self.last_rule_refusals = 0
        self.last_resends = 0
        overlong: dict | None = None
        callcost.forget(self)
        base = ref.prompt_for(seat)
        complaint = ""
        for attempt in range(self.retries + 1):
            prompt = base if not complaint else (
                f"{base}\n\n"
                + ref.phrasing.retry.format(complaint=complaint))
            try:
                reply, served_by = self.backend.complete_meta(prompt)
                self.upstreams[served_by] += 1
                self.last_upstream = served_by
                callcost.note(self, prompt, reply, self.backend)
            except Exception as exc:                      # transport, not rules
                complaint = f"the call failed ({type(exc).__name__}: {exc})"
                self._refused(seat, attempt, "transport", complaint)
                if self.backoff and attempt < self.retries:
                    time.sleep(self.backoff * (2 ** attempt))
                continue
            try:
                action = parse_action(reply, ref, seat)
            except ParseError as exc:
                complaint = str(exc)
                self._refused(seat, attempt, "unparsed", str(exc))
                continue
            if ref.phase is Phase.VOTE and action["vote"] == seat:
                complaint = ref.phrasing.self_vote.format(
                    seat=seat, legal=ref.legal_votes(seat))
                self._refused(seat, attempt, "illegal", complaint)
                continue
            if (ref.overlong == OVERLONG_RESEND and attempt < self.retries
                    and len(action.get("say", "")) > MAX_UTTERANCE_CHARS):
                overlong = action
                complaint = RESEND.format(
                    size=len(action["say"]), cap=MAX_UTTERANCE_CHARS,
                    said=action["say"], words=MAX_UTTERANCE_CHARS // 7)
                self.last_resends += 1
                continue
            return action
        if overlong is not None:
            # A legal move in hand beats a random one: it is cut, as `cut` cuts it.
            return overlong
        self.trace.append(
            f"seat {seat}: {self.retries + 1} attempts failed, playing random")
        self.last_fell_back = True
        self.last_upstream = ""          # nothing served it; the random policy did
        return self.fallback.act(ref, seat)

    def _refused(self, seat: int, attempt: int, kind: str, detail: str) -> None:
        """One place writes a refusal, so the trace, the per-decision census and the
        integrity block can never disagree about what happened.

        ``kind`` is ``transport`` | ``unparsed`` | ``illegal``, carried as an
        argument rather than parsed back off the rendered text: the clean-game count
        turns on whether the model or the network was at fault, and recovering that
        by string match against a human-facing message drifts the next time somebody
        rewords one. The rendered line is unchanged.
        """
        self.last_refusals += 1
        if kind != "transport":
            self.last_rule_refusals += 1
        text = detail if kind == "transport" else f"{kind} - {detail}"
        self.last_refusal = f"seat {seat} attempt {attempt}: {text}"
        self.trace.append(self.last_refusal)


# ---- driver ---------------------------------------------------------------

@dataclass
class VoteRecord:
    """One accusation, with everything a deduction gate would stratify on.

    Three separate booleans about the voter, because in this game they come apart
    and collapsing them is how a number stops meaning anything: which side it WINS
    with (``voter_holds_pack``), which side it THINKS it is on
    (``voter_believes_pack``), and whether those agree (``voter_diverged``).
    """

    seat: int
    target: int
    voter_holds_pack: bool
    voter_believes_pack: bool
    voter_diverged: bool
    target_holds_pack: bool
    #: What the NIGHT actually TOLD this seat. Keyed on the DEALT card - the reveal
    #: is a historical fact and the deal is what produced it - but conditional on a
    #: reveal having happened, so a MEET card that met nobody is ``none`` rather
    #: than ``identity``. One of ``identity`` / ``positional`` / ``false`` /
    #: ``none``; derived by ``NightResult.knowledge_class``, argued in RULES.md.
    knowledge_class: str = "none"
    #: The ladder tier the voter's policy says fired - ``HeuristicPolicy``'s
    #: ``last_tier``, 1..5 - or None for any policy with no ladder and for a pack
    #: seat's vote. Carried here so a tier census reads the record instead of
    #: re-deriving the policy; a record from before this field has no key at all.
    tier: int | None = None


@dataclass
class Decision(callcost.CallCost):
    turn: int
    seat: int
    phase: str
    played: str
    think: str = ""
    #: what this seat filed in its own notebook on this decision, as stored (the
    #: referee's stamp and truncation applied), or "" if it wrote nothing or the
    #: notebook was off. Same field, same meaning as cabal's.
    note: str = ""
    #: why the last refused ATTEMPT on this decision was refused. Empty on a
    #: decision the model got right first time.
    #:
    #: Named ``refused`` rather than ``note`` so it means the same thing in both
    #: games: ``note`` is a seat's NOTEBOOK entry, a different field with a
    #: different life, and one name over two meanings is how a JSONL reader ends up
    #: counting notebook lines as refusals.
    #:
    #: **Widened 2026-08-27 (S9)** to a RECOVERED decision too, in step with cabal.
    #: Read it with ``fell_back``: set and False is recovered, set and True is a
    #: fallback, empty is clean.
    refused: str = ""
    #: attempts refused before this decision landed, and the subset the parser or
    #: the rules refused rather than the network.
    refusals: int = 0
    rule_refusals: int = 0
    #: times this speech was sent back for length, and the length of the one played,
    #: BEFORE any cut - over the cap means the table heard part of it.
    resends: int = 0
    say_size: int = 0
    fell_back: bool = False
    served_by: str = ""


@dataclass
class GameRecord:
    """Everything a scorer needs, plus honesty about degradation."""

    winner: str | None = None
    reason: str = ""
    accused: tuple[int, ...] = ()
    #: Which copy of the steering strings this game was played on - ``as-is`` or
    #: ``positive``. Records written before the arm existed carry no key and were
    #: all played ``as-is``; an instrument reading this must default, never assume
    #: the field is present.
    phrasing: str = "as-is"
    #: The vote rule the game was resolved under. Records without this key were
    #: played before 2026-09-02 under ``plurality`` - a flat tally accused every
    #: seat - and any instrument replaying votes must read it, never assume it.
    vote_rule: str = "plurality-min2"
    #: The turn order the game was played under, one of ``referee.TURN_MODES``.
    #: Records without this key were played before 2026-09-02 under ``fixed``, and
    #: an instrument comparing two records must read it rather than assume it: the
    #: modes differ in one rendered line and in what a discussion turn can be.
    turns: str = TURNS_FIXED
    #: What a speech past the cap met. Records without this key were all ``cut``.
    overlong: str = OVERLONG_CUT
    #: speeches sent back for length, and speeches the table heard only part of.
    resends: int = 0
    cut_speeches: int = 0
    #: Dawn holdings and beliefs, side by side. Both, because a record that kept
    #: only one of them could not answer the question this game exists to ask.
    truth: dict[int, str] = field(default_factory=dict)
    belief: dict[int, str] = field(default_factory=dict)
    dealt: dict[int, str] = field(default_factory=dict)
    diverged: tuple[int, ...] = ()
    votes: list[VoteRecord] = field(default_factory=list)
    decisions: int = 0
    fallbacks: int = 0
    #: decisions the parser or the rules sent back at least once and the model then
    #: got RIGHT - the third outcome. Same three-way partition as cabal's, read by
    #: the shared ``core/integrity.py``.
    recovered: int = 0
    refused_attempts: int = 0
    rule_refused_attempts: int = 0
    utterances: list[str] = field(default_factory=list)
    decision_log: list[Decision] = field(default_factory=list)
    public_events: list[tuple[str, str]] = field(default_factory=list)
    log: list[str] = field(default_factory=list)
    upstreams: dict[str, int] = field(default_factory=dict)
    trace_sample: list[str] = field(default_factory=list)
    error: str | None = None
    theme: str = ""
    #: Whether the render carried the full standing frame (`--briefing`). On the
    #: record rather than only in the run's `args` because a JSONL reader scores
    #: per GAME, and the pair's two arms differ in exactly this field - a reader
    #: that had to go back to the run header to tell them apart would silently
    #: pool them the first time two arms landed in one file.
    briefing: bool = False
    #: True when the deal was CONSTRAINED (``--human-role``), None otherwise. A
    #: constrained deal is not a sample: the record says so in a field, because a
    #: habit of remembering which runs were UAT is not a property of the record.
    uat: bool | None = None


def _record_decision(rec: GameRecord, policy, turn: int, seat: int, phase: str,
                     played: str, action: dict, note: str = "") -> None:
    fell_back = getattr(policy, "last_fell_back", False)
    refusals = int(getattr(policy, "last_refusals", 0) or 0)
    rule_refusals = int(getattr(policy, "last_rule_refusals", 0) or 0)
    rec.decisions += 1
    rec.fallbacks += int(fell_back)
    if not fell_back and rule_refusals:
        rec.recovered += 1
    rec.refused_attempts += refusals
    rec.rule_refused_attempts += rule_refusals
    resends = int(getattr(policy, "last_resends", 0) or 0)
    say_size = len(" ".join(action.get("say", "").split()))
    rec.resends += resends
    rec.cut_speeches += say_size > MAX_UTTERANCE_CHARS
    rec.decision_log.append(Decision(
        turn=turn, seat=seat, phase=phase, played=played,
        think=action.get("think", ""), note=note,
        # The refusal string that produced a fallback, carried on the DECISION, so
        # the reason is a CENSUS in the JSONL rather than a sampled trace and an
        # end-of-run report - neither of which is readable mid-run. cabal does the
        # same on the same field name since 2026-08-27 (S4).
        refused=(str(getattr(policy, "last_refusal", "") or "") if refusals
                 else ""),
        refusals=refusals, rule_refusals=rule_refusals,
        resends=resends, say_size=say_size,
        fell_back=fell_back,
        served_by=getattr(policy, "last_upstream", ""),
        **callcost.spent(policy),
    ))


def play_game(ref: ChangelingReferee, policies: dict[int, object],
              audit: bool = True, uat: bool | None = None) -> GameRecord:
    """Run one night-and-day to a winner.

    Gate #1 is audited before every decision point and RAISES on a leak. It is on
    by default and stays that way: the property this arena exists to prove must not
    be something a caller can forget to switch on.
    """
    rec = GameRecord(theme=ref.theme.name, phrasing=ref.phrasing.name, uat=uat,
                     briefing=ref.briefing, turns=ref.turn_mode,
                     overlong=ref.overlong)
    turn = 0
    try:
        if audit:
            assert_no_leak(ref)
        while ref.phase is Phase.DISCUSS:
            for seat in ref.speaking_order():
                if audit:
                    assert_no_leak(ref)
                action = policies[seat].act(ref, seat)
                # Filed before the move is applied, so a note written about THIS
                # round is stamped with this round. A no-op with the notebook off.
                # It is filed for a LISTENING seat too: the seat spent its call
                # and may have reasoned, and a note is the one thing it can carry
                # out of a turn where it published nothing.
                note = ref.note(seat, action.get("note", "")) or ""
                if action["say"]:
                    # What `speak` PUBLISHED, not what the policy proposed. speak()
                    # normalises whitespace and truncates to MAX_UTTERANCE_CHARS, so
                    # storing the raw string left the record holding text no seat
                    # ever saw - anything reading `utterances` would then be
                    # analysing a different corpus from the one the models were
                    # shown.
                    rec.utterances.append(ref.speak(seat, action["say"]))
                    played = "speaks"
                else:
                    # Legal only under `random-active`; the referee refuses it
                    # anywhere else. Recorded as a decision like any other, because
                    # it cost a model call and it spent a turn.
                    ref.listen(seat)
                    played = "listens"
                _record_decision(rec, policies[seat], turn, seat, "discuss",
                                 played, action, note)
                turn += 1
            ref.close_round()

        for seat in range(ref.n):
            if audit:
                assert_no_leak(ref)
            action = policies[seat].act(ref, seat)
            note = ref.note(seat, action.get("note", "")) or ""
            target = action["vote"]
            # NOT coerced. This used to rewrite a self-vote to the first legal seat
            # and record the rewritten target, which contradicted this module's own
            # contract one screen up and escaped the fallback count: a policy other
            # than the two here - a model-driven night policy, a test double - got
            # its illegal move laundered into the scored data with no trace.
            # `ref.cast` refuses it below; let it.
            # Cast FIRST, so the referee's refusal happens before anything is
            # written down. Recording the vote and then casting meant an illegal
            # move was already in `rec.votes` when cast raised - laundered into the
            # scored data by ordering alone, which is the same defect the removed
            # coercion had.
            ref.cast(seat, target)
            _record_decision(rec, policies[seat], turn, seat, "vote",
                             f"points at seat {target}", action, note)
            turn += 1
            rec.votes.append(VoteRecord(
                seat=seat,
                target=target,
                voter_holds_pack=ref.holds(seat).side is Side.PACK,
                voter_believes_pack=ref.believes(seat).side is Side.PACK,
                voter_diverged=seat in ref.night.diverged(),
                target_holds_pack=ref.holds(target).side is Side.PACK,
                knowledge_class=ref.night.knowledge_class(seat),
                tier=getattr(policies[seat], "last_tier", None),
            ))
    except Exception as exc:                  # a broken run is recorded, not hidden
        rec.error = f"{type(exc).__name__}: {exc}"
        if isinstance(exc, AssertionError):   # a leak is never scoreable
            raise

    rec.winner = ref.winner
    rec.reason = ref.reason
    rec.accused = ref.accused
    rec.truth = {s: ref.holds(s).key for s in range(ref.n)}
    rec.belief = {s: ref.believes(s).key for s in range(ref.n)}
    rec.dealt = {s: ref.night.dealt[s].key for s in range(ref.n)}
    rec.diverged = tuple(sorted(ref.night.diverged()))
    rec.public_events = list(ref.public_events)
    rec.log = list(ref.referee_log)

    served: Counter = Counter()
    traces: list[str] = []
    for policy in policies.values():
        served.update(getattr(policy, "upstreams", {}))
        traces.extend(getattr(policy, "trace", []))
    rec.upstreams = dict(served)
    seen: list[str] = []
    for line in traces:
        if line not in seen:
            seen.append(line)
    rec.trace_sample = seen[:8]
    return rec
