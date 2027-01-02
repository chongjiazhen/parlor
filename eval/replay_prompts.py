"""Does a changeling record still pair with today's code? No GPU, seconds.

    py -3 -m eval.replay_prompts eval/records/cl-base2.json

A prompt arm is read against a control played earlier, and that is one variable
only while the code still deals the control's games and still writes the control's
prompts. `docs/changeling-turns-criterion.md` lost its control to a rules merge,
and only a paragraph said so. This plays the record's own moves back through the
current referee and compares, on every decision, the prompt's length against the
``prompt_size`` the record carries, and every game's dawn truth.

A length is not the bytes: a same-length rewrite passes. What it catches is any
line added, removed or resized, and any change to the deal. A decision whose first
attempt was refused, or sent back for length, carries the complaint in its size and
is skipped and counted.
Exits 0 when everything matches and 1 otherwise, so a recipe can gate on it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from games.changeling.phrasing import PHRASINGS
from games.changeling.referee import (OVERLONG_CUT, TURNS_SIMULTANEOUS,
                                      ChangelingReferee)
from games.changeling.roles import DEFAULT_THEME, THEMES


def replay(args: dict, games: list[dict]) -> dict:
    """Counts of decisions compared, skipped and mismatched, and moved deals."""
    out = {"compared": 0, "skipped": 0, "mismatched": [], "deals_moved": []}
    for game in games:
        index = game["game"]
        ref = ChangelingReferee.new(
            args["seats"], seed=args["seed"] + index,
            theme=THEMES[args["theme"]] if args["theme"] else DEFAULT_THEME,
            discussion_rounds=args["rounds"], briefing=args["briefing"],
            turn_mode=args["turns"], phrasing=PHRASINGS[args["phrasing"]],
            overlong=args.get("overlong", OVERLONG_CUT))
        ref.notebook = bool(args.get("notebook"))
        if {str(s): ref.holds(s).key for s in range(ref.n)} != game["truth"]:
            out["deals_moved"].append(index)
            continue
        spoken = iter(game["utterances"])
        target = {v["seat"]: v["target"] for v in game["votes"]}
        turns = 0
        # `speak` strips before it truncates, so a line cut at the cap on a space
        # was published with it and loses it on the way back in.
        # Counted when the line is PUBLISHED, which `simultaneous` holds to the close.
        lost = held = 0
        for d in game["decision_log"]:
            seat = d["seat"]
            if d["refusals"] or d.get("resends"):
                out["skipped"] += 1
            else:
                out["compared"] += 1
                size = len(ref.prompt_for(seat)) + lost
                if size != d["prompt_size"]:
                    out["mismatched"].append((index, d["turn"], size,
                                              d["prompt_size"]))
            ref.note(seat, d.get("note", ""))
            if d["phase"] == "vote":
                ref.cast(seat, target[seat])
                continue
            if d["played"] == "listens":
                ref.listen(seat)
            else:
                said = next(spoken)
                held += len(said) - len(ref.speak(seat, said))
            if ref.turn_mode != TURNS_SIMULTANEOUS or (turns + 1) % ref.n == 0:
                lost, held = lost + held, 0
            turns += 1
            if turns % ref.n == 0:
                ref.close_round()
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0])
    args = json.loads(path.read_text(encoding="utf-8"))["args"]
    with open(f"{path}.jsonl", encoding="utf-8") as fh:
        games = [json.loads(line) for line in fh if line.strip()]
    r = replay(args, games)
    ok = bool(r["compared"]) and not r["mismatched"] and not r["deals_moved"]
    print(f"{path}: {len(games)} games, {r['compared']} prompts compared, "
          f"{r['skipped']} skipped as retried first")
    print(f"   deals moved {len(r['deals_moved'])}, prompt lengths moved "
          f"{len(r['mismatched'])}")
    for index, turn, now, then in r["mismatched"][:5]:
        print(f"   game {index} turn {turn}: {now} now, {then} on the record")
    print(f"   -> {'PAIRS with this code' if ok else 'DOES NOT PAIR'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
