#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K-Electric Complaint Watcher - Filesystem Version

Simple watcher that monitors a drop folder for new complaint files.
No Gmail API needed - perfect for demo and testing.

Usage:
    python complaint_watcher.py
"""

import os
import sys
import time
import logging
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from typing import Optional, List, Dict

# Load environment variables
load_dotenv()

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', '../KE_AI_Vault')).resolve()
CHECK_INTERVAL = int(os.getenv('CHECK_INTERVAL', '30'))
DROP_FOLDER = Path(os.getenv('DROP_FOLDER', '../complaints_drop')).resolve()

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent / 'watcher.log')
    ]
)
logger = logging.getLogger(__name__)

# Complaint classification keywords
COMPLAINT_CATEGORIES = {
    'emergency': {
        'keywords': ['spark', 'fire', 'shock', 'dangerous', 'emergency', 'burning', 'smoke', 'electrocution', 'urgent', 'life'],
        'priority': 'CRITICAL'
    },
    'technical': {
        'keywords': ['no power', 'outage', 'transformer', 'wire', 'fault', 'trip', 'breaker', 'voltage', 'flickering', 'load shedding', 'electricity'],
        'priority': 'HIGH'
    },
    'billing': {
        'keywords': ['bill', 'overbilling', 'meter reading', 'amount', 'payment', 'invoice', 'charges', 'expensive', 'cost'],
        'priority': 'MEDIUM'
    },
    'general': {
        'keywords': ['inquiry', 'information', 'office timing', 'contact', 'address', 'new connection', 'procedure'],
        'priority': 'LOW'
    }
}


class FilesystemWatcher:
    """Filesystem se complaints monitor karne wala watcher."""
    
    def __init__(self):
        self.vault_path = VAULT_PATH
        self.needs_action = self.vault_path / 'Needs_Action'
        self.drop_folder = DROP_FOLDER
        self.processed_files = set()
        
        # Load already processed files
        self._load_processed_files()
        
    def _load_processed_files(self):
        """Purani processed files load karta hai."""
        if self.needs_action.exists():
            for file in self.needs_action.glob('COMPLAINT_*.md'):
                self.processed_files.add(file.name)
        
        logger.info(f"Loaded {len(self.processed_files)} already processed files")
    
    def classify_complaint(self, content: str) -> Dict:
        """Content ko classify karta hai based on keywords."""
        text = content.lower()
        
        for category, config in COMPLAINT_CATEGORIES.items():
            for keyword in config['keywords']:
                if keyword in text:
                    return {
                        'category': category.upper(),
                        'priority': config['priority'],
                        'matched_keyword': keyword
                    }
        
        # Default classification
        return {
            'category': 'GENERAL',
            'priority': 'LOW',
            'matched_keyword': None
        }
    
    def check_drop_folder(self) -> List[Path]:
        """Drop folder mein new files check karta hai."""
        if not self.drop_folder.exists():
            return []
        
        new_files = []
        for file in self.drop_folder.glob('*.txt'):
            if file.name not in self.processed_files:
                new_files.append(file)
        
        if new_files:
            logger.info(f"Found {len(new_files)} new files in drop folder")
        
        return new_files
    
    def process_complaint_file(self, filepath: Path) -> Optional[Path]:
        """Complaint file process karke vault mein save karta hai."""
        try:
            # Read content with encoding fallback (handle UTF-8 BOM)
            try:
                # utf-8-sig automatically strips BOM
                content = filepath.read_text(encoding='utf-8-sig')
            except UnicodeDecodeError:
                try:
                    # Try with latin-1 if UTF-8 fails
                    content = filepath.read_text(encoding='latin-1')
                except Exception:
                    # Last resort: read as bytes and decode
                    content = filepath.read_bytes().decode('utf-8', errors='ignore')
            
            # Strip any remaining BOM characters
            if content.startswith('\ufeff'):
                content = content[1:]

            # Classify the complaint
            classification = self.classify_complaint(content)

            # Generate dynamic complaint number (Gold Tier)
            try:
                from complaint_number import generate_complaint_number
                complaint_number = generate_complaint_number(category=classification['category'])
            except Exception as e:
                logger.warning(f"Could not generate complaint number: {e}")
                complaint_number = f"FILE_{filepath.stem}"

            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            email_id = complaint_number  # Use dynamic complaint number
            filename = f"COMPLAINT_{email_id}_{timestamp}.md"
            dest_path = self.needs_action / filename

            # Extract first line as subject (or use filename)
            first_line = content.split('\n')[0].strip()
            subject = first_line if len(first_line) < 100 else f"Complaint from {filepath.stem}"

            # Generate AI response draft (Gold Tier)
            response_draft = ""
            try:
                from ai_classifier import GeminiClassifier
                classifier = GeminiClassifier()
                response_draft = classifier.generate_response_draft(
                    classification, 
                    complaint_number=complaint_number
                )
            except Exception as e:
                logger.warning(f"Could not generate response draft: {e}")
                response_draft = "<!-- AI response generation failed -->"

            # Create markdown content
            md_content = f"""---
