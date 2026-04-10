@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process pythonw -ArgumentList 'main.py --tray' -Verb RunAs -WorkingDirectory '%CD%'"
