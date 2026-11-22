@echo off
rem Finans Paneli baslatici. Cift tiklayin; bu pencere acik kaldikca site acik kalir.
rem Dosya bilerek ASCII ve CRLF: cmd.exe Turkce karakter ve LF satir sonunda hata verebilir.
setlocal
title Finans Paneli - bu pencereyi kapatmayin
set "URL=http://localhost:8501"

cd /d "%~dp0"
if not exist "app.py" goto no_app

rem Zaten aciksa ikinci sunucu baslatma, yalnizca sayfayi ac.
"%SystemRoot%\System32\curl.exe" -s -f -m 2 "http://127.0.0.1:8501/_stcore/health" >nul 2>&1
if not errorlevel 1 goto already_open

rem Explorer'dan acilista PATH eksik olabilir: once uv'nin standart kurulum yolu.
set "UV=%USERPROFILE%\.local\bin\uv.exe"
if exist "%UV%" goto start_panel
set "UV=uv"
where uv >nul 2>&1
if errorlevel 1 goto no_uv

:start_panel
echo.
echo   FINANS PANELI baslatiliyor...
echo.
echo   Tarayici kendiliginden acilacak. Acilmazsa: %URL%
echo   BU PENCEREYI KAPATMAYIN. Kapatirsaniz site de kapanir.
echo.
"%UV%" run streamlit run app.py --server.port 8501 --server.headless false --server.showEmailPrompt false
echo.
echo   Panel durdu. Yukarida hata varsa bu pencerenin goruntusunu paylasin.
pause
exit /b 1

:already_open
echo   Panel zaten acik. Sayfa aciliyor: %URL%
start "" "%URL%"
exit /b 0

:no_app
echo   HATA: app.py bulunamadi. Bu dosya proje klasorunun icinde durmali.
echo   Masaustune koymak icin dosyayi tasimayin, kisayol olusturun.
pause
exit /b 1

:no_uv
echo   HATA: uv bulunamadi. Kurulum: https://docs.astral.sh/uv/
pause
exit /b 1
