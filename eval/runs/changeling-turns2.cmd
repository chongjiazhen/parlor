@echo off
setlocal
rem Changeling turn-taking on Qwen4 - ONE run per launch: the fixed control, or a
rem live arm read against it. Bound by docs\changeling-turns2-criterion.md; every
rem value below is a copy of that file's.
rem
rem Usage:  eval\runs\changeling-turns2.cmd fixed / simultaneous / random-active
rem
rem Two variables come from the box, and the recipe refuses without them:
rem   PARLOR_FRESH_SERVER    a command that restarts the criterion's server and
rem                          returns 0 once the model is loaded
rem   PARLOR_ENDPOINT_LOCAL  that server's own /v1, which nothing else may use

cd /d "%~dp0..\.."

set "OUTDIR=eval\records"
set "MODEL=Qwen4-35B-A3B-STQ-2.750bpw-12GB"
set "SEED=5000"
set "TAG="
if /i "%~1"=="fixed" (
  set "TURNS=fixed"
  set "TAG=cl-turns2-fixed"
)
if /i "%~1"=="simultaneous" (
  set "TURNS=simultaneous"
  set "TAG=cl-turns2-simul"
)
if /i "%~1"=="random-active" (
  set "TURNS=random-active"
  set "TAG=cl-turns2-randact"
)
if not defined TAG (
  echo usage: changeling-turns2.cmd fixed ^| simultaneous ^| random-active
  exit /b 2
)
set "LOG=%OUTDIR%\%TAG%.log"

if exist "%OUTDIR%\%TAG%.json" exit /b 1
if exist "%OUTDIR%\%TAG%.json.jsonl" exit /b 1
if exist "%OUTDIR%\%TAG%-probe.json" exit /b 1
if exist "%OUTDIR%\%TAG%-probe.json.jsonl" exit /b 1

if not defined PARLOR_FRESH_SERVER (
  echo [gate] PARLOR_FRESH_SERVER is unset - refusing.>>"%LOG%"
  exit /b 1
)
if not defined PARLOR_ENDPOINT_LOCAL (
  echo [gate] PARLOR_ENDPOINT_LOCAL is unset - refusing.>>"%LOG%"
  exit /b 1
)

if not "%TURNS%"=="fixed" (
  echo [gate] replaying the control through this checkout...>>"%LOG%"
  py -3 -m eval.replay_prompts "%OUTDIR%\cl-turns2-fixed.json" >>"%LOG%" 2>&1
  if errorlevel 1 (
    echo [gate] the control does not pair with this code - refusing.>>"%LOG%"
    exit /b 1
  )

  rem An alias is not a model: three of the control's own games, word for word.
  echo [gate] replaying three control games on a fresh server...>>"%LOG%"
  %PARLOR_FRESH_SERVER% >>"%LOG%" 2>&1
  if errorlevel 1 exit /b 1
  py -3 -m eval.run_changeling --games 3 --arm llm --backend local ^
    --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 ^
    --turns fixed --seed %SEED% --timeout 240 ^
    --out "%OUTDIR%\%TAG%-probe.json" >>"%LOG%" 2>&1
  if errorlevel 1 exit /b 1
  py -3 -m eval.same_play "%OUTDIR%\cl-turns2-fixed.json" "%OUTDIR%\%TAG%-probe.json" >>"%LOG%" 2>&1
  if errorlevel 1 (
    echo [gate] the served model does not play the control's games - refusing.>>"%LOG%"
    exit /b 1
  )
)

%PARLOR_FRESH_SERVER% >>"%LOG%" 2>&1
if errorlevel 1 (
  echo [gate] no fresh server - not launching.>>"%LOG%"
  exit /b 1
)
py -3 -m eval.run_changeling --games 400 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 ^
  --turns %TURNS% --seed %SEED% --timeout 240 ^
  --out "%OUTDIR%\%TAG%.json" >>"%LOG%" 2>&1
if errorlevel 1 exit /b 1

py -3 -m eval.round_agreement "%OUTDIR%\%TAG%.json" >>"%LOG%" 2>&1
rem The verdict exits 3 while an arm is unrun; that is not a failure here.
py -3 -m eval.turns_pair_verdict "%OUTDIR%" >>"%LOG%" 2>&1
>>"%LOG%" echo DONE rc=0 ^(wrapper^), verdict rc=%ERRORLEVEL%
exit /b 0
