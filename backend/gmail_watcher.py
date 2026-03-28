
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gmail Watcher - Silver Tier

Monitors Gmail for new customer complaints and creates complaint files in vault.
Uses Gmail API with OAuth2 authentication.

Features:
- Monitor Gmail inbox for new emails
- Auto-classify using Gemini AI
- Create complaint files in Needs_Action folder
- Optional: Send auto-acknowledgment via Email MCP
- HITL approval for sensitive actions

Setup:
1. Follow GMAIL_SETUP_GUIDE.md for OAuth2 credentials
2. Run: python gmail_setup.py (one-time auth)
3. Add GEMINI_API_KEY to .env for AI classification

Usage:
    python gmail_watcher.py
"""

import os
import sys
import time
import logging
import base64
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
from email.mime.text import MIMEText

# Google API imports
try:
    from google.oauth2.credentials import Credentials
    from google.oauth2 import reauth
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from google.auth.transport.requests import Request
except ImportError:
    print("Installing Google API packages...")
    os.system('pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
    from google.oauth2.credentials import Credentials
    from google.oauth2 import reauth
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from google.auth.transport.requests import Request

# Local imports
from ai_classifier import GeminiClassifier

# Load environment variables
load_dotenv()

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', '../KE_AI_Vault')).resolve()
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
CREDENTIALS_FILE = Path(__file__).parent / 'token.json'
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 'https://www.googleapis.com/auth/gmail.send']

# Watcher settings
CHECK_INTERVAL = int(os.getenv('GMAIL_CHECK_INTERVAL', '120'))  # 2 minutes
MAX_RESULTS = int(os.getenv('GMAIL_MAX_RESULTS', '10'))
AUTO_ACKNOWLEDGE = os.getenv('AUTO_ACKNOWLEDGE', 'false').lower() == 'true'

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent / 'gmail_watcher.log')
    ]
)
logger = logging.getLogger(__name__)


class GmailWatcher:
    """Gmail se customer complaints monitor karne wala watcher."""

    def __init__(self):
        self.vault_path = VAULT_PATH
        self.needs_action = self.vault_path / 'Needs_Action'
        self.done = self.vault_path / 'Done'
        self.credentials_file = CREDENTIALS_FILE
        
        # Initialize Gmail service
        self.service = self._authenticate()
        
        # Initialize AI classifier (optional)
        self.classifier = None
        if GEMINI_API_KEY:
            try:
                self.classifier = GeminiClassifier(api_key=GEMINI_API_KEY)
                logger.info("AI Classifier initialized")
            except Exception as e:
                logger.warning(f"AI Classifier not available: {e}")
        
        # Track processed emails
        self.processed_ids = set()
        self._load_processed_emails()
        
        logger.info("Gmail Watcher initialized")

    def _authenticate(self) -> Optional[Any]:
        """Gmail API authenticate karta hai."""
        creds = None
        
        try:
            if self.credentials_file.exists():
                creds = Credentials.from_authorized_user_file(
                    self.credentials_file, SCOPES
                )
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    logger.info("Refreshing expired credentials...")
                    creds.refresh(Request())
                else:
                    logger.error("No valid credentials found. Run gmail_setup.py first!")
                    return None
            
            service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail API authenticated successfully")
            return service
            
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return None

    def _load_processed_emails(self):
        """Purani processed emails load karta hai."""
        if self.needs_action.exists():
            for file in self.needs_action.glob('COMPLAINT_*.md'):
                content = file.read_text(encoding='utf-8')
                if 'email_id: Gmail_' in content:
                    # Extract Gmail ID from file
                    for line in content.split('\n'):
                        if 'email_id: Gmail_' in line:
                            email_id = line.split(':')[1].strip()
                            self.processed_ids.add(email_id)
                            break
        
        logger.info(f"Loaded {len(self.processed_ids)} already processed emails")

    def check_for_new_emails(self) -> List[Dict]:
        """Gmail mein new emails check karta hai."""
        if not self.service:
            return []
        
        try:
            # Search for unread emails
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread -category:promotions -category:social',
                maxResults=MAX_RESULTS
            ).execute()
            
            messages = results.get('messages', [])
            new_emails = []
            
            for msg in messages:
                if msg['id'] not in self.processed_ids:
                    # Get full message details
                    message = self.service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='full'
                    ).execute()
                    
                    new_emails.append(message)
            
            if new_emails:
                logger.info(f"Found {len(new_emails)} new emails")
            
            return new_emails
            
        except HttpError as error:
            logger.error(f"Gmail API error: {error}")
            return []
        except Exception as e:
            logger.error(f"Error checking emails: {e}")
            return []

    def extract_email_data(self, message: Dict) -> Dict:
        """Email se required data extract karta hai."""
        headers = {h['name']: h['value'] for h in message['payload']['headers']}
        
        # Extract body
        body = ''
        if 'parts' in message['payload']:
            for part in message['payload']['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        break
        elif 'body' in message['payload']:
            if 'data' in message['payload']['body']:
                body = base64.urlsafe_b64decode(message['payload']['body']['data']).decode('utf-8')
        
        return {
            'id': message['id'],
            'from': headers.get('From', 'Unknown'),
            'to': headers.get('To', ''),
            'subject': headers.get('Subject', 'No Subject'),
            'date': headers.get('Date', ''),
            'snippet': message.get('snippet', ''),
            'body': body,
            'thread_id': message.get('threadId', '')
        }

    def classify_with_ai(self, email_data: Dict) -> Dict[str, Any]:
        """AI se email classify karwata hai."""
        if not self.classifier:
            # Fallback to keyword-based
            return self._keyword_classification(email_data)
        
        try:
            # Combine subject and body for classification
            text = f"{email_data['subject']}\n\n{email_data['body'][:500]}"
            return self.classifier.classify_complaint(text)
        except Exception as e:
            logger.error(f"AI classification error: {e}")
            return self._keyword_classification(email_data)

    def _keyword_classification(self, email_data: Dict) -> Dict[str, Any]:
        """Keyword-based fallback classification."""
        text = f"{email_data['subject']} {email_data['body']}".lower()
        
        categories = {
            'EMERGENCY': ['spark', 'fire', 'shock', 'dangerous', 'emergency'],
            'TECHNICAL': ['no power', 'outage', 'transformer', 'fault'],
            'BILLING': ['bill', 'overbilling', 'meter', 'payment'],
            'GENERAL': ['inquiry', 'information', 'new connection']
        }
        
        for category, keywords in categories.items():
            for keyword in keywords:
                if keyword in text:
                    return {
                        'category': category,
                        'priority': 'CRITICAL' if category == 'EMERGENCY' else 'HIGH',
                        'sentiment': 'negative',
                        'urgency_score': 80,
                        'summary': email_data['subject'],
                        'matched_keyword': keyword
                    }
        
        return {
            'category': 'GENERAL',
            'priority': 'LOW',
            'sentiment': 'neutral',
            'urgency_score': 30,
            'summary': email_data['subject'],
            'matched_keyword': 'general'
        }

    def create_complaint_file(self, email_data: Dict, classification: Dict) -> Optional[Path]:
        """Email ko complaint file mein convert karta hai."""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            email_id = f"Gmail_{email_data['id']}"
            filename = f"COMPLAINT_{email_id}_{timestamp}.md"
            dest_path = self.needs_action / filename
            
            # Generate AI response draft with dynamic complaint number
            response_draft = ""
            complaint_number = ""
            
            # Generate dynamic complaint number
            try:
                from complaint_number import generate_complaint_number
                complaint_number = generate_complaint_number(category=classification['category'])
            except Exception as e:
                logger.warning(f"Could not generate complaint number: {e}")
                complaint_number = email_id
            
            # Generate AI response draft
            if self.classifier:
                try:
                    response_draft = self.classifier.generate_response_draft(
                        classification, 
                        complaint_number=complaint_number
                    )
                except Exception as e:
                    logger.error(f"Error generating response draft: {e}")
                    response_draft = "<!-- AI response generation failed -->"
            
            # Show interactive approval prompt in terminal
            print("\n" + "=" * 70)
            print("📧 NEW GMAIL COMPLAINT RECEIVED!")
            print("=" * 70)
            print(f"\n📋 From: {email_data['from']}")
            print(f"📝 Subject: {email_data['subject']}")
            print(f"🏷️  Category: {classification['category']}")
            print(f"⚡ Priority: {classification['priority']}")
            print(f"📊 Sentiment: {classification.get('sentiment', 'neutral')}")
            print(f"🔥 Urgency: {classification.get('urgency_score', 50)}/100")
            print(f"🔖 Complaint Number: {complaint_number}")
            print("\n" + "-" * 70)
            print("📄 AI-GENERATED RESPONSE DRAFT:")
            print("-" * 70)
            print(response_draft[:500] + "..." if len(response_draft) > 500 else response_draft)
            print("\n" + "-" * 70)
            print("\n🤔 WHAT DO YOU WANT TO DO?")
            print("-" * 70)
            print("  [A] Approve & Send Email")
            print("  [R] Reject (Delete complaint)")
            print("  [S] Save for Manual Review (Pending_Approval)")
            print("  [E] Edit Response Draft")
            print("-" * 70)
            
            while True:
                choice = input("\n✅ Enter your choice (A/R/S/E): ").strip().upper()
                
                if choice == 'A':
                    # Approve and send immediately
                    print("\n⏳ Sending email...")
                    try:
                        from email_mcp import EmailMCP
                        mcp = EmailMCP()
                        result = mcp.send_email(
                            to=email_data['from'].split('<')[-1].strip('>'),
                            subject=f"Re: {email_data['subject']}",
                            body=response_draft,
                            html=False
                        )
                        if result['status'] == 'success':
                            print(f"\n✅ EMAIL SENT SUCCESSFULLY!")
                            print(f"📧 To: {email_data['from']}")
                            print(f"📝 Subject: Re: {email_data['subject']}")
                            print(f"🔖 Complaint: {complaint_number}")
                            # Move to Done folder
                            done_path = self.vault_path / 'Done' / filename
                            dest_path.rename(done_path)
                            print(f"✅ Complaint moved to Done/")
                        else:
                            print(f"❌ Email send failed: {result.get('error')}")
                            # Save to Pending_Approval
                            pending_path = self.vault_path / 'Pending_Approval' / filename
                            dest_path.rename(pending_path)
                    except Exception as e:
                        print(f"❌ Error: {e}")
                        # Save to Pending_Approval
                        pending_path = self.vault_path / 'Pending_Approval' / filename
                        dest_path.rename(pending_path)
                    break
                    
                elif choice == 'R':
                    # Reject
                    confirm = input("\n⚠️  Are you sure you want to REJECT this complaint? (y/n): ").strip().lower()
                    if confirm == 'y':
                        print("\n❌ Complaint REJECTED and deleted.")
                        dest_path.unlink()  # Delete file
                    else:
                        print("\n✅ Rejection cancelled.")
                    break
                    
                elif choice == 'S':
                    # Save for manual review
                    print("\n💾 Saving to Pending_Approval for manual review...")
                    pending_path = self.vault_path / 'Pending_Approval' / f"AUTO_ACK_{email_data['id']}.md"
                    
                    # Create approval file with full draft
                    approval_content = f"""---
