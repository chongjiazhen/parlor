@echo off
setlocal
rem Changeling post-merge two-round CONTROL - --arm llm on folk under the merged
rem night rules, the record every later changeling successor criterion names.
rem Bound by docs\changeling-base2-control-criterion.md; every value below is a
rem copy of that file's. One CPU random control, then the one live arm.
rem
rem Usage:  eval\runs\changeling-base2.cmd
rem No predecessor gate: the merge list is empty and nothing holds the card
rem (queue.local.md 2026-09-10). The burst probe is the one liveness check.

cd /d "%~dp0..\.."

set "OUTDIR=eval\records"
set "MODEL=qwen36-35b-a3b-iq3"
set "SEED=5000"
set "LOG=%OUTDIR%\cl-base2.log"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"

if exist "%OUTDIR%\cl-base2.json" (
  echo [gate] cl-base2.json already exists - a control is recorded once, refusing.>>"%LOG%"
  exit /b 1
)

echo [gate] burst-probing local/%MODEL%...>>"%LOG%"
py -3 -m eval.probe_tier --backend local --model "%MODEL%" --require-served "%MODEL%" -n 3 --timeout 120 >>"%LOG%" 2>&1
if %ERRORLEVEL% NEQ 0 (
  echo [gate] probe did not pass ^(rc=%ERRORLEVEL%^) - not launching.>>"%LOG%"
  exit /b 1
)

if not exist "%OUTDIR%\cl-base2-random.json" (
  echo [control] --arm random --rounds 2, 1000 games>>"%LOG%"
  py -3 -m eval.run_changeling --games 1000 --arm random --seats 5 --theme folk ^
    --rounds 2 --seed %SEED% --out "%OUTDIR%\cl-base2-random.json" >>"%LOG%" 2>&1
)

py -3 -m eval.run_changeling --games 200 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 --seed %SEED% --timeout 240 ^
  --out "%OUTDIR%\cl-base2.json" >>"%LOG%" 2>&1
echo DONE rc=%ERRORLEVEL% ^(wrapper^)>>"%LOG%"
