@echo off
rem Canli tahmin gunlugu: Windows Gorev Zamanlayici bunu her is gunu 19:00'da calistirir
rem ("FinansPaneli - Tahmin gunlugu"). Cikti data\journal\calisma.log dosyasina eklenir.
chcp 65001 >nul
cd /d "%~dp0.."
if not exist data\journal mkdir data\journal
set PYTHONIOENCODING=utf-8
echo ==== %date% %time% >> data\journal\calisma.log
"%USERPROFILE%\.local\bin\uv.exe" run python -W ignore scripts\journal_update.py >> data\journal\calisma.log 2>&1
echo cikis kodu %errorlevel% >> data\journal\calisma.log
