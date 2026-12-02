@echo off
rem Double-click to start AlgoRhythm and open it in your browser.
title AlgoRhythm
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
if errorlevel 1 pause
