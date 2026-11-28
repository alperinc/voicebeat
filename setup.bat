@echo off
echo ============================================
echo   Voicemonk - Kurulum
echo ============================================
echo.

set "PYTHON=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
echo [1/2] Python paketleri yukleniyor...
"%PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo HATA: pip komutu basarisiz.
    pause
    exit /b 1
)

echo.
echo [2/2] VB-Cable kontrol ediliyor...
echo.
echo  VB-Cable (ucretsiz sanal mikrofon surucusu) gereklidir.
echo  Discord/OBS sesi duymasi icin:
echo    1. https://vb-audio.com/Cable  adresine gidin
echo    2. VBCABLE_Driver_Pack45.zip indirin
echo    3. Yonetici olarak VBCABLE_Setup_x64.exe calistirin
echo    4. Bilgisayari yeniden baslatın
echo.
echo ============================================
echo   Kurulum tamamlandi!
echo   Calistirmak icin:  python main.py
echo   veya run.bat dosyasini cift tiklayin.
echo ============================================
pause
