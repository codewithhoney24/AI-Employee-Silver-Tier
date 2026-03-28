# Gemini API Setup Guide - Silver Tier

Quick guide to get your **FREE** Gemini API key for AI-powered classification.

---

## Why Gemini API?

Silver Tier uses Google's Gemini AI for:
- ✅ **Smart Classification** - Better than keyword matching
- ✅ **Sentiment Analysis** - Detect customer emotions
- ✅ **Auto Response Drafts** - AI-generated email responses
- ✅ **Urgency Detection** - Priority scoring 0-100

---

## Step 1: Get Free API Key (5 minutes)

### Option A: Google AI Studio (Recommended)

1. **Visit**: https://aistudio.google.com/app/apikey

2. **Sign in** with your Google account

3. **Click "Get API Key"** or "Create API Key"

4. **Select Project** or create new one

5. **Copy your API key** (starts with `AIza...`)

### Rate Limits (Free Tier)
- **15 requests per minute** (RPM)
- **1 million tokens per minute** (TPM)
- **1,500 requests per day** (RPD)

More than enough for demo and small-scale usage!

---

## Step 2: Add to .env File

1. Open `backend/.env` (create if doesn't exist)

2. Add your API key:

```bash
# Gemini AI Configuration
GEMINI_API_KEY=AIzaSy...your_key_here...

# Watcher Settings
ENABLE_GMAIL=true
ENABLE_WHATSAPP=true
ENABLE_FILE_WATCHER=true
ENABLE_EMAIL_MCP=true

# Check Intervals (seconds)
GMAIL_CHECK_INTERVAL=120
WHATSAPP_CHECK_INTERVAL=60
CHECK_INTERVAL=30
```

3. **Save the file**

---

## Step 3: Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

This installs:
- `google-generativeai` - Gemini AI client
- `google-api-python-client` - Gmail API
- `playwright` - WhatsApp automation
- All other required packages

---

## Step 4: Test AI Classifier

```bash
cd backend
python ai_classifier.py "There is sparking from the transformer, very dangerous!"
```

**Expected Output:**
```
============================================================
K-Electric AI Classifier - Silver Tier
============================================================

Analyzing: There is sparking from the transformer, very dangerous!...

🔄 Classifying complaint...

📊 Classification Results:
   Category: EMERGENCY
   Priority: CRITICAL
   Sentiment: negative
   Urgency Score: 95/100
   Summary: Sparking transformer reported
   Keyword: sparking
   Immediate Action: true
   Escalate: false

📝 Generating response draft...

Dear [Customer Name],

Thank you for reporting this emergency. We take this matter very seriously...

============================================================
✅ Classification complete!
============================================================
```

---

## Step 5: Start Silver Tier

### Option 1: Use Orchestrator (Recommended)

```bash
cd backend
python orchestrator.py run
```

This starts all watchers together:
- Gmail Watcher
- WhatsApp Watcher
- File Complaint Watcher
- Email MCP Processor

### Option 2: Start Services Manually

```bash
# Terminal 1 - Gmail Watcher
cd backend
python gmail_watcher.py

# Terminal 2 - WhatsApp Watcher
cd backend
python whatsapp_watcher.py

# Terminal 3 - File Watcher
cd backend
python complaint_watcher.py

# Terminal 4 - Backend API
cd backend
python api.py

# Terminal 5 - Frontend
cd frontend
npm run dev
```

---

## Troubleshooting

### Error: "GEMINI_API_KEY not found"

**Solution:**
```bash
# Check if .env file exists
cat backend/.env

# If missing, create it
cp backend/.env.example backend/.env

# Edit and add your key
nano backend/.env
```

### Error: "API key not valid"

**Possible causes:**
1. API key copied incorrectly (check for extra spaces)
2. API key revoked or expired
3. Google Cloud project billing issues

**Solution:**
- Generate new key from https://aistudio.google.com/app/apikey
- Replace in `.env` file
- Restart the service

### Error: "Rate limit exceeded"

**Solution:**
- Free tier allows 15 RPM / 1500 RPD
- Increase check intervals in `.env`:
```bash
GMAIL_CHECK_INTERVAL=300  # Check every 5 minutes
WHATSAPP_CHECK_INTERVAL=120  # Check every 2 minutes
```

### Error: "Module not found: google.generativeai"

**Solution:**
```bash
pip install google-generativeai
```

Or reinstall all:
```bash
pip install -r requirements.txt --force-reinstall
```

---

## API Key Security

### ⚠️ NEVER Commit API Keys

```bash
# Add to .gitignore
echo ".env" >> .gitignore
echo "token.json" >> .gitignore
echo "whatsapp_session/" >> .gitignore
```

### Best Practices

1. **Use environment variables** - Never hardcode keys
2. **Rotate keys regularly** - Generate new keys monthly
3. **Restrict API usage** - Set quotas in Google Cloud Console
4. **Monitor usage** - Check API dashboard regularly

---

## Upgrade to Paid Tier (Optional)

If you need higher limits:

1. Visit https://cloud.google.com/vertex-ai
2. Enable billing
3. Upgrade to paid Gemini API

**Paid Tier Benefits:**
- 60 RPM (4x more)
- 1 million TPM
- Higher daily limits
- Priority support

---

## Gemini Model Versions

Silver Tier uses `gemini-2.0-flash-exp` for:
- ⚡ Fast response times
- 🎯 High accuracy
- 💰 Cost-effective

Alternative models:
- `gemini-pro` - Balanced performance
- `gemini-1.5-pro` - Most powerful (slower, expensive)

To change model, edit `backend/ai_classifier.py`:
```python
self.model = genai.GenerativeModel('gemini-1.5-pro')
```

---

## Verify Setup

Run this checklist:

```bash
# 1. Check .env file
cat backend/.env | grep GEMINI

# Should show: GEMINI_API_KEY=AIza...

# 2. Test classifier
python backend/ai_classifier.py "Test complaint"

# 3. Check API health
curl http://localhost:8000/api/health

# 4. Open dashboard
# http://localhost:3000
```

---

## Next Steps

After Gemini setup:

1. **Gmail Integration** - Follow `GMAIL_SETUP_GUIDE.md`
2. **WhatsApp Setup** - Run `whatsapp_watcher.py` (QR scan required)
3. **Start Demo** - Use `orchestrator.py run`

---

## Resources

- **Gemini Docs**: https://ai.google.dev/docs
- **Python SDK**: https://github.com/google/generative-ai-python
- **AI Studio**: https://aistudio.google.com/
- **Pricing**: https://ai.google.dev/pricing

---

**Silver Tier Features Unlocked:**
✅ Gemini AI Classification  
✅ Sentiment Analysis  
✅ Auto Response Drafts  
✅ Urgency Scoring  
✅ Multi-channel Support (Gmail + WhatsApp)

---

*Setup time: ~5 minutes*  
*Cost: FREE (1,500 requests/day)*
