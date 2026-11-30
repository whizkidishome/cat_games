@echo off
rem created 28th november 26. runs cat_ball.py from this folder. reason: one double-click to start the cat toy.
cd /d "%~dp0"
python cat_ball.py
if errorlevel 1 pause
