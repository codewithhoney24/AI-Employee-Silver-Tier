# K-Electric AI Employee - Bronze Tier
# Project Context for Qwen Code

## Project Overview

**Demo-Ready Bronze Tier Implementation** - A local-first, AI-powered customer complaint monitoring system for K-Electric.

**Status:** ✅ Complete and ready for demo  
**Setup:** 2 minutes  
**Demo Time:** 3 minutes

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    K-ELECTRIC AI EMPLOYEE                   │
├─────────────────────────────────────────────────────────────┤
│  Perception:  File Watcher (complaints_drop folder)         │
│  Reasoning:   Complaint Classification (keyword-based)      │
│  Action:      FastAPI API + Next.js Dashboard               │
│  Storage:     Obsidian Vault (local Markdown files)         │
└─────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
AI-Employee-Bronze-Tier/
├── KE_AI_Vault/                    # Obsidian Vault (Local Storage)
│   ├── Dashboard.md                # Real-time metrics (4 pending, 1 resolved)
│   ├── Company_Handbook.md         # K-Electric rules & guidelines
│   ├── README.md                   # Vault documentation
│   ├── Needs_Action/               # 4 mock complaints
│   │   ├── COMPLAINT_MOCK001_...md (Billing - MEDIUM)
│   │   ├── COMPLAINT_MOCK002_...md (Technical - HIGH)
│   │   ├── COMPLAINT_MOCK003_...md (Emergency - CRITICAL)
│   │   └── COMPLAINT_MOCK004_...md (General - LOW)
│   ├── Done/                       # 1 resolved complaint
│   │   └── COMPLAINT_MOCK005_...md
│   ├── Plans/                      # For AI-generated plans
│   ├── Pending_Approval/           # For approval workflow
│   └── Logs/                       # For audit logs
│
├── backend/                        # Python FastAPI Backend
│   ├── api.py                      # REST API (8 endpoints)
│   ├── complaint_watcher.py        # Filesystem monitor (30s interval)
│   ├── gmail_setup.py              # Optional Gmail auth (future)
│   ├── requirements.txt            # 7 Python packages
│   ├── .env                        # Configuration
│   └── .env.example                # Template
│
├── frontend/                       # Next.js App Router Frontend
│   ├── src/app/
│   │   ├── page.tsx                # Main dashboard component
│   │   ├── layout.tsx              # Root layout
│   │   └── globals.css             # Tailwind CSS
│   ├── package.json                # Node dependencies
│   ├── next.config.js              # API proxy config
│   ├── tailwind.config.js          # K-Electric colors
│   └── tsconfig.json               # TypeScript config
│
├── complaints_drop/                # Drop folder for new complaints
│   └── sample_complaint.txt        # Pre-loaded sample
│
├── install.bat                     # One-click installer (Windows)
├── start-all.bat                   # Start all services (Windows)
├── DEMO_GUIDE.md                   # 3-minute demo script
├── BRONZE_TIER_SUMMARY.md          # Implementation summary
├── GMAIL_SETUP_GUIDE.md            # Optional Gmail integration
├── Employee.md                     # Full 1083-line blueprint
└── README.md                       # Main documentation
```

---

## Quick Start Commands

### First Time Setup
```bash
# Install all dependencies
install.bat

# Start all services
start-all.bat

# Dashboard opens automatically at: http://localhost:3000
```

### Manual Start
```bash
# Terminal 1 - Complaint Watcher
cd backend
python complaint_watcher.py

# Terminal 2 - FastAPI Backend
cd backend
python api.py

# Terminal 3 - Next.js Dashboard
cd frontend
npm run dev
```

### API Endpoints
```bash
# Health check
curl http://localhost:8000/api/health

# Dashboard metrics
curl http://localhost:8000/api/dashboard

# All complaints
curl http://localhost:8000/api/complaints

# Resolve complaint
curl -X POST http://localhost:8000/api/complaints/MOCK001/action \
  -H "Content-Type: application/json" \
  -d '{"action": "resolve"}'
