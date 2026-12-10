"""The dossier run driver: seeding, the fallback count, and that it reports."""

from __future__ import annotations

import contextlib
import io
import unittest

from eval.run_dossier import main


def run(*argv: str) -> tuple[dict, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        s = main(list(argv))
    return s, out.getvalue()


class TestRunDossier(unittest.TestCase):
    def test_every_policy_runs_clean(self):
        for policy in ("random", "heuristic", "mixed"):
            s, text = run("--games", "15", "--policy", policy, "--seed", "7")
            self.assertEqual(s["games"], 15)
            self.assertEqual(s["fallback_rate"], 0.0)
            self.assertEqual(s["audited"], s["decisions"])
            self.assertIn("fallback rate", text)

    def test_the_seed_pins_the_run(self):
        a, _ = run("--games", "10", "--policy", "random", "--seed", "3")
        b, _ = run("--games", "10", "--policy", "random", "--seed", "3")
        c, _ = run("--games", "10", "--policy", "random", "--seed", "4")
        self.assertEqual(a, b)
        self.assertNotEqual((a["winners"], a["removals"], a["decisions"]),
                            (c["winners"], c["removals"], c["decisions"]))


if __name__ == "__main__":
    unittest.main()