type: auto_acknowledgment
email_id: {email_data['id']}
to: {email_data['from']}
subject: Re: {email_data['subject']}
created: {datetime.now().isoformat()}
complaint_number: {complaint_number}
status: pending_approval
---

# Auto-Acknowledgment Ready for Approval

## Customer Email
**From:** {email_data['from']}
**Subject:** {email_data['subject']}

## AI Response Draft:
{response_draft}

---
Move this file to /Approved to send the email.
Move to /Rejected to discard.
"""
                    pending_path.write_text(approval_content, encoding='utf-8')
                    dest_path.unlink()  # Delete original complaint file
                    print(f"✅ Saved to: {pending_path}")
                    break
                    
                elif choice == 'E':
                    # Edit response draft
                    print("\n✏️  Opening response draft in editor...")
                    print("(Edit the file, save it, then choose action)")
                    edit_file = self.vault_path / 'Pending_Approval' / f"EDIT_DRAFT_{email_data['id']}.txt"
                    
                    # Write just the draft (simple text file)
                    edit_file.write_text(response_draft, encoding='utf-8')
                    os.system(f'notepad "{edit_file}"')
                    
                    # Wait a moment for file to be fully saved
                    time.sleep(0.5)
                    
                    # Read the edited draft
                    edited_draft = edit_file.read_text(encoding='utf-8').strip()
                    
                    print("\n✅ Draft edited!")
                    print("\n📄 EDITED DRAFT:")
                    print("-" * 70)
                    print(edited_draft)
                    print("-" * 70)
                    print(f"\n📝 Content length: {len(edited_draft)} characters")
                    print("\n✅ Draft saved. You can now choose action again.")
                    
                    # Now show the prompt again with edited draft
                    print("\n" + "=" * 70)
                    print("🤔 WHAT DO YOU WANT TO DO?")
                    print("=" * 70)
                    print("  [A] Approve & Send Email (With Edited Content)")
                    print("  [R] Reject (Delete complaint)")
                    print("  [S] Save for Manual Review (Pending_Approval)")
                    print("  [E] Edit Again")
                    print("-" * 70)
                    
                    while True:
                        new_choice = input("\n✅ Enter your choice (A/R/S/E): ").strip().upper()
                        if new_choice in ['A', 'R', 'S', 'E']:
                            break
                    
                    # Process with edited draft
                    if new_choice == 'A':
                        print("\n⏳ Sending edited email...")
                        print(f"📝 Sending {len(edited_draft)} characters")
                        print(f"📄 First 100 chars: {edited_draft[:100]}...")
                        try:
                            from email_mcp import EmailMCP
                            mcp = EmailMCP()
                            result = mcp.send_email(
                                to=email_data['from'].split('<')[-1].strip('>'),
                                subject=f"Re: {email_data['subject']}",
                                body=edited_draft,  # Use edited draft!
                                html=False
                            )
                            if result['status'] == 'success':
                                print(f"\n✅ EMAIL SENT SUCCESSFULLY! (Edited content)")
                                print(f"📧 To: {email_data['from']}")
                                print(f"📝 Subject: Re: {email_data['subject']}")
                                print(f"🔖 Complaint: {complaint_number}")
                                # Move to Done folder
                                done_path = self.vault_path / 'Done' / filename
                                try:
                                    if dest_path.exists():
                                        dest_path.rename(done_path)
                                        print(f"📁 Moved to Done/")
                                    else:
                                        # Create new file in Done
                                        done_path.write_text(f"""---
