@echo off
REM K-Electric AI Employee - Silver Tier
REM Start ALL Services Automatically (Backend + Dashboard + All Watchers)

echo ============================================================
echo K-Electric AI Employee - Silver Tier
echo Starting ALL services automatically...
echo ============================================================
echo.

REM Set UTF-8 encoding for Python
set PYTHONUTF8=1

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found!
    pause
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js not found!
    pause
    exit /b 1
)

echo ============================================================
echo Cleaning up existing processes...
echo ============================================================

REM Kill existing processes on port 8000
netstat -ano | findstr :8000 >nul 2>&1
if not errorlevel 1 (
    echo Killing process on port 8000...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
        taskkill /F /PID %%a >nul 2>&1
    )
    timeout /t 2 >nul
)

REM Kill existing processes on port 3000
netstat -ano | findstr :3000 >nul 2>&1
if not errorlevel 1 (
    echo Killing process on port 3000...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :3000') do (
        taskkill /F /PID %%a >nul 2>&1
    )
    timeout /t 2 >nul
)

echo.
echo ============================================================
echo Starting Services:
echo   [1/6] FastAPI Backend
echo   [2/6] Next.js Dashboard  
echo   [3/6] WhatsApp Watcher
echo   [4/6] Gmail Watcher
echo   [5/6] File Watcher
echo   [6/6] Email MCP Processor
echo ============================================================
echo.

echo [1/6] Starting FastAPI Backend...
start "Backend API" cmd /k "cd backend && echo. && echo ==================================== && echo Backend API Started && echo http://localhost:8000 && echo ==================================== && echo. && python api.py"
timeout /t 3 >nul

echo [2/6] Starting Next.js Dashboard...
start "Dashboard" cmd /k "cd frontend && echo. && echo ==================================== && echo Dashboard Started && echo http://localhost:3000 && echo Auto-refresh: Every 3 seconds && echo ==================================== && echo. && npm run dev"
timeout /t 3 >nul

echo [3/6] Starting WhatsApp Watcher...
start "WhatsApp Watcher" cmd /k "cd backend && echo. && echo ==================================== && echo WhatsApp Watcher Started && echo Monitoring WhatsApp Web... && echo Check Interval: 10 seconds && echo ==================================== && echo. && python whatsapp_watcher.py"
timeout /t 2 >nul

echo [4/6] Starting Gmail Watcher...
start "Gmail Watcher" cmd /k "cd backend && echo. && echo ==================================== && echo Gmail Watcher Started && echo Checking Gmail every 2 minutes... && echo Auto-acknowledgment: Enabled && echo ==================================== && echo. && python gmail_watcher.py"
timeout /t 2 >nul

echo [5/6] Starting File Watcher...
start "File Watcher" cmd /k "cd backend && echo. && echo ==================================== && echo File Watcher Started && echo Monitoring complaints_drop/... && echo Check Interval: 30 seconds && echo ==================================== && echo. && python complaint_watcher.py"
timeout /t 2 >nul

echo [6/6] Starting Email MCP Processor...
start "Email MCP" cmd /k "cd backend && echo. && echo ==================================== && echo Email MCP Started && echo Processing approval queue... && echo Check Interval: 5 minutes && echo ==================================== && echo. && python email_mcp.py process-queue"
timeout /t 2 >nul

echo [7/7] Starting Dashboard.md Updater...
start "Dashboard Updater" cmd /k "cd backend && echo. && echo ==================================== && echo Dashboard.md Updater Started && echo Auto-updating Dashboard.md... && echo Update Interval: 30 seconds && echo ==================================== && echo. && python dashboard_updater.py"
timeout /t 2 >nul

echo.
echo ============================================================
echo Waiting for services to initialize...
echo ============================================================
timeout /t 15 >nul

echo.
echo ============================================================
echo Opening Dashboard in Browser...
echo ============================================================
start http://localhost:3000

echo.
echo ============================================================
echo ✅ ALL SERVICES STARTED!
echo ============================================================
echo.
echo Running Services (7 Terminal Windows):
echo   1. Backend API           - http://localhost:8000
echo   2. Dashboard             - http://localhost:3000 (Auto-refresh 3s)
echo   3. WhatsApp Watcher      - Monitoring WhatsApp Web
echo   4. Gmail Watcher         - Checking Gmail every 2 min
echo   5. File Watcher          - Monitoring complaints_drop/
echo   6. Email MCP             - Processing approvals
echo   7. Dashboard.md Updater  - Auto-updating Dashboard.md (30s)
echo.
echo Dashboard: http://localhost:3000
echo.
echo Features:
echo   ✓ WhatsApp Integration
echo   ✓ Gmail Integration
echo   ✓ File Drop Integration
echo   ✓ Auto-Refresh Dashboard (3 seconds)
echo   ✓ AI Classification
echo   ✓ Auto-Response Drafts
echo.
echo ⚠️  DO NOT CLOSE THESE WINDOWS!
echo    These windows keep running services alive.
echo    To stop: Close all 6 terminal windows
echo ============================================================
echo.
echo Silver Tier - Fully Operational!
echo ============================================================
echo.
echo Press Ctrl+C to stop all services
pause
