@echo off
setlocal
rem Changeling gate #2 on deck B - the ONE new arm, --arm llm-village on
rem SETUP_7_KIN. Bound by docs\changeling-kin-gate2-criterion.md; pairs against
rem kin1.json, which must already exist. Every value is a copy of the
rem criterion's, and NO --theme: kin1 carries theme null.

cd /d "%~dp0..\.."

set "OUTDIR=eval\records"
set "MODEL=qwen36-35b-a3b-iq3"
set "SEED=14000"
set "LOG=%OUTDIR%\kin-gate2-village.log"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"

rem The record this arm pairs against must be down, and the card must be free.
findstr /c:"PARLOR DONE rc=0 games=200/200" "%OUTDIR%\kin1.log" >nul 2>&1
if errorlevel 1 (
  echo [gate] kin1.log carries no PARLOR DONE rc=0 games=200/200 - nothing to pair against, refusing.>>"%LOG%"
  exit /b 1
)
if exist "%OUTDIR%\kin-gate2-village.json" exit /b 1

echo [gate] burst-probing local/%MODEL%...>>"%LOG%"
py -3 -m eval.probe_tier --backend local --model "%MODEL%" --require-served "%MODEL%" -n 3 --timeout 120 >>"%LOG%" 2>&1
if %ERRORLEVEL% NEQ 0 (
  echo [gate] probe did not pass ^(rc=%ERRORLEVEL%^) - not launching.>>"%LOG%"
  exit /b 1
)

py -3 -m eval.run_changeling --games 200 --arm llm-village --backend local ^
  --model "%MODEL%" --no-thinking --seats 7 --rounds 2 --seed %SEED% ^
  --temperature 0.8 --max-tokens 1536 --timeout 240 ^
  --out "%OUTDIR%\kin-gate2-village.json" >>"%LOG%" 2>&1
echo DONE rc=%ERRORLEVEL% ^(wrapper^)>>"%LOG%"