type: complaint
email_id: {email_id}
complaint_number: {complaint_number}
from: drop-folder
subject: {subject}
received: {datetime.now().strftime('%Y-%m-%d %H:%M')}
category: {classification['category']}
priority: {classification['priority']}
matched_keyword: {classification['matched_keyword'] or 'N/A'}
status: pending
urgency_score: {classification.get('urgency_score', 50)}
sentiment: {classification.get('sentiment', 'neutral')}
---

# Complaint Details

## Customer Information
- **From:** drop-folder
- **Received:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
- **Complaint Number:** {complaint_number}

## Complaint Summary
- **Category:** {classification['category']}
- **Priority:** {classification['priority']}
- **Matched Keyword:** {classification['matched_keyword'] or 'None'}
- **Urgency Score:** {classification.get('urgency_score', 50)}/100
- **Sentiment:** {classification.get('sentiment', 'neutral')}

## Subject
{subject}

## Content
{content}

## AI Analysis
- **Summary:** {classification.get('summary', 'N/A')}
- **Requires Immediate Action:** {classification.get('requires_immediate_action', False)}
- **Escalate to Human:** {classification.get('escalate_to_human', False)}

## AI Response Draft
<!-- Auto-generated response -->

{response_draft}

## Suggested Actions
- [ ] Review complaint details
- [ ] Approve and send response
- [ ] Generate complaint number
- [ ] Send acknowledgment to customer
- [ ] Escalate if needed

## Resolution
<!-- Add resolution details here -->

---
*Created by Complaint Watcher v0.3 (Gold Tier)*
*Dynamic Complaint Number: {complaint_number}*
"""

            # Write to vault
            dest_path.write_text(md_content, encoding='utf-8')
            logger.info(f"[OK] Created complaint file: {filename}")
            
            # Mark as processed
            self.processed_files.add(filepath.name)
            
            # Update dashboard
            self.update_dashboard(dest_path)
            
            return dest_path
            
        except Exception as e:
            logger.error(f"Error processing file {filepath}: {e}")
            return None
    
    def update_dashboard(self, complaint_file: Path):
        """Dashboard.md ko update karta hai with new complaint count."""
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
            activity_entry = f"- [{timestamp}] New complaint received: {complaint_name}\n"
            
            # Find Recent Activity section and add entry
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
    
    def run(self):
        """Main watcher loop."""
        logger.info("=" * 60)
        logger.info("K-Electric Complaint Watcher (Filesystem) starting...")
        logger.info("=" * 60)
        logger.info(f"Vault Path: {self.vault_path}")
        logger.info(f"Drop Folder: {self.drop_folder}")
        logger.info(f"Check Interval: {CHECK_INTERVAL} seconds")
        logger.info("=" * 60)
        
        # Ensure folders exist
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.drop_folder.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Drop folder created: {self.drop_folder}")
        logger.info("Place .txt files in drop folder to create complaints")
        logger.info("Press Ctrl+C to stop")
        print()
        
        try:
            while True:
                # Check drop folder
                new_files = self.check_drop_folder()
                
                for filepath in new_files:
                    # Process file
                    complaint_file = self.process_complaint_file(filepath)
                    
                    if complaint_file:
                        logger.info(f"[OK] Processed: {filepath.name}")
                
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
    print("K-ELECTRIC AI EMPLOYEE - Complaint Watcher")
    print("=" * 60)
    print()
    print("This watcher monitors a drop folder for new complaints.")
    print()
    print(f"Drop Folder: {DROP_FOLDER}")
    print(f"Vault: {VAULT_PATH}")
    print()
    print("To test:")
    print(f"1. Create a .txt file in: {DROP_FOLDER}")
    print("2. Write complaint text in the file")
    print(f"3. Wait {CHECK_INTERVAL} seconds")
    print("4. Check the Dashboard at: http://localhost:3000")
    print()
    print("Starting watcher...")
    print("=" * 60)
    print()
    
    watcher = FilesystemWatcher()
    watcher.run()


if __name__ == '__main__':
    main()
