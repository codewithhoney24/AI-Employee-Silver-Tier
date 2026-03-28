#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K-Electric AI Employee - WhatsApp Watcher
COMPLETE FIXED VERSION
- Save shows content in terminal
- Save opens Notepad option
- Same message doesn't repeat
"""

import os
import sys
import io
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from dotenv import load_dotenv

# Unicode Fix for Windows Console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

load_dotenv()

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', '../KE_AI_Vault')).resolve()
SESSION_PATH = Path("./whatsapp_session").resolve()
CHECK_INTERVAL = 10

# Keywords (Urdu/English mix)
BILL_KEYWORDS = [
    'bill', 'copy', 'urgent', 'bijli', 'meter', 'payment',
    'electricity', 'chahiye', 'bhejo', 'send', 'invoice',
    'power shut', 'power cut', 'no power', 'no light',
    'load shedding', 'tripping', 'transformer', 'wire'
]

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(Path(__file__).parent / 'whatsapp.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


class WhatsAppWatcher:
    def __init__(self):
        self.vault_path = VAULT_PATH
        self.session_path = SESSION_PATH
        self.needs_action = self.vault_path / 'Needs_Action'
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.done = self.vault_path / 'Done'
        
        for folder in [self.needs_action, self.pending_approval, self.done]:
            folder.mkdir(parents=True, exist_ok=True)
        
        self.processed = set()
        self.playwright = None
        self.browser = None
        self.page = None

    def start(self):
        print("\n" + "="*80)
        print("📱 WHATSAPP WATCHER - K-ELECTRIC")
        print("="*80)
        print("\n  Check Interval: 10 seconds")
        print("  Press Ctrl+C to stop")
        print("="*80)
        
        print("\n🌐 Starting browser...")
        self.playwright = sync_playwright().start()
        
        self.browser = self.playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.session_path),
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        self.page = self.browser.pages[0]
        print("🌐 Opening WhatsApp Web...")
        self.page.goto('https://web.whatsapp.com', timeout=60000)
        
        print("\n⏳ Waiting for WhatsApp to load...")
        try:
            self.page.wait_for_selector('div[contenteditable="true"]', timeout=10000)
            print("✅ WhatsApp Ready!")
        except PlaywrightTimeout:
            print("⚠️  Timeout, but continuing...")
        
        print("\n📱 Send test message: 'Urgent bill copy'")
        print("="*80 + "\n")

    def check_messages(self) -> List[Dict]:
        messages = []
        
        if not self.page:
            return messages
        
        try:
            unread_badges = self.page.query_selector_all('span[aria-label*="unread"]')
            
            if not unread_badges:
                unread_badges = self.page.query_selector_all('span[class*="unread"]')
            
            for badge in unread_badges:
                try:
                    chat_row = badge.evaluate_handle(
                        'el => el.closest("div[role=\'row\']")'
                    )
                    
                    if not chat_row:
                        continue
                    
                    name_el = chat_row.query_selector('span[dir="auto"]')
                    name = name_el.inner_text()[:50] if name_el else "Unknown"
                    
                    preview_el = chat_row.query_selector('span[dir="ltr"]')
                    msg_text = preview_el.inner_text()[:200] if preview_el else ""
                    
                    if msg_text and any(kw in msg_text.lower() for kw in BILL_KEYWORDS):
                        messages.append({
                            'name': name,
                            'message': msg_text,
                            'chat': chat_row
                        })
                        logger.info(f"✓ DETECTED: {name} - {msg_text[:50]}")
                        
                except Exception as e:
                    pass
                    
        except Exception as e:
            logger.error(f"Error: {e}")
        
        return messages

    def classify(self, msg: str) -> tuple:
        msg_lower = msg.lower()
        
        if any(w in msg_lower for w in ['bill', 'invoice', 'payment']):
            cat, pri = 'BILLING', 'HIGH'
        elif any(w in msg_lower for w in ['no power', 'electricity', 'bijli']):
            cat, pri = 'TECHNICAL', 'HIGH'
        elif any(w in msg_lower for w in ['urgent', 'emergency']):
            cat, pri = 'EMERGENCY', 'CRITICAL'
        else:
            cat, pri = 'GENERAL', 'LOW'
        
        num = f"KE-{cat[:3]}-{datetime.now().strftime('%Y%m%d')}-{int(time.time()) % 10000:04d}"
        
        draft = f"""Dear Valued Customer,

