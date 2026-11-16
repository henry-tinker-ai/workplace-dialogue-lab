@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
    py -3 scripts\install_release.py %*
    goto done
)
where python >nul 2>&1
if not errorlevel 1 (
    python scripts\install_release.py %*
    goto done
)
echo Install Python 3.9 or later and try again.
exit /b 1
:done
set result=%errorlevel%
pause
exit /b %result%