type: gmail
number: {complaint_number}
from: {email_data['from']}
subject: {email_data['subject']}
status: resolved
---

# Resolved Gmail Complaint

## Message
{email_data['subject']}

## Reply Sent (Edited)
{edited_draft}
""", encoding='utf-8')
                                        print(f"📁 Saved to Done/")
                                except Exception as e:
                                    print(f"⚠️  File move warning: {e}")
                                    print(f"📁 Email sent, file logged")
                            else:
                                print(f"❌ Email send failed: {result.get('error')}")
                                # Save to Pending_Approval
                                pending_path = self.vault_path / 'Pending_Approval' / filename
                                try:
                                    if dest_path.exists():
                                        dest_path.rename(pending_path)
                                except:
                                    pass
                        except Exception as e:
                            print(f"❌ Error: {e}")
                            # Save to Pending_Approval
                            pending_path = self.vault_path / 'Pending_Approval' / filename
                            try:
                                if dest_path.exists():
                                    dest_path.rename(pending_path)
                            except:
                                pass
                        break
                    
                else:
                    print("\n❌ Invalid choice. Please enter A, R, S, or E.")
            
            print("=" * 70 + "\n")
            
            # Mark as processed
            self.processed_ids.add(email_data['id'])
            
            # Update dashboard
            self.update_dashboard(dest_path if dest_path.exists() else pending_path if 'pending_path' in locals() else None)
            
            return dest_path if dest_path.exists() else pending_path if 'pending_path' in locals() else None

        except Exception as e:
            logger.error(f"Error creating complaint file: {e}")
            return None

    def _send_auto_acknowledgment(self, email_data: Dict, classification: Dict):
        """Auto acknowledgment email bhejta hai (HITL)."""
        try:
            # Create approval file for sending email
            pending_approval = self.vault_path / 'Pending_Approval'
            pending_approval.mkdir(parents=True, exist_ok=True)
            
            approval_file = pending_approval / f"AUTO_ACK_{email_data['id']}.md"
            approval_file.write_text(f"""---
