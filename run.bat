@echo off
title Nigeria Airlines Flight Scraper
color 0A
cls

echo ===================================================
echo    NIGERIA AIRLINES FLIGHT SCRAPER - ALL 12
echo ===================================================
echo.
echo  Air Peace         Arik Air         Aero
echo  Max Air           United Nigeria   Rano
echo  Overland          ValueJet         Green Africa
echo  XeJet             Ibom Air         NG Eagle
echo.
echo ===================================================
echo.

:menu
echo Choose an option:
echo.
echo [1] Test Air Peace
echo [2] Test Ibom Air
echo [3] Test ALL Airlines (one by one)
echo [4] Start API Server
echo [5] List all airlines
echo [6] Clean temp files
echo [7] Install dependencies
echo [8] Exit
echo.
set /p choice="Enter choice (1-8): "

if "%choice%"=="1" goto test_airpeace
if "%choice%"=="2" goto test_ibom
if "%choice%"=="3" goto test_all
if "%choice%"=="4" goto start_api
if "%choice%"=="5" goto list_airlines
if "%choice%"=="6" goto clean
if "%choice%"=="7" goto install
if "%choice%"=="8" goto exit
echo Invalid choice
timeout /t 2 >nul
cls
goto menu

:test_airpeace
cls
echo ===================================================
echo TESTING AIR PEACE
echo ===================================================
echo.
python test_airline.py air_peace
echo.
pause
cls
goto menu

:test_ibom
cls
echo ===================================================
echo TESTING IBOM AIR
echo ===================================================
echo.
python test_airline.py ibom
echo.
pause
cls
goto menu

:test_all
cls
echo ===================================================
echo TESTING ALL 12 AIRLINES
echo ===================================================
echo.
echo This will test each airline one by one.
echo Close the browser after each test.
echo.
pause
cls

for %%a in (air_peace arik aero max_air united_nigeria rano overland valuejet greenafrica xejet ibom ngeagle) do (
    cls
    echo ===================================================
    echo TESTING %%a
    echo ===================================================
    echo.
    python test_airline.py %%a
    echo.
    echo Press any key to test next airline...
    pause >nul
)
cls
goto menu

:start_api
cls
echo ===================================================
echo STARTING API SERVER
echo ===================================================
echo.
echo API will be available at: http://127.0.0.1:5000
echo Press Ctrl+C to stop the server
echo.
python api.py
pause
cls
goto menu

:list_airlines
cls
echo ===================================================
echo AVAILABLE AIRLINES
echo ===================================================
echo.
python -c "from airline_scrapers import AIRLINE_CONFIGS; [print(f' {k}: {v["name"]}') for k,v in AIRLINE_CONFIGS.items()]"
echo.
pause
cls
goto menu

:clean
cls
echo ===================================================
echo CLEANING TEMPORARY FILES
echo ===================================================
echo.

echo Removing __pycache__ folders...
for /d /r . %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d" 2>nul
echo  __pycache__ removed

echo Removing .pyc files...
del /s /q *.pyc 2>nul
echo  .pyc files removed

echo Removing Chrome profiles...
if exist "%userprofile%\chrome_profile_flight" (
    rd /s /q "%userprofile%\chrome_profile_flight" 2>nul
    echo  Chrome profile removed
)

echo Removing log files...
del /s /q *.log 2>nul
del /s /q debug_*.png 2>nul
del /s /q debug_*.html 2>nul
echo  Log files removed

echo.
echo  Cleanup complete!
echo.
pause
cls
goto menu

:install
cls
echo ===================================================
echo INSTALLING DEPENDENCIES
echo ===================================================
echo.
pip install -r requirements.txt
echo.
echo  Dependencies installed
echo.
pause
cls
goto menu

:exit
cls
echo ===================================================
echo THANK YOU FOR USING NIGERIA AIRLINES SCRAPER
echo ===================================================
echo.
timeout /t 2 >nul
exit