Thank you for contacting K-Electric.

**Complaint Reference: {num}**

We have received your request: "{msg}"

Our team will respond within 24 hours.

**Helpline: 118**

Best regards,
K-Electric Customer Support"""
        
        return cat, pri, draft, num

    def save_complaint(self, msg_data: Dict, draft: str) -> tuple:
        """Needs_Action folder mein complaint save karta hai."""
        cat, pri, _, num = self.classify(msg_data['message'])
        
        file = self.needs_action / f"COMPLAINT_{num}.md"
        file.write_text(f"""---
type: whatsapp
complaint_number: {num}
from: {msg_data['name']}
message: {msg_data['message']}
category: {cat}
priority: {pri}
status: pending
platform: whatsapp
---

# WhatsApp Complaint

## Customer Message
{msg_data['message']}

## AI Response Draft
{draft}

---
Status: Pending Approval
""", encoding='utf-8')
        
        return file, num

    def save_to_approval(self, from_name: str, message: str, draft: str, num: str) -> Path:
        file = self.pending_approval / f"AUTO_ACK_{num}.md"
        file.write_text(f"""---
type: approval
number: {num}
from: {from_name}
message: {message}
draft: {draft}
status: pending_approval
---

# Approval Required

## Message
{message}

## Draft
{draft}

