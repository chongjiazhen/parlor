"""Is the server playing the model the control was played on?

    py -3 -m eval.same_play eval/records/cl-base2.json <probe>.json

An alias proves nothing: the same name can serve other weights, another quant or
another server build. A local run is a function of its seed
(`docs/reproducibility.md`), so replaying the control's first games on its own
settings must return its own words. This compares every utterance, vote, thought
and refusal, and exits 1 on any difference or when no game could be compared.

A game the control fell back in is left out: fallbacks drew from the deal's random
stream until 2026-12-31 and draw from their own now.
"""

from __future__ import annotations

import json
import sys


def _play(game: dict) -> dict:
    return {"utterances": game["utterances"],
            "votes": [(v["seat"], v["target"]) for v in game["votes"]],
            "decision_log": [(d["played"], d["think"], d["refused"])
                             for d in game["decision_log"]]}


def compare(control: list[dict], probe: list[dict]
            ) -> tuple[list[int], list[tuple[int, str]]]:
    """(games compared, [(game, first part of the play that differs)])."""
    by = {g["game"]: g for g in control}
    seen, differ = [], []
    for g in probe:
        then = by.get(g["game"])
        if then is None or then["fallbacks"]:
            continue
        seen.append(g["game"])
        a, b = _play(then), _play(g)
        part = next((k for k in a if a[k] != b[k]), None)
        if part:
            differ.append((g["game"], part))
    return seen, differ


def main(argv: list[str] | None = None) -> int:
    paths = sys.argv[1:] if argv is None else argv
    records = []
    for path in paths[:2]:
        with open(f"{path}.jsonl", encoding="utf-8") as fh:
            records.append([json.loads(line) for line in fh if line.strip()])
    seen, differ = compare(*records)
    ok = bool(seen) and not differ
    print(f"games compared {seen}, differing {differ}")
    print(f"   -> {'SAME play as the control' if ok else 'NOT the control model'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
