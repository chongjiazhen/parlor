@echo off
setlocal
rem Changeling turn-taking on the merged rules - ONE live arm per launch, read
rem against cl-base2. Bound by docs\changeling-turns2-criterion.md; every value
rem below is a copy of that file's.
rem
rem Usage:  eval\runs\changeling-turns2.cmd simultaneous
rem         eval\runs\changeling-turns2.cmd random-active
rem
rem Run simultaneous first. Neither arm waits on the other's result.

cd /d "%~dp0..\.."

set "OUTDIR=eval\records"
set "MODEL=qwen36-35b-a3b-iq3"
set "SEED=5000"
set "TAG="
if /i "%~1"=="simultaneous" (
  set "TURNS=simultaneous"
  set "TAG=cl-turns2-simul"
)
if /i "%~1"=="random-active" (
  set "TURNS=random-active"
  set "TAG=cl-turns2-randact"
)
if not defined TAG (
  echo usage: changeling-turns2.cmd simultaneous ^| random-active
  exit /b 2
)
set "LOG=%OUTDIR%\%TAG%.log"

if exist "%OUTDIR%\%TAG%.json" exit /b 1
if exist "%OUTDIR%\%TAG%.json.jsonl" exit /b 1
if exist "%OUTDIR%\%TAG%-probe.json" exit /b 1
if exist "%OUTDIR%\%TAG%-probe.json.jsonl" exit /b 1

echo [gate] replaying cl-base2 through this checkout...>>"%LOG%"
py -3 -m eval.replay_prompts "%OUTDIR%\cl-base2.json" >>"%LOG%" 2>&1
if errorlevel 1 (
  echo [gate] cl-base2 does not pair with this code - refusing.>>"%LOG%"
  exit /b 1
)

echo [gate] burst-probing local/%MODEL%...>>"%LOG%"
py -3 -m eval.probe_tier --backend local --model "%MODEL%" --require-served "%MODEL%" -n 3 --timeout 120 >>"%LOG%" 2>&1
if errorlevel 1 (
  echo [gate] probe did not pass - not launching.>>"%LOG%"
  exit /b 1
)

rem An alias is not a model: three of the control's own games, byte for byte.
echo [gate] replaying three cl-base2 games on the served model...>>"%LOG%"
py -3 -m eval.run_changeling --games 3 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 ^
  --turns fixed --seed %SEED% --timeout 240 ^
  --out "%OUTDIR%\%TAG%-probe.json" >>"%LOG%" 2>&1
if errorlevel 1 exit /b 1
py -3 -m eval.same_play "%OUTDIR%\cl-base2.json" "%OUTDIR%\%TAG%-probe.json" >>"%LOG%" 2>&1
if errorlevel 1 (
  echo [gate] the served model does not play the control's games - refusing.>>"%LOG%"
  exit /b 1
)

py -3 -m eval.run_changeling --games 200 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 ^
  --turns %TURNS% --seed %SEED% --timeout 240 ^
  --out "%OUTDIR%\%TAG%.json" >>"%LOG%" 2>&1
if errorlevel 1 exit /b 1

py -3 -m eval.round_agreement "%OUTDIR%\cl-base2.json" "%OUTDIR%\%TAG%.json" >>"%LOG%" 2>&1
rem The verdict exits 3 while the other arm is unrun; that is not a failure here.
py -3 -m eval.turns_pair_verdict "%OUTDIR%" >>"%LOG%" 2>&1
>>"%LOG%" echo DONE rc=0 ^(wrapper^), verdict rc=%ERRORLEVEL%
exit /b 0