---
Move to /Approved to send
Move to /Rejected to discard
""", encoding='utf-8')
        return file

    def show_prompt(self, msg_data: Dict, draft: str, num: str) -> str:
        cat, pri, _, _ = self.classify(msg_data['message'])
        
        print("\n" + "="*80)
        print("📱 NEW WHATSAPP MESSAGE!")
        print("="*80)
        print(f"\n👤 From: {msg_data['name']}")
        print(f"💬 Message: {msg_data['message']}")
        print(f"🏷️  Category: {cat}")
        print(f"⚡ Priority: {pri}")
        print(f"🔖 Reference: {num}")
        print("\n" + "-"*80)
        print("📄 AI DRAFT:")
        print("-"*80)
        print(draft[:400] + "..." if len(draft) > 400 else draft)
        print("\n" + "-"*80)
        print("\n🤔 WHAT DO YOU WANT TO DO?")
        print("-"*80)
        print("  [A] Approve & Send Reply")
        print("  [R] Reject (Delete)")
        print("  [S] Save for Manual Review → Pending_Approval")
        print("  [E] Edit Draft")
        print("  [Q] Skip")
        print("-"*80)
        
        while True:
            choice = input("\n✅ Your choice (A/R/S/E/Q): ").strip().upper()
            if choice in ['A', 'R', 'S', 'E', 'Q']:
                return choice

    def process_action(self, choice: str, msg_data: Dict, draft: str, num: str, file: Path) -> bool:
        """Process user choice - Returns True if processed"""
        
        if choice == 'A':  # APPROVE & SEND
            print("\n⏳ Sending reply...")
            try:
                msg_data['chat'].click()
                time.sleep(1)
                
                input_box = self.page.wait_for_selector(
                    'div[contenteditable="true"][data-tab="10"]',
                    timeout=1000
                )
                input_box.fill(draft)
                time.sleep(0.5)
                input_box.press('Enter')
                
                print("✅ REPLY SENT!")
                
                # Move to Done
                done_file = self.done / file.name
                file.rename(done_file)
                print(f"📁 Moved to Done/")
                return True
                
            except Exception as e:
                print(f"❌ Send failed: {e}")
                print("💾 Saving to Pending_Approval instead...")
                approval_file = self.save_to_approval(
                    msg_data['name'], msg_data['message'], draft, num
                )
                file.unlink()
                print(f"✅ Saved to: {approval_file}")
                return True
        
        elif choice == 'R':  # REJECT
            confirm = input("\n⚠️  Reject this complaint? (y/n): ").strip().lower()
            if confirm == 'y':
                print("❌ Rejected and deleted")
                file.unlink()
                return True
            else:
                print("✅ Rejection cancelled")
                return False
        
        elif choice == 'S':  # SAVE FOR MANUAL REVIEW
            print("\n💾 Saving to Pending_Approval folder...")
            approval_file = self.save_to_approval(
                msg_data['name'], msg_data['message'], draft, num
            )
            file.unlink()
            
            print(f"\n✅ SAVED TO PENDING_APPROVAL: {approval_file.name}")
            print(f"   File location: {approval_file}")
            
            print("\n" + "="*80)
            print("✏️  Do you want to EDIT the draft in Notepad now?")
            print("   (Your edits will be sent to WhatsApp)")
            open_notepad = input("   Open in Notepad? (y/n): ").strip().lower()
            
            final_draft = draft  # Default draft
            
            if open_notepad == 'y':
                # Create a simple text file for editing (just the draft)
                edit_file = self.pending_approval / f"EDIT_DRAFT_{num}.txt"
                edit_file.write_text(draft, encoding='utf-8')
                
                print("\n📝 Opening draft in Notepad...")
                print("   ✏️  EDIT the message text")
                print("   💾 SAVE (Ctrl+S) when done")
                print("   ❌ CLOSE Notepad")
                os.system(f'notepad "{edit_file}"')
                print("\n✅ Notepad closed")
                
                # Read the edited draft (simple text file)
                final_draft = edit_file.read_text(encoding='utf-8').strip()
                
                print("\n📝 Edited draft loaded!")
                print("\n" + "="*80)
                print("📄 YOUR EDITED DRAFT (Will be sent to WhatsApp):")
                print("="*80)
                print(final_draft)
                print("="*80)
            
            print("\n" + "="*80)
            print("🤔 NOW CHOOSE ACTION:")
            print("="*80)
            print("  [A] Approve & Send Reply (via WhatsApp)")
            print("  [R] Reject (Delete)")
            print("  [Q] Skip (Keep in Pending_Approval)")
            print("-"*80)
            
            while True:
                final_choice = input("\n✅ Your choice (A/R/Q): ").strip().upper()
                if final_choice in ['A', 'R', 'Q']:
                    break
            
            if final_choice == 'A':
                print("\n⏳ Sending reply...")
                print(f"📝 Content length: {len(final_draft)} characters")
                try:
                    msg_data['chat'].click()
                    time.sleep(1)
                    
                    input_box = self.page.wait_for_selector(
                        'div[contenteditable="true"][data-tab="10"]',
                        timeout=5000
                    )
                    input_box.fill(final_draft)
                    time.sleep(0.5)
                    input_box.press('Enter')
                    
                    print("✅ REPLY SENT!")
                    
                    # Save to Done
                    done_file = self.done / f"COMPLAINT_{num}.md"
                    done_file.write_text(f"""---
type: whatsapp
number: {num}
from: {msg_data['name']}
message: {msg_data['message']}
status: resolved
---

# Resolved

## Message
{msg_data['message']}

