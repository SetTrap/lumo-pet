@echo off
REM LumoPet hook bridge: set_mood.cmd <mood>
REM Logs every firing to mood_debug.log, resolves mood pools randomly.
setlocal enabledelayedexpansion
rem Quote the argument so cmd metacharacters (& | > <) cannot be interpreted.
>> "%~dp0mood_debug.log" echo [%date% %time%] "%~1"

set "raw=%~1"
set "mood=%raw%"

if /i "%raw%"=="perk"      set "POOL=perk proton coffee rocket happy"
if /i "%raw%"=="think"     set "POOL=think think mind-blown schrodinger-in-box"
if /i "%raw%"=="write"     set "POOL=write write write sweep"
if /i "%raw%"=="cowboy"    set "POOL=cowboy"
if /i "%raw%"=="search"    set "POOL=search search browse-folders"
if /i "%raw%"=="celebrate" set "POOL=celebrate slay slay chefs-kiss thank-you cowboy party proton love halo nine-lives"
if /i "%raw%"=="sleepy"    set "POOL=sleepy sit"

if defined POOL (
  set /a COUNT=0
  for %%w in (!POOL!) do set /a COUNT+=1
  set /a IDX=%random% %% COUNT
  set /a N=0
  for %%w in (!POOL!) do (
    if !N! EQU !IDX! set "mood=%%w"
    set /a N+=1
  )
)

rem Only write a mood name that came from a known pool; otherwise ignore.
if defined POOL echo !mood!> "%~dp0mood.txt"
endlocal
