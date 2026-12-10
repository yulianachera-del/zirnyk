@echo off
chcp 65001 >nul
title Натальна карта
cd /d "%~dp0"
if not exist "%USERPROFILE%\natal-venv\Scripts\python.exe" echo Не знайдено бібліотеки застосунку. Попросіть Claude встановити їх знову. & pause & exit /b 1
echo Запускаю застосунок. Через кілька секунд відкриється браузер.
echo Щоб зупинити застосунок, просто закрийте це вікно.
start "" /min cmd /c "timeout /t 5 >nul & start http://localhost:8501"
"%USERPROFILE%\natal-venv\Scripts\python.exe" -m streamlit run app.py --server.headless true --server.port 8501 --browser.gatherUsageStats false
pause
