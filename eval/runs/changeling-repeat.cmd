@echo off
setlocal
rem Do seats repeat each other? ONE run per launch: the fixed control, then
rem simultaneous read against it, both with over-long speeches sent back. Bound by
rem docs\changeling-repeat-criterion.md; every value below is a copy of that file's.
rem
rem Usage:  eval\runs\changeling-repeat.cmd fixed / simultaneous
rem
rem Two variables come from the box, and the recipe refuses without them:
rem   PARLOR_FRESH_SERVER    a command that restarts the criterion's server and
rem                          returns 0 once the model is loaded
rem   PARLOR_ENDPOINT_LOCAL  that server's own /v1, which nothing else may use

cd /d "%~dp0..\.."

set "OUTDIR=eval\records"
set "MODEL=Qwen4-35B-A3B-STQ-2.750bpw-12GB"
set "SEED=30000"
set "TAG="
if /i "%~1"=="fixed" (
  set "TURNS=fixed"
  set "TAG=cl-repeat-fixed"
)
if /i "%~1"=="simultaneous" (
  set "TURNS=simultaneous"
  set "TAG=cl-repeat-simul"
)
if not defined TAG (
  echo usage: changeling-repeat.cmd fixed ^| simultaneous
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
  py -3 -m eval.replay_prompts "%OUTDIR%\cl-repeat-fixed.json" >>"%LOG%" 2>&1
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
    --turns fixed --seed %SEED% --overlong resend --timeout 240 ^
    --out "%OUTDIR%\%TAG%-probe.json" >>"%LOG%" 2>&1
  if errorlevel 1 exit /b 1
  py -3 -m eval.same_play "%OUTDIR%\cl-repeat-fixed.json" "%OUTDIR%\%TAG%-probe.json" >>"%LOG%" 2>&1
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
py -3 -m eval.run_changeling --games 300 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 ^
  --turns %TURNS% --seed %SEED% --overlong resend --timeout 240 ^
  --out "%OUTDIR%\%TAG%.json" >>"%LOG%" 2>&1
if errorlevel 1 exit /b 1

rem The verdict exits 3 until both runs and the labels exist; not a failure here.
py -3 -m eval.repeat_verdict "%OUTDIR%" >>"%LOG%" 2>&1
>>"%LOG%" echo DONE rc=0 ^(wrapper^), verdict rc=%ERRORLEVEL%
exit /b 0
