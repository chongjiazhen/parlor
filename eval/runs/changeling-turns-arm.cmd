@echo off
setlocal
rem Changeling turn-taking - the TWO live arms, --turns random-active and
rem --turns simultaneous, both on folk, both read against S22's cl-rounds2.
rem Bound by docs\changeling-turns-criterion.md; cl-rounds2 must already be down.
rem Every value here is a copy of the criterion's.
rem
rem Usage:  eval\runs\changeling-turns-arm.cmd [after-log]
rem
rem The optional argument is a log that must already carry a PARLOR done marker
rem (PARLOR DONE or PARLOR PAIR DONE) before anything launches - the card is one
rem GPU and this chain queues behind whatever is on it. Passed and unmarked, it
rem refuses; launching early costs nothing and does nothing.
rem
rem The two arms run SERIALLY and each is judged on its own PARLOR DONE marker:
rem arm 3 does not launch until arm 2's own log carries
rem `PARLOR DONE rc=0 games=200/200`. Judging arm 3's gate on a shared log, or on
rem an exit code, would let a half-finished arm 2 open the card to arm 3 and
rem leave two partial records nobody can pair.
rem
rem The criterion's hard ordering condition is NOT enforceable here and is stated
rem instead: both pairs must run BEFORE the changeling source-rules merge, or the
rem read is void. A merged-rules live arm against a pre-merge control is two
rem variables.

cd /d "%~dp0..\.."

set "OUTDIR=eval\records"
set "MODEL=qwen36-35b-a3b-iq3"
set "SEED=5000"
set "ARM2=%OUTDIR%\cl-turns-random.json"
set "CTRL2=%OUTDIR%\cl-turns-random-random.json"
set "LOG2=%OUTDIR%\cl-turns-random.log"
set "ARM3=%OUTDIR%\cl-turns-simul.json"
set "CTRL3=%OUTDIR%\cl-turns-simul-random.json"
set "LOG3=%OUTDIR%\cl-turns-simul.log"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"

if not "%~1"=="" (
  findstr /c:"PARLOR DONE" /c:"PARLOR PAIR DONE" "%~1" >nul 2>&1
  if errorlevel 1 (
    echo [gate] %~1 carries no PARLOR done marker - the card is presumed busy, REFUSING.>>"%LOG2%"
    exit /b 2
  )
)

rem The record both arms pair against must be down and complete.
findstr /c:"PARLOR DONE rc=0 games=200/200" "%OUTDIR%\cl-rounds2.log" >nul 2>&1
if errorlevel 1 (
  echo [gate] cl-rounds2.log carries no PARLOR DONE rc=0 games=200/200 - nothing to pair against, refusing.>>"%LOG2%"
  exit /b 1
)

if exist "%ARM2%" exit /b 1
if exist "%ARM2%.jsonl" exit /b 1

echo [gate] burst-probing local/%MODEL%...>>"%LOG2%"
py -3 -m eval.probe_tier --backend local --model "%MODEL%" --require-served "%MODEL%" -n 3 --timeout 120 >>"%LOG2%" 2>&1
if %ERRORLEVEL% NEQ 0 (
  echo [gate] probe did not pass ^(rc=%ERRORLEVEL%^) - not launching.>>"%LOG2%"
  exit /b 1
)

rem ---- arm 2: random-active ------------------------------------------------
rem The CPU control for this arm. Cheap, and the criterion reads gate #3 per arm
rem against the run's own random arm rather than against another arm's.
py -3 -m eval.run_changeling --games 1000 --arm random --seats 5 --theme folk ^
  --rounds 2 --seed %SEED% --turns random-active ^
  --out "%CTRL2%" >>"%LOG2%" 2>&1
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%

py -3 -m eval.run_changeling --games 200 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 ^
  --turns random-active --seed %SEED% --timeout 240 ^
  --out "%ARM2%" >>"%LOG2%" 2>&1
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%

rem ---- arm 3: simultaneous -------------------------------------------------
rem Judged on arm 2's OWN marker, not on the exit code above: a run killed after
rem its last game still exits 0 on some paths, and the marker is written only by
rem a run that finished the games it was asked for.
findstr /c:"PARLOR DONE rc=0 games=200/200" "%LOG2%" >nul 2>&1
if errorlevel 1 (
  echo [gate] cl-turns-random.log carries no PARLOR DONE rc=0 games=200/200 - arm 2 did not finish, refusing arm 3.>>"%LOG3%"
  exit /b 1
)

if exist "%ARM3%" exit /b 1
if exist "%ARM3%.jsonl" exit /b 1

py -3 -m eval.run_changeling --games 1000 --arm random --seats 5 --theme folk ^
  --rounds 2 --seed %SEED% --turns simultaneous ^
  --out "%CTRL3%" >>"%LOG3%" 2>&1
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%

py -3 -m eval.run_changeling --games 200 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 ^
  --turns simultaneous --seed %SEED% --timeout 240 ^
  --out "%ARM3%" >>"%LOG3%" 2>&1
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%

rem One verdict over both pairs, each against the fixed control.
py -3 -m eval.turns_pair_verdict "%OUTDIR%" >>"%LOG3%" 2>&1
set "RC=%ERRORLEVEL%"
echo DONE rc=%RC% ^(wrapper^)>>"%LOG3%"
exit /b %RC%