type: auto_acknowledgment
email_id: {email_data['id']}
to: {email_data['from']}
subject: Re: {email_data['subject']}
created: {datetime.now().isoformat()}
status: pending_approval
---

# Auto-Acknowledgment Ready

This acknowledgment email is ready to send.

## To: {email_data['from']}
## Subject: Re: {email_data['subject']}

## Message:
Dear Valued Customer,

Thank you for contacting K-Electric. We have received your complaint and assigned it reference number: {email_data['id']}

**Category:** {classification['category']}
**Priority:** {classification['priority']}

Our team will respond within 24 hours.

Best regards,
K-Electric Customer Support

---
Move this file to /Approved to send the email.
""")
            logger.info(f"Auto-acknowledgment created for approval: {approval_file.name}")
            
        except Exception as e:
            logger.error(f"Error creating auto-acknowledgment: {e}")

    def update_dashboard(self, complaint_file: Path):
        """Dashboard.md ko update karta hai."""
        try:
            dashboard_path = self.vault_path / 'Dashboard.md'
            
            if not dashboard_path.exists():
                logger.warning("Dashboard.md not found!")
                return
            
            # Count complaints
            pending_count = len(list(self.needs_action.glob('COMPLAINT_*.md')))
            
            # Read current dashboard
            content = dashboard_path.read_text(encoding='utf-8')
            
            # Update pending count
            if '{{pending_count}}' in content:
                content = content.replace('{{pending_count}}', str(pending_count))
            
            # Add activity log entry
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
            complaint_name = complaint_file.stem
            activity_entry = f"- [{timestamp}] New email complaint received: {complaint_name}\n"
            
            # Find Recent Activity section
            if '## Recent Activity' in content:
                lines = content.split('\n')
                new_lines = []
                for i, line in enumerate(lines):
                    new_lines.append(line)
                    if line == '## Recent Activity':
                        new_lines.append(activity_entry)
                content = '\n'.join(new_lines)
            
            # Write updated dashboard
            dashboard_path.write_text(content, encoding='utf-8')
            logger.info("[OK] Dashboard updated")
            
        except Exception as e:
            logger.error(f"Error updating dashboard: {e}")

    def mark_email_as_read(self, email_id: str):
        """Email ko read mark karta hai."""
        try:
            if self.service:
                self.service.users().messages().modify(
                    userId='me',
                    id=email_id,
                    body={'removeLabelIds': ['UNREAD']}
                ).execute()
                logger.info(f"Marked email {email_id} as read")
        except Exception as e:
            logger.error(f"Error marking email as read: {e}")

    def run(self):
        """Main watcher loop."""
        logger.info("=" * 60)
        logger.info("K-Electric Gmail Watcher (Silver Tier) starting...")
        logger.info("=" * 60)
        logger.info(f"Vault Path: {self.vault_path}")
        logger.info(f"Check Interval: {CHECK_INTERVAL} seconds")
        logger.info(f"Auto-Acknowledge: {AUTO_ACKNOWLEDGE}")
        logger.info(f"AI Classifier: {'Enabled' if self.classifier else 'Disabled'}")
        logger.info("=" * 60)

        # Ensure folders exist
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.done.mkdir(parents=True, exist_ok=True)

        if not self.service:
            logger.error("Gmail service not available. Run gmail_setup.py first!")
            logger.info("Watcher will retry every 5 minutes...")
        
        logger.info("Press Ctrl+C to stop")
        print()

        try:
            while True:
                if self.service:
                    # Check for new emails
                    new_emails = self.check_for_new_emails()
                    
                    for email in new_emails:
                        # Extract email data
                        email_data = self.extract_email_data(email)
                        
                        # Classify with AI
                        classification = self.classify_with_ai(email_data)
                        
                        # Create complaint file
                        complaint_file = self.create_complaint_file(email_data, classification)
                        
                        if complaint_file:
                            # Mark email as read
                            self.mark_email_as_read(email_data['id'])
                            logger.info(f"[OK] Processed email from: {email_data['from']}")
                
                # Wait for next check
                time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            logger.info("\nWatcher stopped by user")
        except Exception as e:
            logger.error(f"Watcher error: {e}")
            sys.exit(1)


def main():
    """Main entry point."""
    print()
    print("=" * 60)
    print("K-ELECTRIC AI EMPLOYEE - Gmail Watcher")
    print("=" * 60)
    print()
    print("Silver Tier Features:")
    print("  ✓ AI-powered classification (Gemini)")
    print("  ✓ Auto-acknowledgment drafts")
    print("  ✓ HITL approval workflow")
    print()
    print(f"Vault: {VAULT_PATH}")
    print(f"Check Interval: {CHECK_INTERVAL}s")
    print()
    print("Starting Gmail Watcher...")
    print("=" * 60)
    print()

    watcher = GmailWatcher()
    watcher.run()


if __name__ == '__main__':
    main()
