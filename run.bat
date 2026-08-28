@echo off
cd /d "%~dp0"
set PYTHON=C:\Users\REPO\AppData\Local\Programs\Python\Python314\python.exe
"%PYTHON%" main.py
if errorlevel 1 pause