```

---

## Key Components

### 1. Complaint Watcher (`complaint_watcher.py`)

**Purpose:** Monitors `complaints_drop/` folder for new complaints

**Features:**
- Checks every 30 seconds
- Auto-classifies complaints by keywords
- Updates Dashboard.md automatically

**Classification Logic:**
```python
EMERGENCY = ['spark', 'fire', 'shock', 'dangerous', 'emergency']
TECHNICAL = ['no power', 'outage', 'transformer', 'fault']
BILLING   = ['bill', 'overbilling', 'meter', 'payment']
GENERAL   = ['inquiry', 'information', 'office timing']
```

### 2. FastAPI Backend (`api.py`)

**Purpose:** REST API for vault data access

**Endpoints:**
- `GET /api/dashboard` - Dashboard metrics
- `GET /api/complaints` - List complaints (with filters)
- `GET /api/complaints/{id}` - Get specific complaint
- `POST /api/complaints/{id}/action` - Resolve/Approve/Reject
- `GET /api/logs/{date}` - Daily audit logs
- `POST /api/logs` - Create log entry

**Frontmatter Parser:**
```python
def parse_frontmatter(content: str) -> Dict:
    # Extracts YAML-like metadata from .md files
    # Returns: {category, priority, status, from, subject, ...}
```

### 3. Next.js Dashboard (`page.tsx`)

**Purpose:** Real-time UI for monitoring complaints

**Features:**
- Auto-refresh every 10 seconds (SWR)
- Category filtering
- Priority badges (color-coded)
- One-click resolve
- Recent activity log
- Responsive design

**Components:**
- `StatCard` - Metrics display
- `PriorityBadge` - CRITICAL/HIGH/MEDIUM/LOW
- `CategoryBadge` - EMERGENCY/TECHNICAL/BILLING/GENERAL
- `ComplaintCard` - Individual complaint display

---

## Data Flow

### New Complaint Flow
```
1. User creates file in complaints_drop/test.txt
2. Watcher detects file (within 30s)
3. Watcher classifies by keywords
4. Watcher creates .md file in Needs_Action/
5. Watcher updates Dashboard.md
6. Dashboard auto-refreshes (10s)
7. Complaint visible on UI
```

### Resolve Complaint Flow
```
1. User clicks "Resolve" button
2. Frontend calls POST /api/complaints/{id}/action
3. Backend moves file from Needs_Action/ to Done/
4. Dashboard.md updated
5. Frontend refreshes data
6. Complaint removed from pending list
```

---

## Pre-loaded Mock Data

### 4 Complaints Ready for Demo

1. **MOCK001 - Billing Complaint** (MEDIUM priority)
   - From: ali.khan@gmail.com
   - Issue: Rs. 18,500 bill (double from normal)
   - Keyword: "overbilling"

2. **MOCK002 - Technical Complaint** (HIGH priority)
   - From: fatima.ahmed@yahoo.com
   - Issue: No power since 3 hours
   - Keyword: "no power"

3. **MOCK003 - Emergency Complaint** (CRITICAL priority) ⚠️
   - From: hassan.business@gmail.com
   - Issue: Sparking transformer on Tariq Road
   - Keyword: "spark"

4. **MOCK004 - General Inquiry** (LOW priority)
   - From: ayesha.home@hotmail.com
   - Issue: New connection procedure
   - Keyword: "new connection"

### 1 Resolved Complaint

5. **MOCK005 - Billing (Resolved)** ✅
   - From: zain.shop@gmail.com
   - Issue: Meter reading discrepancy
   - Resolution: Corrected bill, adjusted in next month

---

## Configuration

### Environment Variables (`.env`)
```bash
# Vault Configuration
VAULT_PATH=../KE_AI_Vault

# Watcher Settings
CHECK_INTERVAL=30        # Check every 30 seconds
DROP_FOLDER=../complaints_drop

