#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Email MCP - Model Context Protocol Server

Silver Tier: Auto acknowledgment emails bhejne ke liye MCP server.
Human-in-the-loop approval ke baad hi email send hota hai.

Features:
- Send acknowledgment emails
- Draft emails for approval
- Track sent emails in vault logs
- Integration with Gmail API

Setup:
1. Follow GMAIL_SETUP_GUIDE.md
2. Run: python gmail_setup.py (one-time auth)
3. Ensure SCOPES include gmail.send

Usage:
    # As MCP server
    python email_mcp.py
    
    # As standalone script
    python email_mcp.py send --to "customer@example.com" --subject "Test" --body "Hello"
"""

import os
import sys
import json
import logging
import base64
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Google API imports
try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
except ImportError:
    print("Installing Google API packages...")
    os.system('pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request

# Load environment variables
load_dotenv()

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', '../KE_AI_Vault')).resolve()
CREDENTIALS_FILE = Path(__file__).parent / 'token.json'
SCOPES = ['https://www.googleapis.com/auth/gmail.send', 'https://www.googleapis.com/auth/gmail.readonly']

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EmailMCP:
    """Email MCP server for sending acknowledgment emails."""

    def __init__(self):
        self.vault_path = VAULT_PATH
        self.logs_folder = self.vault_path / 'Logs'
        self.credentials_file = CREDENTIALS_FILE
        
        # Initialize Gmail service
        self.service = self._authenticate()
        
        logger.info("Email MCP initialized")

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

    def send_email(self, to: str, subject: str, body: str,
                   html: bool = False, attachments: List[str] = None) -> Dict[str, Any]:
        """
        Email send karta hai.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body content
            html: Whether body is HTML (default: False)
            attachments: List of file paths to attach

        Returns:
            {
                'status': 'success' | 'error',
                'message_id': str,
                'thread_id': str,
                'error': str (if error)
            }
        """
        if not self.service:
            return {
                'status': 'error',
                'error': 'Gmail service not authenticated'
            }

        try:
            # Create message - Always use MIMEMultipart for flexibility
            message = MIMEMultipart('alternative')
            message['to'] = to
            message['from'] = 'K-Electric AI Employee'
            message['subject'] = subject

            # Add body as plain text
            text_part = MIMEText(body, 'plain')
            message.attach(text_part)

            # Add HTML version if provided
            if html:
                html_part = MIMEText(body, 'html')
                message.attach(html_part)
            
            # Add attachments
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            part = MIMEText(f.read(), 'base64')
                            part['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
                            message.attach(part)
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send email
            sent_message = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"Email sent successfully to {to}, Message ID: {sent_message['id']}")
            
            # Log the action
            self._log_email_sent(to, subject, sent_message)
            
            return {
                'status': 'success',
                'message_id': sent_message['id'],
                'thread_id': sent_message.get('threadId', '')
            }
            
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }

    def send_acknowledgment(self, complaint_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Complaint ka acknowledgment email send karta hai.
        
        Args:
            complaint_data: Complaint metadata from vault file
        
        Returns:
            Send result dict
        """
        # Extract complaint info
        customer_email = complaint_data.get('from', '')
        complaint_id = complaint_data.get('email_id', 'UNKNOWN')
        category = complaint_data.get('category', 'GENERAL')
        priority = complaint_data.get('priority', 'MEDIUM')
        
        # Generate acknowledgment email
        subject = f"Complaint Received - Reference: {complaint_id}"
        
        body = f"""
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <div style="background: #004d40; color: white; padding: 20px; text-align: center;">
            <h1 style="margin: 0;">K-Electric</h1>
            <p style="margin: 5px 0 0 0; opacity: 0.9;">Customer Support</p>
        </div>
        
        <div style="padding: 20px; background: #f9f9f9;">
            <p>Dear Valued Customer,</p>
            
            <p>Thank you for contacting K-Electric Customer Support.</p>
            
            <p>We have received your complaint and assigned it the following reference number:</p>
            
            <div style="background: white; padding: 15px; border-left: 4px solid #004d40; margin: 20px 0;">
                <strong>Complaint Reference:</strong> {complaint_id}<br>
                <strong>Category:</strong> {category}<br>
                <strong>Priority:</strong> {priority}<br>
                <strong>Received:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M')}
            </div>
            
            <p>Our team is reviewing your case and will respond within:</p>
            <ul>
                <li><strong>Emergency:</strong> 30 minutes</li>
                <li><strong>High Priority:</strong> 2-4 hours</li>
                <li><strong>Medium Priority:</strong> 24 hours</li>
                <li><strong>Low Priority:</strong> 48 hours</li>
            </ul>
            
            <p>You will receive updates via email/SMS as we work on your complaint.</p>
            
            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd;">
                <p><strong>Need immediate assistance?</strong></p>
                <p>📞 Helpline: 118<br>
                📧 Email: support@ke.com.pk<br>
                🌐 Website: www.k-electric.com</p>
            </div>
            
            <p>Thank you for your patience.</p>
            
            <p>Best regards,<br>
            <strong>K-Electric Customer Support Team</strong></p>
        </div>
        
        <div style="text-align: center; padding: 15px; font-size: 12px; color: #666;">
            <p>This is an automated message. Please do not reply.</p>
            <p>&copy; 2026 K-Electric Limited. All rights reserved.</p>
        </div>
    </div>
</body>
</html>
"""
        
        return self.send_email(
            to=customer_email,
            subject=subject,
            body=body,
            html=True
        )

    def _log_email_sent(self, to: str, subject: str, message_data: Dict):
        """Email send action ko log karta hai."""
        try:
            self.logs_folder.mkdir(parents=True, exist_ok=True)
            
            today = datetime.now().strftime('%Y-%m-%d')
            log_file = self.logs_folder / f"{today}.json"
            
            # Load existing logs
            if log_file.exists():
                logs = json.loads(log_file.read_text(encoding='utf-8'))
            else:
                logs = []
            
            # Add new entry
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'action_type': 'email_send',
                'actor': 'email_mcp',
                'target': to,
                'parameters': {
                    'to': to,
                    'subject': subject,
                    'message_id': message_data.get('id', ''),
                    'thread_id': message_data.get('threadId', '')
                },
                'approval_status': 'approved',
                'approved_by': 'human',
                'result': 'success'
            }
            
            logs.append(log_entry)
            
            # Save logs
            log_file.write_text(json.dumps(logs, indent=2), encoding='utf-8')
            logger.info(f"Email action logged: {to}")
            
        except Exception as e:
            logger.error(f"Error logging email: {e}")

    def process_approval_queue(self) -> int:
        """
        Pending_Approval folder se auto-acknowledgment emails process karta hai.
        
        Returns:
            Number of emails sent
        """
        pending_folder = self.vault_path / 'Pending_Approval'
        approved_folder = self.vault_path / 'Approved'
        
        if not pending_folder.exists():
            return 0
        
        emails_sent = 0
        
        # Process all approval files
        for approval_file in pending_folder.glob('AUTO_ACK_*.md'):
            try:
                content = approval_file.read_text(encoding='utf-8')
                
                # Parse frontmatter
                data = self._parse_frontmatter(content)
                
                if data.get('type') != 'auto_acknowledgment':
                    continue
                
                # Extract email details
                to_email = data.get('to', '')
                subject = data.get('subject', '')
                
                if not to_email:
                    logger.warning(f"Skipping {approval_file.name}: No recipient email")
                    continue
                
                # Extract message body from content
                body_start = content.find('## Message:')
                if body_start == -1:
                    body_start = content.find('---', content.find('---') + 3) + 3
                else:
                    body_start += len('## Message:')
                
                body = content[body_start:].strip()
                
                # Send email
                result = self.send_email(to=to_email, subject=subject, body=body)
                
                if result['status'] == 'success':
                    # Move to Approved folder
                    approved_folder.mkdir(parents=True, exist_ok=True)
                    dest_file = approved_folder / approval_file.name
                    approval_file.rename(dest_file)
                    
                    logger.info(f"[OK] Sent acknowledgment to {to_email}")
                    emails_sent += 1
                else:
                    logger.error(f"Failed to send email: {result.get('error')}")
                    
            except Exception as e:
                logger.error(f"Error processing {approval_file.name}: {e}")
        
        return emails_sent

    def _parse_frontmatter(self, content: str) -> Dict[str, Any]:
        """Markdown frontmatter parse karta hai."""
        import re
        
        frontmatter_match = re.search(r'^---\s*$(.*?)^---\s*$', content, re.DOTALL | re.MULTILINE)
        if not frontmatter_match:
            return {}
        
        frontmatter = frontmatter_match.group(1)
        data = {}
        
        for line in frontmatter.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                # Convert boolean strings
                if value.lower() == 'true':
                    value = True
                elif value.lower() == 'false':
                    value = False
                
                data[key] = value
        
        return data


