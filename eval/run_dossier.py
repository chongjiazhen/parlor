"""Run N scripted games of dossier. CPU only - no backend, no model.

    py -3 -m eval.run_dossier --games 200 --policy heuristic --seed 1000

What this reports: the win split, the fallback rate every number here ships
beside, and gate #1's audited-turn count. A leak does not appear in the report -
it RAISES out of ``play_game`` and the run dies, which is the point. No model has
sat here, so nothing this prints is a measurement of one.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter

from core.stats import wilson
from games.dossier.deal import Deal
from games.dossier.player import HeuristicSeat, RandomSeat, play_game
from games.dossier.referee import OFFICE, DossierReferee

POLICIES = ("random", "heuristic", "mixed")


def policies_for(name: str, seats: int, seed: int) -> dict:
    if name == "random":
        return {s: RandomSeat(seed) for s in range(seats)}
    if name == "heuristic":
        return {s: HeuristicSeat() for s in range(seats)}
    return {s: HeuristicSeat() if s % 2 else RandomSeat(seed) for s in range(seats)}


def one_game(index: int, args) -> dict:
    """``seed`` is the GAME's: the deal and every seat's sampler draw from it."""
    seed = args.seed + index
    seats = args.seats or 4 + index % 5
    ref = DossierReferee(Deal.make(seats, seed=seed))
    rec = play_game(ref, policies_for(args.policy, seats, seed), seed=seed)
    return {"index": index, "seed": seed, "seats": seats, "winner": rec.winner,
            "office_score": rec.office_score, "faction_score": rec.faction_score,
            "removed": rec.removed, "decisions": rec.decisions,
            "fallbacks": rec.fallbacks, "audited": rec.audited}


def score(games: list[dict]) -> dict:
    decisions = sum(g["decisions"] for g in games)
    fallbacks = sum(g["fallbacks"] for g in games)
    office = sum(g["winner"] == OFFICE for g in games)
    return {"games": len(games), "office_wins": office,
            "office_ci": wilson(office, len(games)),
            "winners": dict(Counter(g["winner"] for g in games)),
            "removals": sum(len(g["removed"]) for g in games),
            "decisions": decisions, "fallbacks": fallbacks,
            "fallback_rate": fallbacks / decisions if decisions else 0.0,
            "audited": sum(g["audited"] for g in games)}


def report(s: dict, args) -> str:
    ci = s["office_ci"]
    ci_txt = f"[{ci[0]:.3f}, {ci[1]:.3f}]" if ci else "n/a"
    return "\n".join([
        f"dossier  policy={args.policy}  games={s['games']}  seed={args.seed}",
        f"office wins {s['office_wins']}/{s['games']}  95% CI {ci_txt}",
        f"winners {s['winners']}",
        f"removals {s['removals']}",
        f"fallback rate {s['fallback_rate']:.3f} "
        f"({s['fallbacks']}/{s['decisions']})",
        f"gate #1: {s['audited']} prompts audited, 0 leaks (a leak raises)",
    ])


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description="run N scripted games of dossier")
    ap.add_argument("--games", type=int, default=10)
    ap.add_argument("--policy", choices=POLICIES, default="heuristic")
    ap.add_argument("--seats", type=int, default=0,
                    help="fixed table size 4-8; 0 cycles 4..8 by game index")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", help="write the per-game rows here as JSON")
    args = ap.parse_args(argv)
    games = [one_game(i, args) for i in range(args.games)]
    s = score(games)
    print(report(s, args))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"summary": s, "games": games}, f, indent=1)
    return s


if __name__ == "__main__":
    main()
