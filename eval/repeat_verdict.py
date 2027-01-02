"""Do changeling seats repeat each other? Scored as the criterion promised.

    py -3 -m eval.repeat_verdict [records-dir]
    py -3 -m eval.repeat_verdict --draw [records-dir]

`docs/changeling-repeat-criterion.md` binds every number here. Two records, `fixed`
and `simultaneous`; the statistic is how often two seats that each accuse one seat in
a round accuse the same one, under `eval.accusations`.

**The order is enforced.** The matcher is checked on labelled speeches before any
agreement rate prints: `--draw` writes the speeches out shuffled and without their
arm, the labels go in ``LABELS`` as one list of seats per speech in that order, and
until the file exists the verdict withholds its rates. A rate seen first would be a
reason to label one way.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import random
import sys
from pathlib import Path

from core import integrity
from core.stats import bootstrap_ci, wilson
from eval import accusations
from eval.accusations import accused
from eval.round_agreement import accused as narrow
from eval.round_agreement import chance, pairs, rounds
from eval.skin_pair_verdict import newcombe

STEMS = {"fixed": "cl-repeat-fixed", "simultaneous": "cl-repeat-simul"}
LABELS = Path("eval/repeat_labels.json")
_COMMON = {"arm": "llm", "theme": "folk", "seats": 5, "seed": 30000, "rounds": 2,
           "no_thinking": True, "temperature": 0.8,
           "model": "Qwen4-35B-A3B-STQ-2.750bpw-12GB", "games": 300,
           "backend": "local", "register": "character", "phrasing": "as-is",
           "retries": 2, "max_tokens": 1536, "timeout": 240.0, "briefing": False,
           "notebook": False, "overlong": "resend"}
EXPECTED = {n: {**_COMMON, "turns": n} for n in STEMS}

#: The matcher the criterion was written against, as ``rules_sha`` reads it.
RULES_SHA = "aa1f1f5160858592"
DRAW_PER_ARM = 150
MIN_PAIRS = 150
MIN_RIGHT = 0.60
MAX_CUT = 0.05


def rules_sha() -> str:
    """One hash over everything that decides what the matcher enters."""
    parts = [getattr(accusations, n).pattern for n in (
        "_NAMED", "_PUSH", "_WRONG", "_SPLIT", "_NEGATED", "_REPORTED",
        "_SUPPOSED", "_BACK", "_ACTED_ON", "_SAYS")]
    parts += [inspect.getsource(f).replace("\r\n", "\n") for f in (
        accused, accusations._subject, accusations._digits, pairs, rounds)]
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:16]


def draw(games: dict[str, list[dict]], per_arm: int = DRAW_PER_ARM) -> list[tuple]:
    """(arm, speaker, speech), the same rows in the same shuffled order every time."""
    rng = random.Random("changeling-repeat-labels")
    out = []
    for arm in STEMS:
        said = [(arm, s, t) for g in games[arm] for r in rounds(g) for s, t in r]
        out += rng.sample(said, min(per_arm, len(said)))
    rng.shuffle(out)
    return out


def matcher_check(rows: list[tuple], labels: list[list[int]]
                  ) -> tuple[dict[str, tuple[int, int]], list[str]]:
    """(right, entered) per arm, and every reason the matcher may not be used."""
    if len(labels) != len(rows):
        return {}, [f"{len(labels)} labels for {len(rows)} speeches"]
    tally = {arm: [0, 0] for arm in STEMS}
    for (arm, speaker, text), label in zip(rows, labels):
        got = accused(text, speaker)
        if len(got) == 1:
            tally[arm][0] += got == set(label)
            tally[arm][1] += 1
    why = [f"{arm}: {r}/{n} entered speeches right, the floor is {MIN_RIGHT:.0%}"
           for arm, (r, n) in tally.items() if not n or r / n < MIN_RIGHT]
    gap = newcombe(*tally["fixed"], *tally["simultaneous"])
    if gap and (gap[0] > 0 or gap[1] < 0):
        why.append("the matcher is right more often on one arm than the other, "
                   f"Newcombe [{gap[0]:+.2%}, {gap[1]:+.2%}]")
    return {a: (r, n) for a, (r, n) in tally.items()}, why


def _sum(per: list, r: int | None = None) -> tuple[int, int]:
    cells = [c for g in per for i, c in enumerate(g) if r in (None, i)]
    return sum(c[0] for c in cells), sum(c[1] for c in cells)


def _gap(units: list, r: int | None = None) -> float | None:
    """Pooled agreement, `simultaneous` minus `fixed`, over (fixed, simul) games."""
    (fa, fn), (sa, sn) = (_sum([u[i] for u in units], r) for i in (0, 1))
    return sa / sn - fa / fn if fn and sn else None


def verdict(fixed: list, simul: list) -> dict:
    """INFORMS when the pooled interval excludes zero and both rounds lean its way."""
    units = list(zip(fixed, simul, strict=True))
    small = [n for n, per in (("fixed", fixed), ("simultaneous", simul))
             if _sum(per)[1] < MIN_PAIRS]
    diff, ci = _gap(units), bootstrap_ci(units, _gap)
    by_round = [(_gap(units, r), bootstrap_ci(units, lambda s, r=r: _gap(s, r)))
                for r in (0, 1)]
    if small or ci is None:
        call = "REFUSED"
    elif (ci[0] > 0 or ci[1] < 0) and all(
            d is not None and d * diff > 0 for d, _ in by_round):
        call = "INFORMS"
    else:
        call = "NOT SHOWN"
    return {"diff": diff, "ci": ci, "rounds": by_round, "small": small, "call": call}


def _load(records: Path, stem: str) -> tuple[list[dict], dict]:
    with open(records / f"{stem}.json", encoding="utf-8") as fh:
        args = json.load(fh)["args"]
    with open(records / f"{stem}.json.jsonl", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()], args


def voids(arm: str, games: list[dict], args: dict) -> list[str]:
    out = [f"{arm}: {k} is {args.get(k, 'ABSENT')!r}, criterion says {v!r}"
           for k, v in EXPECTED[arm].items() if k not in args or args[k] != v]
    if [g["game"] for g in games] != list(range(EXPECTED[arm]["games"])):
        out.append(f"{arm}: the record is not games 0..{EXPECTED[arm]['games'] - 1}")
    out += [f"{arm}: game {g['game']} errored" for g in games if g["error"]]
    fell = sum(g["fallbacks"] for g in games) / max(
        1, sum(g["decisions"] for g in games))
    if fell > integrity.VOID_BAR:
        out.append(f"{arm}: fallback {fell:.2%}")
    said = sum(len(g["utterances"]) for g in games)
    cut = sum(g["cut_speeches"] for g in games)
    if cut > MAX_CUT * said:
        out.append(f"{arm}: {cut}/{said} speeches still cut")
    return out


def _pct(h: int, n: int) -> str:
    return f"{h}/{n} = {h / n:.2%}" if n else "0/0"


def _ci(ci) -> str:
    return f"[{ci[0]:+.2%}, {ci[1]:+.2%}]" if ci else "no interval"


def _shared_target(games: list[dict]) -> tuple[int, int]:
    """(agreed-on seats holding pack at dawn, agreed-on seats), one per agreeing
    pair."""
    hit = total = 0
    for g in games:
        for said in rounds(g):
            named = [(s, *a) for s, t in said if len(a := accused(t, s)) == 1]
            for i, (s, a) in enumerate(named):
                for r, b in named[:i]:
                    if r != s and a == b:
                        total += 1
                        hit += g["truth"][str(a)] == "pack"
    return hit, total


def report(records: Path, labels: Path) -> int:
    games, bad = {}, []
    for arm, stem in STEMS.items():
        if not (records / f"{stem}.json").exists():
            print(f"{arm}: NOT RUN")
            continue
        games[arm], args = _load(records, stem)
        why = voids(arm, games[arm], args)
        bad += why
        g = games[arm]
        print(f"{arm}: {len(g)} games, fallback "
              f"{_pct(sum(x['fallbacks'] for x in g), sum(x['decisions'] for x in g))}, "
              f"cut {sum(x['cut_speeches'] for x in g)}, sent back "
              f"{sum(x['resends'] for x in g)}")
    if rules_sha() != RULES_SHA:
        bad.append(f"the matcher is {rules_sha()}, criterion says {RULES_SHA}")
    for line in bad:
        print(f"   VOID {line}")
    if set(games) != set(STEMS):
        return 3
    if not labels.exists():
        print(f"no {labels} - run --draw and label first; rates withheld")
        return 3
    with open(labels, encoding="utf-8") as fh:
        tally, why = matcher_check(draw(games), json.load(fh))
    print("== the matcher, on speeches labelled blind to their arm")
    for arm, (r, n) in tally.items():
        print(f"   {arm:13s} {_pct(r, n)} of the speeches it enters are right")
    for line in why:
        print(f"   REFUSED {line}")

    per = {a: [[pairs(r, accused)[:2] for r in rounds(g)] for g in games[a]]
           for a in STEMS}
    print(f"== same-round agreement, chance {chance(_COMMON['seats']):.2%}")
    for arm in STEMS:
        print(f"   {arm:13s} " + "; ".join(
            f"{name} {_pct(*_sum(per[arm], r))}"
            for name, r in (("both rounds", None), ("round 1", 0), ("round 2", 1))))
    v = verdict(per["fixed"], per["simultaneous"])
    if v["diff"] is not None:
        print(f"   simultaneous minus fixed {v['diff']:+.2%} {_ci(v['ci'])}   <- the "
              "interval the criterion names")
    for r, (d, ci) in enumerate(v["rounds"], 1):
        if d is not None:
            print(f"   round {r} alone {d:+.2%} {_ci(ci)}")
    for arm in v["small"]:
        print(f"   {arm}: under {MIN_PAIRS} pairs")
    call = "VOID" if bad else "REFUSED" if why else v["call"]
    print(f"   -> {call}")

    print("== free reads, none a verdict")
    for arm in STEMS:
        blind = [x["target_holds_pack"] for g in games[arm]
                 if "pack" in g["truth"].values() for x in g["votes"]
                 if x["knowledge_class"] == "none" and not x["voter_holds_pack"]]
        old = _sum([[pairs(r, narrow)[:2] for r in rounds(g)] for g in games[arm]])
        print(f"   {arm:13s} blind accuracy {_pct(sum(blind), len(blind))} "
              f"{_ci(wilson(sum(blind), len(blind)))}; agreed-on seat held pack "
              f"{_pct(*_shared_target(games[arm]))}; narrow rule {_pct(*old)}")
    return 0 if call in ("INFORMS", "NOT SHOWN") else 3


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    sheet = args[:1] == ["--draw"]
    args = args[1:] if sheet else args
    records = Path(args[0]) if args else Path("eval/records")
    if not sheet:
        return report(records, LABELS)
    sys.stdout.reconfigure(encoding="utf-8")
    for i, (_, speaker, text) in enumerate(draw(
            {a: _load(records, s)[0] for a, s in STEMS.items()})):
        print(f"#{i} (seat {speaker}) {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
