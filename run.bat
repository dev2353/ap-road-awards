@echo off
rem Run the pipeline, then the tests
cd /d "%~dp0"
python -m pipeline %* && python -m pytest -q && node tests\smoke_test.js %*
