"""Whom does a changeling speech cast suspicion on? Broader than `round_agreement`.

    py -3 -m eval.accusations eval/records/cl-turns2-fixed.json [more records]
    py -3 -m eval.accusations --labels eval/accusation_labels.json

`eval.round_agreement`'s matcher is the one `docs/changeling-turns2-criterion.md`
fixed, so it stays as it is. It reads the flat forms ("vote seat 2", "seat 2 is a
wolf") and misses most of how a model hints: "leaning toward seat 2", "seat 2 is
deflecting", "that's a red flag" one clause later. This one reads those.

**What counts**: the speaker, in its own voice, pushes a vote at a seat or says the
seat looks wrong. Reporting another seat's suspicion, asking a question, refusing to
vote, and supposing ("if seat 2 is a wolf") do not. Still lexical: `--labels` prints
how often it is right on hand-labelled speeches, and **any rate it gives on a record
that was already read is exploratory**.
"""

from __future__ import annotations

import json
import re
import sys

from eval.round_agreement import accused as narrow
from eval.round_agreement import report, rounds

_SEATS = r"(?:seats? ?)?\b\d\b(?:(?:,? (?:and|or|&) |, )(?:seats? ?)?\d\b)*"
_NAMED = re.compile(r"\bseats? ?\d\b(?:(?:,? (?:and|or|&) |, )(?:seats? ?)?\d\b)*"
                    r"|(?<![\w-])(?<!card )\d(?= (?:is|has|was|seems|feels|looks)\b|'s\b)", re.I)

#: A push: the cue, then the seat. Each is read in the speaker's own voice only.
_PUSH = re.compile(
    r"\b(?:"
    r"vot(?:e|es|ing)(?: \w+)?(?: (?:for|against|out|on|off|is|to remove|to eliminate))*"
    r"|point(?:ing)?(?: (?:the|a|my|our))?(?: fingers?)?(?: \w+)?(?: (?:at|to|towards?))?"
    r"|lean(?:ing|s)?(?: \w+){0,3}? (?:towards?|on|at|to|for)"
    r"|suspect(?:ing)?(?: that)?|suspicio(?:us|n)(?: \w+)? (?:of|about|on|towards?)"
    r"|accus(?:e|ing)|watch(?:ing)?(?: out for)?|eyes?(?: \w+)? on"
    r"|(?:rather|should|let's|suggest|want to|we)(?: \w+){0,2} look(?: \w+)? at"
    r"|focus(?:ing)?(?: \w+)? on|target(?:ing)?|push(?:ing)?(?:(?: \w+)? (?:towards?|on|for))?"
    r"|press(?:ing|ure)?(?: on)?|go(?:ing)? after|flag(?:ging|ged)?"
    r"|(?:worried|concerned|nervous|uneasy) about|wary of"
    r"|(?:don't|do not|can't|cannot|not)(?: \w+)? (?:trust|buy|believe)(?:ing)?"
    r"|lynch(?:ing)?|eliminat(?:e|ing)|remov(?:e|ing)|convict(?:ing)?"
    r"|wolves are|zero(?:ing)? in on|(?:sit|stay|lock|stick)(?:t?ing)? (?:on|with)|rather it go towards?|land(?:ing)? on|call(?:ing)? out"
    r") (?P<at>" + _SEATS + r")(?! ?(?:wol|vill|card|seat|cent|vote|play|of\b|being (?:a )?(?:vill|clean|hon)))", re.I)

#: A verdict on a seat already named in the clause, or in the one before it.
_WRONG = re.compile(
    r"\b(?:lying|liar|lied|a lie|(?<!one )(?<!other )(?<!second )(?:were)?wolf(?! (?:claim|in|team|pair|is|was|card (?:in|is)))|are (?:the |both )?wolves"
    r"|wolf(?:y|ish)|suspicious(?:ly)?|suspect|deflect\w*|red flag|worth watching"
    r"|one to watch|evasive|dodg\w+|bluff\w*|fabricat\w*|contradict\w*|misdirect\w*"
    r"|(?:doesn't|don't|does not|not) (?:add|hold|line|track|check|make)\w*"
    r"(?: (?:up|out|sense))?|fall(?:s|ing) apart|inconsistent|convenient|fishing"
    r"|overcompensat\w*|too (?:quick|quickly|eager|confident|fast|hard|smooth|clean|neat)"
    r"|(?:right|best|strongest|clearest|obvious|top|safest?|prime|better|main) (?:\w+ )?"
    r"(?:target|suspect|vote|bet|lead|candidate)s?|(?:feels?|seems?|sounds?|looks?|is) "
    r"(?:\w+ )?(?:off|odd|wrong|shaky|messy|weird|strange|fishy|rehearsed|scripted|forced)"
    r"|concerning|opportunistic|calculated|is a tell|the threat|scrutin\w+|no sense|vague"
    r"|steer(?:ing)? the (?:vote|narrative)|(?:weird|odd|strange) \w+"
    r"|(?:watching|voting|suspect|don't trust|uneasy about|pointing at) you\b"
    r"|hiding (?:something|behind|a )|(?:is|as|gets) my (?:vote|point|read|pick)|weakest|vaguest"
    r"|you're done|stalling|covering for)", re.I)

