@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   SARTHI AI - Road Damage Intelligence Platform Launcher
echo ============================================================
echo.

REM 1. Check Python
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version') do set PY_VER=%%i
echo [OK] Found !PY_VER!

REM 2. Check Node.js
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH.
    echo Please install Node.js 18+ from https://nodejs.org/
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('node --version') do set NODE_VER=%%i
echo [OK] Found Node.js !NODE_VER!

REM Create .env from .env.example if missing
if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [INFO] Created .env from .env.example
    )
)

REM 3. Create virtual environment if necessary
if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating Python virtual environment in .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)
echo [OK] Virtual environment ready.

REM 4. Install backend requirements
echo [INFO] Checking and installing backend Python dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
".venv\Scripts\pip.exe" install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install backend dependencies. Check requirements.txt and network connection.
    pause
    exit /b 1
)
echo [OK] Backend dependencies installed.

REM 5. Install frontend dependencies
if not exist "frontend\node_modules" (
    echo [INFO] Installing frontend npm dependencies...
    pushd frontend
    call npm install
    if errorlevel 1 (
        popd
        echo [ERROR] Failed to install frontend dependencies.
        pause
        exit /b 1
    )
    popd
) else (
    echo [OK] Frontend node_modules already present.
)

REM 6. Check database services
echo [INFO] Checking database connectivity...
powershell -NoProfile -Command "$pg = Test-NetConnection -ComputerName localhost -Port 5432 -InformationLevel Quiet -WarningAction SilentlyContinue; if ($pg) { Write-Host '[OK] PostgreSQL is reachable on localhost:5432' } else { Write-Host '[WARN] PostgreSQL not detected on localhost:5432. Local SQLite fallback will be used unless PostgreSQL is started.' }"
powershell -NoProfile -Command "$mg = Test-NetConnection -ComputerName localhost -Port 27017 -InformationLevel Quiet -WarningAction SilentlyContinue; if ($mg) { Write-Host '[OK] MongoDB is reachable on localhost:27017' } else { Write-Host '[WARN] MongoDB not detected on localhost:27017. AI metadata will use local JSON fallback until MongoDB is started.' }"

REM Initialize database schema & seed demo users/data if needed
echo [INFO] Initializing database and seed data...
".venv\Scripts\python.exe" -m database.init_db
if errorlevel 1 (
    echo [WARN] Database initialization returned a warning; continuing startup...
)

REM 7. Start FastAPI Backend
echo [INFO] Starting FastAPI backend on port 8000...
start "SARTHI-AI-Backend" cmd /k "cd /d "%~dp0" && ".venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload"

REM Wait briefly for backend startup
timeout /t 3 /nobreak >nul

REM 8. Start React / Vite Frontend
echo [INFO] Starting React + Vite frontend on port 5173...
start "SARTHI-AI-Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev -- --host 0.0.0.0 --port 5173"

REM 9. Display Application URLs
echo.
echo ============================================================
echo   SARTHI AI is starting up!
echo ============================================================
echo   Frontend:  http://localhost:5173
echo   Backend:   http://localhost:8000
echo   Swagger:   http://localhost:8000/docs
echo ============================================================
echo   Run stop.bat to stop the backend and frontend servers.
echo.
endlocal

