@echo off
REM Voice Beat.exe'yi yeniden derler: dist\Voice Beat\Voice Beat.exe
REM PyInstaller cikti klasorunu bastan sildigi icin ayarlar ve soundboard listesi once yedeklenir.
cd /d "%~dp0"
set PYTHON=C:\Users\REPO\AppData\Local\Programs\Python\Python314\python.exe
set OUT=dist\Voice Beat
set BAK=build\user_backup

if not exist "%BAK%" mkdir "%BAK%"
if exist "%OUT%\voicebeat_settings.json" copy /Y "%OUT%\voicebeat_settings.json" "%BAK%\" >nul
if exist "%OUT%\soundboard_data.json"    copy /Y "%OUT%\soundboard_data.json" "%BAK%\" >nul
if exist "%OUT%\assets"                  xcopy /E /I /Y "%OUT%\assets" "%BAK%\assets" >nul

"%PYTHON%" -m PyInstaller --noconfirm --windowed --name "Voice Beat" --icon "%~dp0assets\brand\app_icon.ico" ^
  --collect-data qtawesome --collect-data soundcard --hidden-import comtypes --exclude-module tkinter ^
  --add-binary "%~dp0audio\native\rnnoise.dll;audio\native" ^
  --distpath dist --workpath build --specpath build main.py
if errorlevel 1 ( pause & exit /b 1 )

REM proje gorselleri + exe klasorunde senin ekledigin gorseller (onlar ustte kalir)
xcopy /E /I /Y assets "%OUT%\assets" >nul
if exist "%BAK%\assets" xcopy /E /I /Y "%BAK%\assets" "%OUT%\assets" >nul
xcopy /E /I /Y custom_voices "%OUT%\custom_voices" >nul
if exist "%BAK%\voicebeat_settings.json" copy /Y "%BAK%\voicebeat_settings.json" "%OUT%\" >nul
if exist "%BAK%\soundboard_data.json"    copy /Y "%BAK%\soundboard_data.json" "%OUT%\" >nul
echo.
echo Hazir: %OUT%\Voice Beat.exe
pause
