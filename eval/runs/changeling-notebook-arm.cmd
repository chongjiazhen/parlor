@echo off
setlocal
rem Changeling notebook pair - the ONE new arm, --arm llm --notebook on folk.
rem Bound by docs\changeling-notebook-criterion.md; pairs against S22's
rem cl-rounds2.json, which must already exist. Every value is a copy of the
rem criterion's.
rem
rem Usage:  eval\runs\changeling-notebook-arm.cmd <predecessor-log>
rem The predecessor log is whatever run holds the card ahead of this one; the arm
rem refuses until that log carries a PARLOR ... DONE marker. Hand it to
rem eval\runs\chain-tail.cmd rather than launching early - a chained recipe
rem refuses, it does not queue.

cd /d "%~dp0..\.."

set "OUTDIR=eval\records"
set "MODEL=qwen36-35b-a3b-iq3"
set "SEED=5000"
set "LOG=%OUTDIR%\cl-notebook.log"
set "AFTER=%~1"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"

if "%AFTER%"=="" (
  echo [gate] no predecessor log given - refusing. Usage: changeling-notebook-arm.cmd ^<log^>>>"%LOG%"
  exit /b 1
)

rem The record this arm pairs against must be down, and the card must be free.
findstr /c:"PARLOR DONE rc=0 games=200/200" "%OUTDIR%\cl-rounds2.log" >nul 2>&1
if errorlevel 1 (
  echo [gate] cl-rounds2.log carries no PARLOR DONE rc=0 games=200/200 - nothing to pair against, refusing.>>"%LOG%"
  exit /b 1
)
findstr /r /c:"PARLOR .*DONE" "%AFTER%" >nul 2>&1
if errorlevel 1 (
  echo [gate] %AFTER% carries no PARLOR DONE marker - the card is busy, refusing.>>"%LOG%"
  exit /b 1
)
if exist "%OUTDIR%\cl-notebook.json" exit /b 1

echo [gate] burst-probing local/%MODEL%...>>"%LOG%"
py -3 -m eval.probe_tier --backend local --model "%MODEL%" --require-served "%MODEL%" -n 3 --timeout 120 >>"%LOG%" 2>&1
if %ERRORLEVEL% NEQ 0 (
  echo [gate] probe did not pass ^(rc=%ERRORLEVEL%^) - not launching.>>"%LOG%"
  exit /b 1
)

py -3 -m eval.run_changeling --games 200 --arm llm --backend local ^
  --model "%MODEL%" --no-thinking --seats 5 --theme folk --rounds 2 --seed %SEED% --timeout 240 ^
  --notebook --out "%OUTDIR%\cl-notebook.json" >>"%LOG%" 2>&1
echo DONE rc=%ERRORLEVEL% ^(wrapper^)>>"%LOG%"