_SPLIT = re.compile(r"(?<=[.!?;:])\s+|\s+[-\u2013\u2014]+\s+|,? but ", re.I)
_NEGATED = re.compile(r"\b(?:not|never|no|isn't|aren't|won't|don't|doesn't|didn't|can't"
                      r"|wouldn't|shouldn't|nothing|without|before|instead of)"
                      r"(?: [\w']+){0,4} ?$", re.I)
_REPORTED = re.compile(r"\b(?:\d|you|they|who|everyone|both)\b(?:'\w+)?"
                       r"(?![^,]*\b(?:I|we|let's)\b)[^,]*$", re.I)
_SUPPOSED = re.compile(r"\b(?:if|unless|whether|could|might|may|whoever|suppose)\b",
                       re.I)
_BACK = re.compile(r"(?:and |so |which |honestly,? )?(?:that|this|it|they|you|their|your"
                   r"|classic|textbook|which|suspicious|feels|sounds|seems)\b", re.I)


#: A seat named straight after one of these is acted ON; the verdict is on the actor.
_ACTED_ON = re.compile(r"(?:\b(?:at|on|to|towards?|onto|with|against|of|for|about|from"
                       r"|like|swapped|took|checked|saw|accus\w+|target\w*|push\w*|and"
                       r"|me|trust|agree|between)) $", re.I)
_SAYS = re.compile(r"\b(?:says?|said|saying|claims?|claimed|claiming|calls?|called)"
                   r"(?: that)? (?=seat|\d)", re.I)


def _subject(clause: str, named: list[re.Match]) -> set[int]:
    acting = [n for n in named if not _ACTED_ON.search(clause[:n.start()])]
    return _digits((acting or named)[-1][0]) if named else set()


def _digits(text: str) -> set[int]:
    return {int(d) for d in re.findall(r"\d", text)}


def accused(text: str, speaker: int) -> set[int]:
    out: set[int] = set()
    last: set[int] = set()
    for clause in _SPLIT.split(text.replace("\u2019", "'")):
        named = list(_NAMED.finditer(clause))
        for m in _PUSH.finditer(clause):
            own_no = re.match(r"(?:don't|do not|can't|cannot|not)\b", m[0], re.I)
            before = clause[:m.start()]
            if (own_no or not _NEGATED.search(before)) and not _REPORTED.search(before):
                out |= _digits(m["at"])
        for m in _WRONG.finditer(clause):
            before = clause[:m.start()]
            if (clause.rstrip().endswith("?") or _SAYS.search(before)
                    or _SUPPOSED.search(before)
                    or _NEGATED.search(before)):
                continue
            prior = [n for n in named if n.start() < m.start()]
            if prior:
                out |= _subject(clause, prior)
            elif not named and _BACK.match(clause.strip()) and len(last) == 1:
                out |= last
        if named:
            last = _subject(clause, named)
    return out - {speaker}


def score(labelled: list[tuple[str, int, list[int]]], rule) -> dict[str, int]:
    """Counts over (speech, speaker, labelled seats): seats named rightly, seats
    named, seats labelled; then speeches the rule enters (exactly one seat), those
    whose label is that same one seat, and speeches labelled with one seat."""
    c = dict.fromkeys(("hit", "named", "labelled", "entered", "entered_right",
                       "single"), 0)
    for text, speaker, label in labelled:
        got, want = rule(text, speaker), set(label)
        c["hit"] += len(got & want)
        c["named"] += len(got)
        c["labelled"] += len(want)
        c["entered"] += len(got) == 1
        c["entered_right"] += len(got) == 1 and got == want
        c["single"] += len(want) == 1
    return c


def load_labels(path: str, records: str) -> dict[str, list]:
    """Labels name a speech by (record, game, round, seat), never by its text: the
    transcripts are not in the tree."""
    with open(path, encoding="utf-8") as fh:
        sets = json.load(fh)
    said: dict[tuple, str] = {}
    for stem in sorted({r[0] for rows in sets.values() for r in rows}):
        with open(f"{records}/{stem}.json.jsonl", encoding="utf-8") as fh:
            for line in fh:
                game = json.loads(line)
                for r, speech in enumerate(rounds(game), 1):
                    said.update({(stem, game["game"], r, s): t for s, t in speech})
    return {name: [(said[tuple(key)], key[3], label) for *key, label in rows]
            for name, rows in sets.items()}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--labels"]:
        sets = load_labels(args[1], args[2] if args[2:] else "eval/records")
        for which, labelled in sets.items():
            for name, rule in (("narrow", narrow), ("broad", accused)):
                c = score(labelled, rule)
                print(f"{which}, {name}: {len(labelled)} speeches; seats named "
                      f"rightly {c['hit']}/{c['named']}, labelled seats found "
                      f"{c['hit']}/{c['labelled']}; entered {c['entered']}, "
                      f"{c['entered_right']} of them right, {c['single']} "
                      "labelled with one seat")
        return 0
    for path in args:
        with open(f"{path}.jsonl", encoding="utf-8") as fh:
            games = [json.loads(line) for line in fh if line.strip()]
        print("\n".join(report(path, games, accused)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
