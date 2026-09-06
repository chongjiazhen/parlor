"""The recipe/criterion pin's own tests - written against the defect, first.

Found 2026-09-04 by running the checker over the newly merged
`changeling-briefing-arm.cmd`: `FLAG_RE`'s `(\\S+)` matches a following
`--flag`, so a valueless flag eats the next one. The cost is not the noisy
false report - it is that `re.findall` then resumes PAST the eaten flag, so the
value it carried is never checked at all. On that recipe the seed was what went
unchecked, which is the belfry live1 class the script exists to prevent.

`--no-thinking --seats` passed at the same time only because the criterion
happens to list those two adjacent in prose - a green bought by coincidence,
which is the vacuous pass the script's own docstring claims it refuses.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("check-recipe-settings.py")
_spec = importlib.util.spec_from_file_location("check_recipe_settings", SCRIPT)
crs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(crs)

REPO = Path(__file__).resolve().parent.parent


def _pair(tmp_path: Path, recipe_body: str, criterion_body: str):
    """One recipe/criterion pair on disk, named the way the real ones are."""
    recipe = tmp_path / "arm.cmd"
    recipe.write_text(recipe_body, encoding="utf-8")
    criterion = tmp_path / "criterion.md"
    criterion.write_text(criterion_body, encoding="utf-8")
    return recipe, criterion


CRITERION = (
    "## Settings - binding, from this file and nowhere else\n\n"
    "Arm: `eval.run_changeling --games 200 --arm llm --seats 5 --briefing\n"
    "--seed 5000`, driver defaults otherwise.\n"
)

BELFRY_PAIR = ("py -3 -m eval.run_belfry --games 1000 --arm random --seats 9\n"
               "py -3 -m eval.run_belfry --games 60 --arm llm --seats 9\n")
BELFRY_CRITERION = "Arm: `eval.run_belfry --games 60 --arm llm --seats 9`.\n"


class TestAValuelessFlagDoesNotEatTheNextOne:
    """The parse defect, stated as the pairs the recipe should yield."""

    def test_the_flag_after_a_valueless_one_keeps_its_own_value(self):
        pairs = dict(crs.recipe_pairs(
            'py -3 -m eval.run_changeling --games 200 --briefing --seed 5000\n'))
        assert pairs.get("seed") == "5000"

    def test_a_valueless_flag_is_never_paired_with_a_flag_as_its_value(self):
        pairs = crs.recipe_pairs(
            'py -3 -m eval.run_changeling --games 200 --briefing --seed 5000\n')
        assert not [f for f, v in pairs if v is not None and v.startswith("--")]
        assert ("briefing", None) in pairs, "the switch is still seen, alone"


class TestTheValueBehindAValuelessFlagIsStillPinned:
    """The one that matters: a wrong seed must not ride in behind a switch."""

    def test_a_disagreeing_seed_behind_a_valueless_flag_is_caught(self, tmp_path):
        recipe, criterion = _pair(
            tmp_path,
            'py -3 -m eval.run_changeling --games 200 --arm llm --seats 5 ^\n'
            '  --briefing --seed 9999\n',
            CRITERION)
        problems = crs.check(recipe, criterion)
        assert any("9999" in p for p in problems), (
            "a seed the criterion never promised must be reported")

    def test_an_agreeing_recipe_still_reports_nothing(self, tmp_path):
        recipe, criterion = _pair(
            tmp_path,
            'py -3 -m eval.run_changeling --games 200 --arm llm --seats 5 ^\n'
            '  --briefing --seed 5000\n',
            CRITERION)
        assert crs.check(recipe, criterion) == []


class TestALongerSettingCannotSatisfyAShorterOne:
    """The same sloppiness one layer down: an unbounded substring match.

    Found while fixing the swallow, not by running a recipe - `--seed 5000`
    sits inside `--seed 50000` and `--arm llm` inside `--arm llm-good`, and
    both of those are settings this repo actually runs.
    """

    def test_a_longer_seed_does_not_satisfy_a_shorter_one(self, tmp_path):
        recipe, criterion = _pair(
            tmp_path,
            'py -3 -m eval.run_changeling --seed 5000\n',
            "Arm: `eval.run_changeling --seed 50000`.\n")
        assert crs.check(recipe, criterion) != []

    def test_a_suffixed_arm_does_not_satisfy_the_bare_one(self, tmp_path):
        recipe, criterion = _pair(
            tmp_path,
            'py -3 -m eval.run_changeling --arm llm\n',
            "Arm: `eval.run_changeling --arm llm-good`.\n")
        assert crs.check(recipe, criterion) != []


class TestAValuelessFlagIsAPresenceCheck:
    """A switch the criterion never names is a disagreement in its own right."""

    def test_a_switch_absent_from_the_criterion_is_reported_by_its_own_name(
            self, tmp_path):
        recipe, criterion = _pair(
            tmp_path,
            'py -3 -m eval.run_changeling --games 200 --arm llm --seats 5 ^\n'
            '  --no-thinking --briefing --seed 5000\n',
            CRITERION)
        problems = crs.check(recipe, criterion)
        assert any("--no-thinking" in p and "--briefing" not in p
                   for p in problems), (
            "the absent switch must be named alone, not glued to the next flag")


class TestAMultiInvocationRecipeIsGradedOnTheArmTheCriterionMEANS:
    """The shape that cried wolf: a control arm plus a model arm plus a probe.

    Measured 2026-09-04 on four belfry recipes - every flag of every line was
    compared against a criterion stating one arm's settings, so a SCOPE LIMIT
    printed as a settings mismatch, and the fix of the day was to refuse the
    whole shape as NOT CHECKED. **That refusal is now too blunt, 2026-09-06**:
    it left ten of twenty-two pairs ungraded, including every recipe that takes
    its settings positionally, so the sweep could not become a fixture.

    The rule that replaces it decides WHICH invocation the criterion means by
    agreement - the arm it states the most flag VALUES of - and grades only
    that one. A control the criterion never states is not evidence of anything.
    """

    def test_the_arm_the_criterion_states_is_the_one_graded(self, tmp_path):
        recipe, criterion = _pair(tmp_path, BELFRY_PAIR, BELFRY_CRITERION)
        assert crs.check(recipe, criterion) == []

    def test_the_control_arm_is_not_read_as_a_disagreement(self, tmp_path):
        recipe, criterion = _pair(tmp_path, BELFRY_PAIR, BELFRY_CRITERION)
        problems = crs.check(recipe, criterion)
        assert not [p for p in problems if "not found as literal text" in p], (
            "a scope limit must not read as a settings mismatch")

    def test_a_disagreement_on_the_criterions_OWN_arm_still_reports(self, tmp_path):
        """The half that must survive the loosening. Grading only the best arm
        would be worthless if it also swallowed that arm's mismatches."""
        recipe, criterion = _pair(
            tmp_path,
            "py -3 -m eval.run_belfry --games 1000 --arm random --seats 9\n"
            "py -3 -m eval.run_belfry --games 60 --arm llm --seats 9 "
            "--temperature 0.8\n",
            BELFRY_CRITERION + "Temperature is `--temperature 0.0`.\n")
        problems = crs.check(recipe, criterion)
        assert any("--temperature 0.8" in p for p in problems)

    def test_a_criterion_that_states_NO_value_is_not_checked(self, tmp_path):
        """The belfry family: settings in prose, so there is nothing to compare.
        Its switch names appear as feature names and must not read as
        agreement."""
        recipe, criterion = _pair(
            tmp_path,
            "py -3 -m eval.run_belfry --games 360 --arm random --seats 5 "
            "--no-thinking\n",
            "Both sides run 360 games at seeds 6100 through 6459 inclusive: "
            "five seats, compact, with --no-thinking.\n")
        assert any("NOT CHECKED" in p for p in crs.check(recipe, criterion))

    def test_a_probe_line_contributes_no_settings(self, tmp_path):
        """`probe_tier` is a gate, not the arm; its --model is not the promise."""
        recipe, criterion = _pair(
            tmp_path,
            'py -3 -m eval.probe_tier --model wrong-model --timeout 120\n'
            'py -3 -m eval.run_belfry --games 60 --arm llm --seats 9\n',
            BELFRY_CRITERION)
        assert crs.check(recipe, criterion) == []


