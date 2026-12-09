@echo off
python scripts\run_all_tests.py %*
exit /b %ERRORLEVEL%