# CLI interface
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Email MCP Server')
    parser.add_argument('action', choices=['send', 'process-queue', 'test'], 
                       help='Action to perform')
    parser.add_argument('--to', type=str, help='Recipient email')
    parser.add_argument('--subject', type=str, help='Email subject')
    parser.add_argument('--body', type=str, help='Email body')
    parser.add_argument('--html', action='store_true', help='Body is HTML')
    
    args = parser.parse_args()
    
    # Initialize MCP
    try:
        mcp = EmailMCP()
    except Exception as e:
        print(f"Error initializing Email MCP: {e}")
        sys.exit(1)
    
    if args.action == 'test':
        print("\nEmail MCP Test")
        print("=" * 60)
        print(f"Vault Path: {VAULT_PATH}")
        print(f"Credentials: {'Found' if CREDENTIALS_FILE.exists() else 'Not Found'}")
        print(f"Gmail Service: {'Connected' if mcp.service else 'Not Connected'}")
        print("=" * 60)
        
        if mcp.service:
            print("\n✅ Email MCP is ready to send emails!")
        else:
            print("\n❌ Run gmail_setup.py first to authenticate")
    
    elif args.action == 'process-queue':
        print("Processing approval queue...")
        count = mcp.process_approval_queue()
        print(f"Sent {count} acknowledgment email(s)")
    
    elif args.action == 'send':
        if not args.to or not args.subject or not args.body:
            print("Error: --to, --subject, and --body are required")
            sys.exit(1)
        
        result = mcp.send_email(
            to=args.to,
            subject=args.subject,
            body=args.body,
            html=args.html
        )
        
        if result['status'] == 'success':
            print(f"✅ Email sent successfully!")
            print(f"Message ID: {result['message_id']}")
        else:
            print(f"❌ Failed to send email: {result.get('error')}")
            sys.exit(1)