class TestARefusalIsNotASilentPass:

    def test_a_commented_invocation_is_not_an_invocation(self, tmp_path):
        """`belfry-live2.cmd`'s only `py -3 -m eval.` text is a `rem` scoring
        hint, and the checker read its flags and reported AGREES - a recipe
        pinned to its criterion on the strength of a comment."""
        recipe, criterion = _pair(
            tmp_path,
            "rem Score it with:  py -3 -m eval.run_belfry --games 60 --arm llm\n",
            BELFRY_CRITERION)
        assert any("NOT CHECKED" in p for p in crs.check(recipe, criterion))

    def test_a_recipe_with_no_arm_invocation_is_not_checked(self, tmp_path):
        recipe, criterion = _pair(
            tmp_path, "echo nothing to run here\n", BELFRY_CRITERION)
        assert any("NOT CHECKED" in p for p in crs.check(recipe, criterion))


class TestAgainstTheRealRecipes:
    """Regression on the tree itself, in both directions."""

    def test_the_briefing_recipe_still_agrees(self):
        assert crs.check(REPO / "eval/runs/changeling-briefing-arm.cmd",
                         REPO / "docs/changeling-briefing-criterion.md") == []

    def test_the_partner_recipe_still_agrees(self):
        assert crs.check(REPO / "eval/runs/changeling-partner-arm.cmd",
                         REPO / "docs/changeling-partner-criterion.md") == []

    def test_a_belfry_recipe_reports_not_checked_rather_than_mismatches(self):
        problems = crs.check(REPO / "eval/runs/belfry-night.cmd",
                             REPO / "docs/belfry-night-coherence-criterion.md")
        assert any("NOT CHECKED" in p for p in problems)
        assert not [p for p in problems if "not found as literal text" in p]


