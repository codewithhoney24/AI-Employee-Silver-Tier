# K-Electric AI Employee Vault

## Vault Structure

```
KE_AI_Vault/
├── Dashboard.md              # Real-time metrics and overview
├── Company_Handbook.md       # Rules and guidelines for AI
├── README.md                 # This file
├── Needs_Action/             # New complaints requiring processing
├── Plans/                    # AI-generated action plans
├── Pending_Approval/         # Responses awaiting human approval
├── Done/                     # Resolved complaints
└── Logs/                     # Audit logs (YYYY-MM-DD.json)
```

## How It Works

1. **Complaint Watcher** monitors Gmail for customer emails
2. New complaints are saved as `.md` files in `/Needs_Action`
3. **AI (Qwen Code)** reads complaints, classifies them, drafts responses
4. Responses requiring approval go to `/Pending_Approval`
5. Human supervisor moves files to `/Approved` for sending
6. Resolved complaints move to `/Done`

## File Naming Convention

- Complaints: `COMPLAINT_<email_id>_<date>.md`
- Plans: `PLAN_<complaint_type>_<date>.md`
- Approvals: `APPROVAL_<action_type>_<date>.md`
- Logs: `YYYY-MM-DD.json`

## Quick Start

```bash
# Start the complaint watcher
python backend/complaint_watcher.py

# Start the API backend
cd backend && uvicorn api:app --reload

# Start the Next.js dashboard
cd frontend && npm run dev
```

## Security Notes

- Never commit `.env` files to Git
- Keep `credentials.json` and `token.json` private
- Vault contains customer data - handle with care
- Regular backup recommended
