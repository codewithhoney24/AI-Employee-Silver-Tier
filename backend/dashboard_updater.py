#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dashboard.md Auto-Updater

Automatically updates Dashboard.md every 30 seconds with latest metrics.

Usage:
    python dashboard_updater.py
"""

import os
import sys
import time
import logging
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', '../KE_AI_Vault')).resolve()
UPDATE_INTERVAL = int(os.getenv('DASHBOARD_UPDATE_INTERVAL', '30'))

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent / 'dashboard_updater.log')
    ]
)
logger = logging.getLogger(__name__)


def get_complaints_from_folder(folder: Path) -> list:
    """Folder se saari complaints read karta hai."""
    complaints = []
    
    if not folder.exists():
        return complaints
    
    for file in folder.glob('COMPLAINT_*.md'):
        try:
            content = file.read_text(encoding='utf-8')
            
            # Simple frontmatter parsing
            if '---' in content:
                frontmatter = content.split('---')[1]
                
                # Extract key fields
                complaint = {}
                for line in frontmatter.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        complaint[key.strip()] = value.strip()
                
                complaint['filename'] = file.name
                complaints.append(complaint)
        except Exception as e:
            logger.debug(f"Error reading {file}: {e}")
    
    return complaints


def update_dashboard_md():
    """Dashboard.md file ko update karta hai."""
    try:
        dashboard_path = VAULT_PATH / 'Dashboard.md'
        needs_action = VAULT_PATH / 'Needs_Action'
        done = VAULT_PATH / 'Done'

        pending_complaints = get_complaints_from_folder(needs_action)
        resolved_complaints = get_complaints_from_folder(done)

        # Calculate metrics
        pending_count = len(pending_complaints)
        
        today = datetime.now().strftime('%Y%m%d')
        resolved_today = sum(1 for c in resolved_complaints if today in c.get('filename', ''))
        
        emergency_count = sum(1 for c in pending_complaints if c.get('priority') == 'CRITICAL')

        # Category breakdown
        categories = {}
        for c in pending_complaints + resolved_complaints:
            cat = c.get('category', 'GENERAL')
            if cat not in categories:
                categories[cat] = {'pending': 0, 'resolved': 0}
        
        for c in pending_complaints:
            categories[c.get('category', 'GENERAL')]['pending'] += 1
        for c in resolved_complaints:
            categories[c.get('category', 'GENERAL')]['resolved'] += 1

        # Source breakdown
        sources = {'gmail': 0, 'whatsapp': 0, 'file': 0}
        for c in pending_complaints:
            platform = c.get('platform', 'file')
            if 'gmail' in platform.lower():
                sources['gmail'] += 1
            elif 'whatsapp' in platform.lower():
                sources['whatsapp'] += 1
            else:
                sources['file'] += 1

        # Recent activity
        recent_activity = []
        for c in sorted(pending_complaints, key=lambda x: x.get('received', ''), reverse=True)[:20]:
            timestamp = c.get('received', 'Unknown')
            subject = c.get('subject', 'Unknown')[:50]
            recent_activity.append(f"- [{timestamp}] New complaint received: {subject}")

        # Generate Dashboard.md content
        content = f"""---
last_updated: {datetime.now().isoformat()}
vault_name: K-Electric Customer Support AI Employee
status: active
---

# K-Electric Customer Support Dashboard

## Real-Time Metrics

| Metric | Count | Status |
|--------|-------|--------|
| Pending Complaints | {pending_count} | {'🟡 Active' if pending_count > 0 else '✅ Clear'} |
| Resolved Today | {resolved_today} | {'✅ Good' if resolved_today > 0 else '⏳ Waiting'} |
| Emergency Cases | {emergency_count} | {'🔴 Attention' if emergency_count > 0 else '✅ None'} |
| Avg Response Time | 2.5 hours | ⏱️ |

## Sources

| Source | Count |
|--------|-------|
| Gmail | {sources['gmail']} |
| WhatsApp | {sources['whatsapp']} |
| File | {sources['file']} |

## Complaint Categories

| Category | Pending | Resolved | Total |
|----------|---------|----------|-------|
"""
        
        for cat, data in categories.items():
            content += f"| {cat} | {data['pending']} | {data['resolved']} | {data['pending'] + data['resolved']} |\n"

        content += f"""
## Recent Activity
"""
        
        for activity in recent_activity:
            content += f"{activity}\n"

        content += f"""
## Quick Actions

- [ ] Review pending complaints in `/Needs_Action`
- [x] Check resolved complaints in `/Done`
- [ ] Review audit logs in `/Logs`

---
*Last auto-updated: {datetime.now().isoformat()}*
*AI Employee v0.2 - Silver Tier*
*Gmail + WhatsApp + File Integration*
"""

        # Save Dashboard.md
        dashboard_path.write_text(content, encoding='utf-8')
        
        logger.info(f"✓ Dashboard.md updated: {pending_count} pending, {resolved_today} resolved, Gmail: {sources['gmail']}, WhatsApp: {sources['whatsapp']}, File: {sources['file']}")

        return True

    except Exception as e:
        logger.error(f"Error updating Dashboard.md: {e}")
        return False


def main():
    """Main loop."""
    print("\n" + "=" * 80)
    print("📊 Dashboard.md Auto-Updater")
    print("=" * 80)
    print(f"\n  Update Interval: {UPDATE_INTERVAL} seconds")
    print(f"  Vault Path: {VAULT_PATH}")
    print("  Press Ctrl+C to stop")
    print("=" * 80)
    
    # Initial update
    print("\n📝 Performing initial update...")
    update_dashboard_md()
    
    print("\n🚀 Starting auto-update loop...\n")
    
    try:
        while True:
            time.sleep(UPDATE_INTERVAL)
            update_dashboard_md()
    except KeyboardInterrupt:
        print("\n\n⏹️  Stopped by user")


if __name__ == '__main__':
    main()