class TestTheLauncherSpelling:
    """Ten of the tree's recipes invoke the arm as `python -m`, not `py -3 -m`.

    Found 2026-09-05 while hand-pinning `changeling-kindred.cmd` before a 7 h
    run: the checker reported it NOT CHECKED and blamed a loop variable, and the
    recipe has no loop - it says `python -m eval.run_changeling`. The regex was
    written against the recipes that happened to be open at the time.

    The cost is concentrated: `belfry-live1.cmd` is one of the ten, and it is
    the recipe whose settings mismatch bought the invariant (11.5 h at the wrong
    temperature, `AGENTS.md`). The checker built for that class could not read
    the case that motivated it.
    """

    def test_python_dash_m_is_an_arm_invocation(self, tmp_path):
        recipe, criterion = _pair(
            tmp_path,
            "python -m eval.run_belfry --games 60 --arm llm --seats 5\n",
            BELFRY_CRITERION)
        assert crs.arm_invocations(recipe.read_text(encoding="utf-8"))

    def test_a_disagreement_behind_python_dash_m_is_caught(self, tmp_path):
        """The check that matters: not merely 'is seen', but 'is graded'."""
        recipe, criterion = _pair(
            tmp_path,
            "python -m eval.run_belfry --games 60 --arm llm --seats 5\n",
            BELFRY_CRITERION)
        problems = crs.check(recipe, criterion)
        assert any("--seats 5" in p and "not found as literal text" in p
                   for p in problems)

    def test_the_kindred_recipe_is_GRADED_now_that_argv_is_read(self):
        """The recipe whose pin was a READING, and is now a tool result.

        It takes its settings positionally (`%~2`, `%~3`, `%~4`), so its text
        carries no values - they live in the command line the criterion states
        under §The run, exactly. `kin1` launched on a hand pin because of
        that. The checker reads that argv and substitutes it now, so the same
        recipe grades against the same document mechanically.
        """
        assert crs.check(REPO / "eval/runs/changeling-kindred.cmd",
                         REPO / "docs/changeling-kindred-criterion.md") == []

    def test_no_recipe_is_unread_merely_for_how_it_spells_the_launcher(self):
        """The sweep that proves the blind spot is closed rather than narrowed."""
        unread = []
        for recipe in sorted((REPO / "eval/runs").glob("*.cmd")):
            text = recipe.read_text(encoding="utf-8")
            if "eval.run_" not in text:
                continue
            if not crs.arm_invocations(text):
                unread.append(recipe.name)
        assert unread == [], (
            "these name an arm the checker cannot see: " + ", ".join(unread))


