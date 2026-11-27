@echo off
chcp 65001 >nul
title Snaply Studio
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%~dp0main.py"
) else (
    python "%~dp0main.py"
)
if %errorlevel% neq 0 pause
