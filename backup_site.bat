@echo off
chcp 65001 >nul
title Life Game - Backup do site
cd /d "%~dp0backend"
".venv\Scripts\python.exe" dados.py backup --site
echo.
pause