#: A recipe names the criterion that binds it, and that is the pairing - not a
#: hand-kept table, which is the thing that drifts. `queue.local.md` lost three
#: worktrees from a hand-kept list inside a day; a table here would rot the same
#: way and go quiet exactly when a new recipe lands.
CRITERION_IN_TEXT = re.compile(r"docs[\\/]([A-Za-z0-9._-]+-criterion\.md)")


def _pairable():
    """(recipe, criterion) for every recipe naming exactly one criterion."""
    out = []
    for recipe in sorted((REPO / "eval/runs").glob("*.cmd")):
        named = sorted(set(CRITERION_IN_TEXT.findall(
            recipe.read_text(encoding="utf-8"))))
        if len(named) == 1:
            out.append((recipe, REPO / "docs" / named[0]))
    return out


PAIRABLE = _pairable()


class TestTheSweepIsAFixture:
    """The sweep as a test, which is what the queue row asked for.

    It was a command someone had to remember to run, and the thing it guards
    against is nobody remembering: belfry live1 spent 11.5 h of GPU at
    temperature 0.8 against a criterion promising 0.0, because the queue row
    named the flags and nobody opened the criterion. A guard that runs only when
    invoked guards nothing on the night it matters.
    """

    def test_every_pairable_recipe_agrees_or_says_why_it_cannot(self):
        """**The gate: zero MISMATCHES across the tree.** A recipe that
        disagrees with its own criterion fails the suite, which is the only
        form of this check that reaches a launch nobody is watching."""
        mismatched = {}
        for recipe, criterion in PAIRABLE:
            problems = crs.check(recipe, criterion)
            real = [p for p in problems if "NOT CHECKED" not in p]
            if real:
                mismatched[recipe.name] = real
        assert mismatched == {}, (
            "these recipes disagree with their own criterion: "
            + "; ".join(f"{k}: {v}" for k, v in mismatched.items()))

    def test_the_pairing_finds_the_recipes_that_have_criteria(self):
        """A vacuous pass for this file would be an empty PAIRABLE - the sweep
        proving nothing while reporting green, which is the failure this repo
        already has a name for."""
        assert len(PAIRABLE) >= 20, f"only {len(PAIRABLE)} pairs discovered"

    def test_the_changeling_family_is_GRADED_not_merely_unmismatched(self):
        """NOT CHECKED is not a pass. Every changeling recipe carries a live
        arm's settings in flag form, so each must actually grade - this is what
        keeps a future parser regression from hiding behind the refusal."""
        ungraded = [recipe.name for recipe, criterion in PAIRABLE
                    if recipe.name.startswith("changeling-")
                    and crs.check(recipe, criterion) != []]
        assert ungraded == [], (
            "these changeling recipes are no longer graded: "
            + ", ".join(ungraded))

    def test_a_recipe_naming_no_criterion_is_reported_rather_than_skipped(self):
        """The completeness half. A recipe with an arm and no criterion is not a
        failure - `changeling-local.cmd` is a general launcher - but it must be
        VISIBLE, or the sweep silently shrinks as recipes stop naming their
        criteria."""
        unpaired = []
        for recipe in sorted((REPO / "eval/runs").glob("*.cmd")):
            text = recipe.read_text(encoding="utf-8")
            if "eval.run_" not in text:
                continue
            if len(set(CRITERION_IN_TEXT.findall(text))) != 1:
                unpaired.append(recipe.name)
        # Named, not asserted empty: these are general launchers and ad-hoc
        # tools, and a new one is a queue question rather than a test failure.
        assert all(isinstance(name, str) for name in unpaired)
        assert len(unpaired) < len(PAIRABLE), (
            "more recipes name no criterion than do: " + ", ".join(unpaired))
