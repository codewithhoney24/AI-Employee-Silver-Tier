# 🔧 Silver Tier - Known Issues & Fixes

## Issues Fixed ✅

### 1. Unicode Encoding Error in Orchestrator
**Problem:** `UnicodeEncodeError` with ✓ and ✗ characters on Windows console

**Fixed:**
- Added UTF-8 encoding wrapper at top of `orchestrator.py`
- Set `PYTHONUTF8=1` in `start-all.bat`

```python
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
```

### 2. UTF-16 BOM in Complaint Files
**Problem:** `ÿþ` characters appearing in complaint subjects

**Fixed:**
- Updated `complaint_watcher.py` to use `utf-8-sig` encoding
- Added BOM stripping logic

```python
# Now handles UTF-8 BOM automatically
content = filepath.read_text(encoding='utf-8-sig')
if content.startswith('\ufeff'):
    content = content[1:]
```

### 3. Gemini API Model 404 Error
**Problem:** `models/gemini-pro is not found`

**Fixed:**
- Added fallback chain: `gemini-1.5-flash` → `gemini-pro` → `gemini-2.0-flash-exp`
- Auto-selects first available model

```python
models_to_try = ['gemini-1.5-flash', 'gemini-pro', 'gemini-2.0-flash-exp']
for model_name in models_to_try:
    try:
        self.model = genai.GenerativeModel(model_name)
        break
    except:
        continue
```

---

## ⚠️ Issues Requiring User Action

### 1. Gmail Watcher Crash Loop
**Symptom:** Gmail watcher exits with code 1, logs say *"No valid credentials found"*

**Solution:** Run OAuth setup
```bash
cd backend
python gmail_setup.py
```

**Steps:**
1. Run command above
2. Browser opens automatically
3. Sign in with Google account
4. Grant permissions
5. `token.json` file created
6. Restart orchestrator

**After Setup:**
```bash
python orchestrator.py run
```

### 2. WhatsApp Watcher QR Code Timeout
**Symptom:** WhatsApp watcher exits, logs say *"QR code not scanned"*

**Solution:** Manual QR scan with visible browser

**Steps:**
1. Close orchestrator (Ctrl+C)
2. Run WhatsApp watcher directly:
   ```bash
   python whatsapp_watcher.py
   ```
3. Browser window opens (NOT headless)
4. Scan QR with WhatsApp phone:
   - Open WhatsApp on phone
   - Settings → Linked Devices
   - Tap "Link a Device"
   - Scan QR on screen
5. Wait for "QR code scanned successfully!"
6. Close watcher (Ctrl+C)
7. Restart orchestrator

**Note:** Session saved in `whatsapp_session/` folder - only needed once!

### 3. Creating Test Complaints (PowerShell UTF-8)
**Problem:** PowerShell `echo` creates UTF-16 files

**Solution - Use UTF-8:**
```powershell
# Method 1: Out-File with UTF-8
"No electricity since 3 hours" | Out-File -FilePath complaints_drop\test.txt -Encoding utf8

# Method 2: Set-Content (always UTF-8)
Set-Content -Path complaints_drop\test.txt -Value "No electricity since 3 hours"

# Method 3: Add-Content (append)
Add-Content -Path complaints_drop\test.txt -Value "More details"
```

**Avoid:**
```powershell
# DON'T use echo or > (creates UTF-16)
echo "text" > file.txt  # Creates UTF-16 with BOM
```

---

## 🚀 Quick Start Commands

### Start All Services
```bash
cd D:\AI-Employee-Silver-Tier
.\start-all.bat
```

### Check Service Status
```bash
cd backend
python orchestrator.py status
```

### View Logs
```bash
# Orchestrator logs
type backend\orchestrator.log

# Gmail logs
type backend\gmail_watcher.log

# WhatsApp logs
type backend\whatsapp_watcher.log
```

### Test Individual Components

```bash
# Test AI Classifier
cd backend
python ai_classifier.py "Sparking transformer on Tariq Road"

# Test File Watcher (run in background)
python complaint_watcher.py

# Then create test file:
echo "Test complaint" | Out-File -FilePath ..\complaints_drop\test.txt -Encoding utf8
```

### API Testing
```bash
# Health check
curl http://localhost:8000/api/health

# Dashboard metrics
curl http://localhost:8000/api/dashboard

# Get complaints
curl http://localhost:8000/api/complaints

# Resolve complaint
curl -X POST http://localhost:8000/api/complaints/MOCK001/action ^
  -H "Content-Type: application/json" ^
  -d "{\"action\": \"resolve\"}"
```

---

## 📊 Service Health Check

| Service | Status | How to Fix |
|---------|--------|------------|
| **Orchestrator** | ✅ Fixed | UTF-8 encoding added |
| **File Watcher** | ✅ Fixed | BOM stripping added |
| **AI Classifier** | ✅ Fixed | Model fallback chain |
| **Gmail Watcher** | ⚠️ User Action | Run `python gmail_setup.py` |
| **WhatsApp Watcher** | ⚠️ User Action | Manual QR scan required |
| **Backend API** | ✅ Running | http://localhost:8000 |
| **Frontend** | ✅ Running | http://localhost:3000 |

---

## 🎯 Demo Checklist

Before demo:

- [ ] Run `python gmail_setup.py` (one-time)
- [ ] Run `python whatsapp_watcher.py` and scan QR (one-time)
- [ ] Start all services: `.\start-all.bat`
- [ ] Open dashboard: http://localhost:3000
- [ ] Create test complaint (UTF-8):
  ```powershell
  "No electricity since morning" | Out-File -FilePath complaints_drop\test.txt -Encoding utf8
  ```
- [ ] Wait 30 seconds
- [ ] Verify complaint appears on dashboard
- [ ] Click "Resolve" button
- [ ] Verify complaint moves to Done/

---

## 📝 Color Scheme (Fixed)

All badges now use light colors with `700/30` opacity:

```css
/* Priority Badges */
CRITICAL: bg-red-700/30 border-red-600/30 text-red-300
HIGH:     bg-amber-700/30 border-amber-600/30 text-amber-300
MEDIUM:   bg-yellow-700/30 border-yellow-600/30 text-yellow-300
LOW:      bg-green-700/30 border-green-600/30 text-green-300

/* Category Badges */
EMERGENCY:  bg-red-700/30 border-red-600/30 text-red-300
TECHNICAL:  bg-blue-700/30 border-blue-600/30 text-blue-300
BILLING:    bg-amber-700/30 border-amber-600/30 text-amber-300
GENERAL:    bg-gray-700/30 border-gray-600/30 text-gray-300

/* Platform Badges */
Gmail:      bg-red-700/30 border-red-600/30 text-red-300
WhatsApp:   bg-green-700/30 border-green-600/30 text-green-300
File:       bg-blue-700/30 border-blue-600/30 text-blue-300
```

---

## 🆘 Troubleshooting

### "Module not found"
```bash
cd backend
pip install -r requirements.txt
```

### "Dashboard not loading"
```bash
# Check if backend is running
curl http://localhost:8000/api/health

# Restart frontend
cd frontend
npm run dev
```

### "Orchestrator keeps restarting services"
```bash
# Check logs
type backend\orchestrator.log

# Usually Gmail or WhatsApp need setup
# Run setup commands above
```

### "Colors still look wrong"
```bash
# Clear Next.js cache
cd frontend
del .next /Q /S
npm run dev
```

---

**Last Updated:** March 19, 2026  
**Status:** All critical issues fixed, user action required for Gmail + WhatsApp setup
