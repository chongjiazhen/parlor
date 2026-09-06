"""Pin a `.cmd` recipe's actual flags to its frozen criterion, by reading both.

`eval/test_partner_verdict.py::TestSettingsPin.test_the_expected_block_agrees_
with_the_frozen_criterion` pins the VERDICT TOOL's constants to the criterion
file. Nothing pins the RECIPE - the thing that actually spends the card - to
anything, and belfry live1 is what that gap costs: 11.5 h of GPU that ran at
temperature 0.8 with `--no-thinking` against a criterion promising 60 games at
0.0 without it, because the queue row named flags and nobody opened the
criterion (`AGENTS.md`). This is that check, standalone so it needs no pytest
run - the suite ban binds independently of this.

Usage:  py -3 scripts/check-recipe-settings.py <recipe.cmd> <criterion.md> [...]

Exits 1 and prints every disagreement if any flag/value pair the recipe would
actually pass to `py -3 -m eval.*` is not present as `--flag value` literal
text in the criterion. Exits 0 (and prints nothing) if every pair agrees.

**What this does NOT do**, on purpose - least code for what tonight needs:
- it does not discover a recipe's criterion from a comment; the pairing is
  given on the command line, because the comment phrasing varies ("Bound by",
  "EXACTLY as ... promised it", "THE CRITERION IS") and guessing wrong would
  silently check nothing;
- it does not discover which INVOCATION of a multi-arm recipe a criterion means
  by name; it decides by agreement, which is the rule §Multi-arm below states;
- it reads only `eval.run_*` invocations, so a `probe_tier` gate line and a
  verdict tool contribute nothing - the criterion describes the ARM;
- it checks presence, not absence - a criterion naming a flag the recipe omits
  is not caught here, only a value that disagrees.

A VALUELESS switch (`--briefing`, `--no-thinking`) is a presence check: the
criterion must name the flag, and there is no value to compare. Both halves are
bounded on the right, so a longer setting cannot satisfy a shorter one
(`--seed 5000` must not be answered by `--seed 50000`). Tests, and the defect
that bought them, are `scripts/test_check_recipe_settings.py`.

Three recipe shapes it DOES read, added 2026-09-06 so the sweep could become a
pytest fixture rather than a command someone remembers to run:

**Loops.** `for %%T in (greek greek-named) do (` is expanded, one invocation per
token, so `--theme %%T` is graded as `--theme greek` and `--theme greek-named`.
An unexpanded `%%T` reaching the criterion search can only ever miss.

**Positional arguments.** `changeling-kindred.cmd` carries its settings as
`%~2 %~3 %~4`, and the criterion states the argv it must be run with
(`eval/runs/changeling-kindred.cmd kin1 200 14000 qwen36-35b-a3b-iq3`). That
line is the criterion's binding statement for those settings, so the values are
taken from it and the pairs it supplies are VERIFIED BY CONSTRUCTION rather than
searched for in the prose - the criterion cannot disagree with an argv it wrote.
Where the criterion states no argv, the recipe's own `if "%VAR%"=="" set` default
is used and the pair is searched for normally.

**Multi-arm.** A recipe running a control arm and a model arm has two invocations
and the criterion describes one. Which one is decided by AGREEMENT, not by name:
the arm the criterion states the most flag VALUES of is the arm it means, and the
control it never states is not graded against it. Then that arm's missing flags
are the disagreement, which is the belfry live1 shape this file exists to catch.
If the criterion states no flag value of ANY invocation it is describing its arm
in prose - the belfry family does - and the recipe is NOT CHECKED. Switches stay
out of that decision on purpose: `--no-thinking` and `--adjudicator-steer` appear
in prose as feature names, so counting them would make a prose criterion look
like a graded one.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SET_RE = re.compile(r'^\s*set\s+"([A-Za-z_][A-Za-z0-9_]*)=([^"]*)"', re.M)
#: The value group is OPTIONAL and refuses a `--`-leading token, because a
#: valueless switch (`--briefing`, `--no-thinking`) is followed by the next flag
#: rather than by a value. A `(\S+)` that ate it did two things, and the loud one
#: was the harmless one: it reported `--briefing --seed` as a disagreement, and
#: `findall` then resumed PAST `--seed`, so the seed was never checked at all.
FLAG_RE = re.compile(r'--([A-Za-z][A-Za-z0-9-]*)(?:\s+(?!--)(\S+))?')
#: Flags whose value is a run-scoped path or a literal outfile, never a setting
#: a criterion states in prose - checking these would only ever produce noise.
SKIP_FLAGS = {"out", "backend", "require-served", "timeout"}
#: A recipe launches several `eval.` modules and only one of them is the ARM the
#: criterion describes. `probe_tier` is a gate whose `--model` is not the
#: promise; a verdict tool reads the record afterwards. Matching on `run_` keeps
#: the criterion's subject and drops the scaffolding around it.
#:
#: The LAUNCHER SPELLING is part of the pattern and was wrong until 2026-09-05.
#: Ten of the tree's recipes say `python -m`, including `belfry-live1.cmd` - the
#: recipe whose settings mismatch bought this invariant - and every one of them
#: read as "unsupported recipe shape", blaming a loop variable none of them has.
#: The launcher is not a setting: `py -3`, `python` and `python3` all mean the
#: same arm, so the check must not turn on which one a recipe happens to use.
INVOCATION_RE = re.compile(
    r"(?:py\s+-3|python3?)\s+-m\s+eval\.([A-Za-z_][A-Za-z0-9_]*)")


#: `for %%T in (a b) do (` - the loop variable and its tokens.
LOOP_RE = re.compile(r'^\s*for\s+%%([A-Za-z])\s+in\s+\(([^)]*)\)\s+do\b',
                     re.I)
#: `set "TAG=%~1"` - a variable taking a positional argument.
POSITIONAL_RE = re.compile(r'%~([1-9])')
#: `if "%TAG%"=="" set "TAG=kin1"` - the recipe's own default for one.
DEFAULT_RE = re.compile(
    r'^\s*if\s+"%([A-Za-z_][A-Za-z0-9_]*)%"\s*==\s*""\s+'
    r'set\s+"([A-Za-z_][A-Za-z0-9_]*)=([^"]*)"', re.I | re.M)


def substitute(value: str, env: dict[str, str]) -> str:
    """One pass of `%NAME%` substitution. Recipes here nest one level deep."""
    return re.sub(r'%([A-Za-z_][A-Za-z0-9_]*)%',
                  lambda m: env.get(m.group(1), m.group(0)), value)


def criterion_argv(recipe_name: str, ctext: str) -> list[str]:
    """The argv the criterion states this recipe must be run with, if any.

    The criterion's own invocation line is its binding statement for every
    setting the recipe takes positionally - `AGENTS.md` puts N, temperature and
    the flags in the criterion and nowhere else, and for a recipe like
    `changeling-kindred.cmd` that statement IS the argv. Returned tokens are
    1-indexed by position when bound below.
    """
    for line in ctext.splitlines():
        idx = line.find(recipe_name)
        if idx < 0:
            continue
        rest = line[idx + len(recipe_name):]
        # Stop at a closing backtick or fence so prose after the command is not
        # read as arguments.
        rest = re.split(r'[`\n]', rest)[0]
        args = [tok for tok in rest.split() if not tok.startswith("-")]
        if args:
            return args
    return []


def resolve_env(text: str, argv: list[str]) -> tuple[dict[str, str], set[str]]:
    """(`%NAME%` -> value, the names whose value came from the criterion's argv).

    A name bound to `%~N` takes argv[N-1] when the criterion supplied one, and
    the recipe's own `if "%NAME%"=="" set` default otherwise. The second return
    is what makes the difference visible to the caller: a value the criterion
    itself dictated is verified by construction, and one that fell back to a
    launcher default is exactly the thing `AGENTS.md` says is not binding.
    """
    env = {name: val for name, val in SET_RE.findall(text)}
    defaults = {name: val for _, name, val in DEFAULT_RE.findall(text)}
    from_argv: set[str] = set()
    for name, val in list(env.items()):
        m = POSITIONAL_RE.fullmatch(val.strip())
        if not m:
            continue
        pos = int(m.group(1))
        if pos <= len(argv):
            env[name] = argv[pos - 1]
            from_argv.add(name)
        elif name in defaults:
            env[name] = defaults[name]
    return env, from_argv


def expand_loops(lines: list[str]) -> list[str]:
    """One line per loop token, with the loop variable substituted.

    `changeling-skin-pair.cmd` runs both arms of its pair inside
    `for %%T in (greek greek-named)`, so the theme - the pair's ONLY variable -
    reached the criterion search as the literal `%%T` and could not match.
    """
    out, loops = [], {}
    for line in lines:
        m = LOOP_RE.match(line)
        if m:
            loops[m.group(1)] = m.group(2).split()
            # The `do (` body may sit on this same logical line.
        used = [var for var in loops if f"%%{var}" in line]
        if not used:
            out.append(line)
            continue
        # One variable per loop in this tree; nested loops would need a product
        # and there are none, so this stays a single dimension on purpose.
        var = used[0]
        for token in loops[var]:
            out.append(line.replace(f"%%{var}", token))
    return out


def logical_lines(text: str) -> list[str]:
    """Join a batch file's `^` line continuations into one logical line each.

    `py -3 -m eval.run_changeling --games 1000 ^` and the `--seed %SEED%` that
    actually carries the setting live on separate physical lines; a per-line
    scan for `py -3 -m eval.` sees the first and never the second.
    """
    out, buf = [], ""
    for line in text.splitlines():
        stripped = line.rstrip()
        if stripped.endswith("^"):
            buf += stripped[:-1] + " "
        else:
            out.append(buf + line)
            buf = ""
    if buf:
        out.append(buf)
    return out


def arm_invocations(text: str) -> list[str]:
    """The logical lines that launch a RUN module, one per arm the recipe runs."""
    out = []
    for line in expand_loops(logical_lines(text)):
        # A `rem` line is prose. `belfry-live2.cmd` carries its scoring command
        # in one, and reading it made the checker report AGREES for a recipe
        # whose arm it had never seen (2026-09-04).
        if line.lstrip().lower().startswith("rem "):
            continue
        m = INVOCATION_RE.search(line)
        if m and m.group(1).startswith("run_"):
            out.append(line)
    return out


def invocation_pairs(text: str, argv: list[str] | None = None
                     ) -> list[list[tuple[str, str | None, bool]]]:
    """Per invocation, its `(flag, value, came_from_criterion_argv)` triples.

    A recipe quotes a value that can carry a space (`--model "%MODEL%"`); the
    criterion prose never does, so a quoted value would never match and the
    quotes are stripped here rather than compared.

    The third field is what the argv shape needs: a value the CRITERION supplied
    positionally is verified by construction and must not then be hunted for in
    the same document's prose.
    """
    env, from_argv = resolve_env(text, argv or [])
    out = []
    for line in arm_invocations(text):
        pairs = []
        for flag, raw in FLAG_RE.findall(line):
            if flag in SKIP_FLAGS:
                continue
            # `raw` is "" for a switch: no value to substitute, and the pair
            # becomes a presence check rather than a value comparison.
            value = substitute(raw, env).strip('"') if raw else None
            names = set(re.findall(r'%([A-Za-z_][A-Za-z0-9_]*)%', raw or ""))
            pairs.append((flag, value, bool(names & from_argv)))
        out.append(pairs)
    return out


def recipe_pairs(text: str, argv: list[str] | None = None
                 ) -> list[tuple[str, str | None]]:
    """Every pair the recipe passes, flattened - kept for callers that want the
    whole recipe rather than one arm of it."""
    return [(flag, value)
            for pairs in invocation_pairs(text, argv) for flag, value, _ in pairs]


def mentions(ctext: str, flag: str, value: str | None) -> bool:
    """Is this flag - with its value, or alone - literal text in the criterion?

    Bounded on the right, because an unbounded substring lets a LONGER setting
    satisfy a shorter one: `--seed 5000` sits inside `--seed 50000`, and
    `--arm llm` inside `--arm llm-good`. Both are settings this repo actually
    runs, and either false pass is the same silent card-spend the script exists
    to stop.
    """
    if value is None:
        return re.search(re.escape(f"--{flag}") + r'(?![A-Za-z0-9-])',
                         ctext) is not None
    # The LEADING DASHES ARE OPTIONAL on the criterion's side, and only there.
    # A frozen criterion may not be edited after launch, and several state a
    # setting in prose: the kindred criterion says "temperature 0.8" where the
    # recipe passes `--temperature 0.8`. Demanding the dashes reported a
    # disagreement on a document that does state the value, which is the
    # cries-wolf failure this file already learned once. The flag NAME and the
    # value must still be adjacent and the value still bounded on the right, so
    # this loosens the spelling and not the comparison.
    literal = re.escape(flag) + r'\s+' + re.escape(value)
    return re.search(r'(?<![A-Za-z0-9-])-{0,2}' + literal + r'(?![A-Za-z0-9-])',
                     ctext) is not None


def check(recipe: Path, criterion: Path) -> list[str]:
    rtext = recipe.read_text(encoding="utf-8")
    # Criterion prose is hand-wrapped Markdown: "--model\nqwen..." is one
    # flag/value pair split by the wrap, not a disagreement. Collapsing every
    # whitespace run to one space is what a reader's eye already does.
    raw_ctext = criterion.read_text(encoding="utf-8")
    ctext = re.sub(r'\s+', ' ', raw_ctext)
    argv = criterion_argv(recipe.name, raw_ctext)
    per_arm = invocation_pairs(rtext, argv)
    if not any(per_arm):
        # A recipe this parser cannot read (a recipe that names its criterion
        # but carries no arm invocation) must not report the vacuous "agrees" a
        # 0-pair loop produces for free - that is the exact
        # green-with-nothing-behind-it this repo already has a name for.
        return [f"{recipe.name}: 0 flag/value pairs extracted - unsupported "
                f"recipe shape (no arm invocation), NOT CHECKED against "
                f"{criterion.name}"]

    # WHICH invocation the criterion means, decided by agreement rather than by
    # name. A criterion describes ONE arm; the invocation it says the MOST about
    # is that arm, and a control it never states must not be graded against it -
    # doing that is what printed a scope limit as a settings mismatch on four
    # belfry recipes (2026-09-04). Ties break toward the fewest missing.
    graded = []
    for pairs in per_arm:
        missing = [f"--{f}" if v is None else f"--{f} {v}"
                   for f, v, argv_backed in pairs
                   if not argv_backed and not mentions(ctext, f, v)]
        # VALUED pairs decide, and switches do not. A criterion that states its
        # arm in flag form states its VALUES that way; one that describes the
        # arm in prose ("Both sides run 360 games at seeds 6100 through 6459")
        # states none, and its only hits are switch NAMES appearing as feature
        # names in the text - `--no-thinking`, `--adjudicator-steer`. Counting
        # those as agreement makes a prose criterion look like a graded one.
        stated = sum(1 for f, v, argv_backed in pairs
                     if v is not None and (argv_backed or mentions(ctext, f, v)))
        graded.append((stated, missing))
    stated, missing = max(graded, key=lambda g: (g[0], -len(g[1])))

    if not stated:
        return [f"{recipe.name}: {len(per_arm)} arm invocation(s), and "
                f"{criterion.name} states no flag VALUE of any of them - the "
                f"criterion describes its arm in prose, so there is nothing to "
                f"compare and this is NOT CHECKED. Read by hand: "
                + ", ".join(missing)]
    return [f"{recipe.name}: {lit} not found as literal text in "
            f"{criterion.name}" for lit in missing]


def main(argv: list[str]) -> int:
    if len(argv) < 2 or len(argv) % 2:
        print(__doc__)
        return 2
    problems = []
    for i in range(0, len(argv), 2):
        problems += check(Path(argv[i]), Path(argv[i + 1]))
    if problems:
        for p in problems:
            print(p)
        return 1
    print(f"agrees: {len(argv) // 2} recipe/criterion pair(s), "
          f"no disagreement found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
