# Pending Approval Folder

Yahan sensitive actions human approval ke liye wait karte hain.

## When Files Come Here
- Emergency complaints (CRITICAL priority)
- Billing adjustments > Rs. 5000
- Compensation/refund offers
- Legal/media escalations

## Workflow
1. AI creates approval request file
2. Human reviews and moves to:
   - `/Approved` → Action taken
   - `/Rejected` → Action cancelled

## File Format
```markdown
---
type: approval_request
action: send_email
complaint_id: MOCK003
created: 2026-03-18T11:00:00Z
---

## Action Required
Send emergency response to customer

## To Approve
Move this file to /Approved folder

## To Reject
Move this file to /Rejected folder
```

## Status
- ⏳ Will be used when approval workflow is implemented
- 📁 Currently empty for Bronze Tier
