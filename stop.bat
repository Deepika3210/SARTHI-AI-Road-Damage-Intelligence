@echo off
echo ============================================================
echo   Stopping SARTHI AI Services...
echo ============================================================

REM Stop backend and frontend launched by start.bat via window title
taskkill /FI "WINDOWTITLE eq SARTHI-AI-Backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq SARTHI-AI-Frontend*" /T /F >nul 2>&1

REM Also free ports 8000 and 5173 if lingering processes remain
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    taskkill /PID %%a /T /F >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173 " ^| findstr "LISTENING"') do (
    taskkill /PID %%a /T /F >nul 2>&1
)

echo [OK] SARTHI AI Backend (8000) and Frontend (5173) stopped.
pause

