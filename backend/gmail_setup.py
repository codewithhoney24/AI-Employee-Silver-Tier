#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gmail OAuth2 Setup Script

Silver Tier: Gmail API ke liye OAuth2 credentials setup karta hai.
One-time setup - token.json file create hota hai.

Requirements:
    pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib

Usage:
    python gmail_setup.py
"""

import os
import sys
import logging
from pathlib import Path

# Google API imports
try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
except ImportError:
    print("Installing required packages...")
    os.system('pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

# Configuration
SCOPES =  [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.send'
]
CREDENTIALS_FILE = Path(__file__).parent / 'credentials.json'
TOKEN_FILE = Path(__file__).parent / 'token.json'

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def setup_gmail_oauth():
    """Gmail OAuth2 setup karta hai."""
    print("\n" + "=" * 60)
    print("K-Electric AI Employee - Gmail OAuth2 Setup")
    print("=" * 60)
    print()
    
    # Check if credentials.json exists
    if not CREDENTIALS_FILE.exists():
        print("❌ Error: credentials.json not found!")
        print()
        print("To get credentials.json:")
        print("1. Visit: https://console.cloud.google.com/")
        print("2. Create new project or select existing")
        print("3. Enable Gmail API")
        print("4. Create OAuth 2.0 Client ID (Desktop app)")
        print("5. Download credentials.json")
        print("6. Place it in: backend\\credentials.json")
        print()
        return False
    
    print("✓ credentials.json found")
    
    # Check if token.json already exists
    if TOKEN_FILE.exists():
        print("✓ token.json already exists")
        print()
        response = input("Do you want to refresh token? (y/n): ")
        if response.lower() != 'y':
            print("Setup already complete!")
            return True
        else:
            TOKEN_FILE.unlink()
            print("Old token deleted")
    
    print()
    print("Opening browser for Gmail authentication...")
    print()
    
    try:
        # Create OAuth flow
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE),
            SCOPES
        )
        
        # Run local server for OAuth callback
        creds = flow.run_local_server(
            port=8085,
            open_browser=True,
            success_message="Authentication successful! You can close this window.",
            authorization_prompt_message="Please visit this URL: {url}"
        )
        
        # Save token
        with open(TOKEN_FILE, 'w') as f:
            f.write(creds.to_json())
        
        print()
        print("=" * 60)
        print("✅ Gmail OAuth2 Setup Complete!")
        print("=" * 60)
        print()
        print("Token saved to: token.json")
        print()
        print("Next steps:")
        print("1. Edit backend\\.env")
        print("2. Set: ENABLE_GMAIL=true")
        print("3. Set: AUTO_ACKNOWLEDGE=false (for manual approval)")
        print("4. Run: python orchestrator.py run")
        print()
        
        return True
        
    except Exception as e:
        print()
        print("=" * 60)
        print(f"❌ Setup Failed: {e}")
        print("=" * 60)
        print()
        print("Troubleshooting:")
        print("1. Make sure credentials.json is valid")
        print("2. Check if Gmail API is enabled in Google Cloud Console")
        print("3. Try again with: python gmail_setup.py")
        print()
        return False


def test_gmail_connection():
    """Gmail connection test karta hai."""
    print("\n" + "=" * 60)
    print("Testing Gmail Connection...")
    print("=" * 60)
    print()
    
    if not TOKEN_FILE.exists():
        print("❌ token.json not found. Run setup first!")
        return False
    
    try:
        from googleapiclient.discovery import build
        
        # Load credentials
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        
        # Refresh if expired
        if creds.expired and creds.refresh_token:
            logger.info("Refreshing expired credentials...")
            creds.refresh(Request())
        
        # Build Gmail service
        service = build('gmail', 'v1', credentials=creds)
        
        # Get profile
        profile = service.users().getProfile(userId='me').execute()
        
        print()
        print("=" * 60)
        print("✅ Gmail Connection Successful!")
        print("=" * 60)
        print()
        print(f"Logged in as: {profile['emailAddress']}")
        print(f"Total messages: {profile['messagesTotal']}")
        print(f"Total threads: {profile['threadsTotal']}")
        print()
        
        return True
        
    except Exception as e:
        print()
        print("=" * 60)
        print(f"❌ Connection Test Failed: {e}")
        print("=" * 60)
        print()
        return False


def main():
    """Main entry point."""
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        # Test connection
        success = test_gmail_connection()
    else:
        # Run setup
        success = setup_gmail_oauth()
        
        if success:
            print()
            response = input("Do you want to test the connection? (y/n): ")
            if response.lower() == 'y':
                test_gmail_connection()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
