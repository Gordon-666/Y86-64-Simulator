@echo off
setlocal
cd /d "%~dp0"
python -B demo.py
if errorlevel 1 goto finish
echo.
echo Press any key to show popq %%rsp or close to finish.
pause >nul
python -B demo.py test/poptest.yo --pc 0x16
:finish
pause