# Backend Settings
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
```

### Dashboard Metrics (Live)
```
Pending Complaints:    4
Resolved Today:        1
Emergency Cases:       1
Avg Response Time:     4.2 hours
```

---

## Development Conventions

### File Naming
- Complaints: `COMPLAINT_{id}_{timestamp}.md`
- Logs: `YYYY-MM-DD.json`
- Plans: `PLAN_{type}_{date}.md`

### Markdown Frontmatter Schema
```yaml
---
type: complaint
email_id: MOCK001
from: user@example.com
subject: Complaint subject
received: 2026-03-18 09:30
category: BILLING
priority: MEDIUM
matched_keyword: overbilling
status: pending
---
```

### API Response Format
```json
{
  "id": "MOCK001",
  "filename": "COMPLAINT_MOCK001_20260318_093000.md",
  "from_email": "ali.khan@gmail.com",
  "subject": "Overbilling Complaint",
  "received": "2026-03-18 09:30",
  "category": "BILLING",
  "priority": "MEDIUM",
  "status": "pending",
  "filepath": "D:/AI-Employee-Bronze-Tier/KE_AI_Vault/Needs_Action/..."
}
```

---

## Security Notes

### Current Setup (Demo Mode)
- ✅ No external API calls
- ✅ No credentials required
- ✅ All data stored locally
- ✅ Safe for public demos

### Production Upgrade (Optional)
For real Gmail integration:
1. Follow `GMAIL_SETUP_GUIDE.md`
2. Add `credentials.json` to `backend/`
3. Run `python gmail_setup.py`
4. Switch watcher to Gmail mode

### Never Commit
```gitignore
.env
credentials.json
token.json
*.log
```

---

## Testing & Debugging

### Test Watcher
```bash
cd backend
python complaint_watcher.py

# In another terminal:
echo "Test complaint" > ../complaints_drop/test.txt
# Wait 30 seconds
# Check KE_AI_Vault/Needs_Action/ for new file
```

### Test API
```bash
# Health check
curl http://localhost:8000/api/health

# Get dashboard
curl http://localhost:8000/api/dashboard

# Get complaints
curl http://localhost:8000/api/complaints
```

### Test Dashboard
```bash
cd frontend
npm run dev
# Open http://localhost:3000
# Should show 4 pending complaints
```

### Common Issues

**Watcher not detecting files?**
```bash
# Check folder paths
cd backend
python -c "from pathlib import Path; print(Path('../complaints_drop').resolve())"
```

**API not responding?**
```bash
# Check if backend is running
netstat -ano | findstr :8000

# Restart backend
cd backend
python api.py
```

**Dashboard showing 0 complaints?**
```bash
# Check API connection
curl http://localhost:8000/api/dashboard

# Verify vault path in backend/.env
```

---

## Demo Sequence (3 Minutes)

### Preparation (Before Judges)
1. Run `start-all.bat`
2. Open dashboard: http://localhost:3000
3. Open file explorer: `KE_AI_Vault/Needs_Action/`

### Live Demo
1. **Show Dashboard** (30s) - Point out 4 pending, 1 emergency
2. **Create Complaint** (1m) - Add file to `complaints_drop/`, wait 30s
3. **Resolve Complaint** (30s) - Click Resolve button
4. **Show Vault** (30s) - Open .md files, show transparency
5. **Q&A** (30s)

---

## Next Steps (Silver Tier)

After successful Bronze demo:

1. **Qwen Code** - Auto-draft responses
2. **WhatsApp Watcher** - Playwright automation
3. **MCP Servers** - Email send, browser actions
4. **Approval Workflow** - Pending_Approval/ folder

---

## Resources

- **Full Blueprint:** `Employee.md` (1083 lines)
- **Demo Guide:** `DEMO_GUIDE.md` (3-minute script)
- **Summary:** `BRONZE_TIER_SUMMARY.md` (implementation details)
- **API Docs:** http://localhost:8000/docs (when backend running)

---

**Status:** ✅ Bronze Tier Complete  
**Demo Ready:** Yes  
**Setup Time:** 2 minutes  
**Demo Time:** 3 minutes

---

*Built according to Employee.md specifications*  
*Local-first, agent-driven, human-in-the-loop*  
*K-Electric AI Employee v0.1 - Bronze Tier*
