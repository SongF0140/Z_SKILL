@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto python_ok
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 goto missing
py -3 -X utf8 install.py --setup %*
if errorlevel 1 goto done
py -3 -X utf8 tools/check_connectors.py
goto done
:python_ok
python -X utf8 install.py --setup %*
if errorlevel 1 goto done
python -X utf8 tools/check_connectors.py
goto done
:missing
echo Python 3.10+ required. https://www.python.org/downloads/
popd
pause
exit /b 2
:done
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" echo Setup failed. See details above.
if not defined Z_SKILL_NO_PAUSE pause
exit /b %rc%
