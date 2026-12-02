@echo off
rem Double-click to start the Algorithm Selection Expert System and open it in your browser.
title Algorithm Selection Expert System
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
if errorlevel 1 pause