## Reply Sent
{final_draft}
""", encoding='utf-8')
                    print(f"📁 Moved to Done/")
                    return True
                    
                except Exception as e:
                    print(f"❌ Send failed: {e}")
                    return True
            
            elif final_choice == 'R':
                confirm = input("\n⚠️  Reject? (y/n): ").strip().lower()
                if confirm == 'y':
                    print("❌ Rejected")
                    approval_file.unlink()
                    return True
            
            elif final_choice == 'Q':
                print("⏭️  Skipped - File in Pending_Approval")
                return True
        
        elif choice == 'E':  # EDIT DRAFT
            print("\n✏️  Opening draft in Notepad...")
            edit_file = self.pending_approval / f"EDIT_{num}.md"
            edit_file.write_text(draft, encoding='utf-8')
            os.system(f'notepad "{edit_file}"')
            
            # Read edited content
            edited_draft = edit_file.read_text(encoding='utf-8')
            print("\n✅ Draft edited!")
            print("📝 Edited content loaded")
            
            # Show edited content
            print("\n" + "="*80)
            print("📄 EDITED DRAFT:")
            print("="*80)
            print(edited_draft[:500] + "..." if len(edited_draft) > 500 else edited_draft)
            print("\n" + "-"*80)
            print("\n🤔 WHAT DO YOU WANT TO DO NOW?")
            print("-"*80)
            print("  [A] Approve & Send (With Edited Content)")
            print("  [R] Reject (Delete)")
            print("  [S] Save for Manual Review → Pending_Approval")
            print("  [E] Edit Again")
            print("  [Q] Skip")
            print("-"*80)
            
            while True:
                new_choice = input("\n✅ Your choice (A/R/S/E/Q): ").strip().upper()
                if new_choice in ['A', 'R', 'S', 'E', 'Q']:
                    break
            
            # Process new choice with edited draft
            if new_choice == 'A':
                print("\n⏳ Sending edited reply...")
                try:
                    msg_data['chat'].click()
                    time.sleep(1)
                    input_box = self.page.wait_for_selector(
                        'div[contenteditable="true"][data-tab="10"]',
                        timeout=1000
                    )
                    input_box.fill(edited_draft)
                    time.sleep(0.5)
                    input_box.press('Enter')
                    print("✅ REPLY SENT! (Edited content)")
                    done_file = self.done / file.name
                    file.rename(done_file)
                    print(f"📁 Moved to Done/")
                    return True
                except Exception as e:
                    print(f"❌ Send failed: {e}")
                    approval_file = self.save_to_approval(
                        msg_data['name'], msg_data['message'], edited_draft, num
                    )
                    file.unlink()
                    print(f"✅ Saved to Pending_Approval: {approval_file.name}")
                    return True
            
            elif new_choice == 'R':
                confirm = input("\n⚠️  Reject? (y/n): ").strip().lower()
                if confirm == 'y':
                    print("❌ Rejected")
                    file.unlink()
                    return True
            
            elif new_choice == 'S':
                print("\n💾 Saving to Pending_Approval...")
                approval_file = self.save_to_approval(
                    msg_data['name'], msg_data['message'], edited_draft, num
                )
                file.unlink()
                print(f"✅ SAVED TO PENDING_APPROVAL: {approval_file.name}")
                return True
            
            elif new_choice == 'E':
                # Edit again - recursive
                return self.process_action('E', msg_data, edited_draft, num, file)
            
            elif new_choice == 'Q':
                print("⏭️  Skipped")
                return True
        
        elif choice == 'Q':  # SKIP
            print("⏭️  Skipped - Message marked as processed")
            return True
        
        return False

    def run(self):
        self.start()
        
        print("🚀 Starting monitoring...\n")
        
        try:
            while True:
                print(f"\n⏰ {datetime.now().strftime('%H:%M:%S')} - Checking...")
                
                messages = self.check_messages()
                
                if messages:
                    print(f"\n🎯 Found {len(messages)}!")
                    
                    for msg in messages:
                        key = msg['name'] + msg['message'][:20]
                        if key not in self.processed:
                            # Save to Needs_Action
                            file, num = self.save_complaint(msg, self.classify(msg['message'])[2])
                            print(f"💾 Saved: {file.name}")
                            
                            # Show prompt and get choice
                            draft = self.classify(msg['message'])[2]
                            choice = self.show_prompt(msg, draft, num)
                            
                            # Process choice
                            processed = self.process_action(choice, msg, draft, num, file)
                            
                            # Mark as processed (even if skipped)
                            self.processed.add(key)
                else:
                    print("  No new messages.")
                
                print(f"\n⏳ Waiting {CHECK_INTERVAL}s...")
                time.sleep(CHECK_INTERVAL)
                
        except KeyboardInterrupt:
            print("\n\n⏹️  Stopped")
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()


if __name__ == '__main__':
    WhatsAppWatcher().run()
