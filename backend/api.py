#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K-Electric AI Employee - FastAPI Backend

Vault data ko REST API provide karta hai taake Next.js dashboard
real-time data fetch kar sake.

Features:
- Vault se complaints read karna
- Dashboard metrics provide karna
- Complaint status update karna
- Audit logs manage karna

Usage:
    uvicorn api:app --reload --host 0.0.0.0 --port 8000
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Load environment variables
load_dotenv()

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', '../KE_AI_Vault')).resolve()
BACKEND_HOST = os.getenv('BACKEND_HOST', '0.0.0.0')
BACKEND_PORT = int(os.getenv('BACKEND_PORT', '8000'))

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="K-Electric AI Employee API",
    description="REST API for K-Electric Customer Support AI Employee",
    version="0.1.0"
)

# CORS middleware (for Next.js frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models
class Complaint(BaseModel):
    id: str
    filename: str
    from_email: str
    subject: str
    received: str
    category: str
    priority: str
    status: str
    filepath: str
    platform: Optional[str] = "file"
    sentiment: Optional[str] = "neutral"
    urgency_score: Optional[int] = 50


class DashboardMetrics(BaseModel):
    pending_count: int
    resolved_today: int
    emergency_count: int
    avg_response_time: str
    categories: Dict[str, Dict[str, int]]
    recent_activity: List[str]
    last_updated: str
    sources: Optional[Dict[str, int]] = {"gmail": 0, "whatsapp": 0, "file": 0}


class ComplaintAction(BaseModel):
    action: str = Field(..., description="Action to perform: resolve, approve, reject")
    notes: Optional[str] = None


# Helper functions
def parse_frontmatter(content: str) -> Dict[str, Any]:
    """Markdown file se frontmatter parse karta hai."""
    import re
    
    # Windows line endings ko handle karna
    content = content.replace('\r\n', '\n').replace('\r', '\n')
    
    # MULTILINE flag use karna for proper matching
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


def read_complaint_file(filepath: Path) -> Optional[Dict]:
    """Complaint markdown file read karta hai."""
    try:
        content = filepath.read_text(encoding='utf-8')
        frontmatter = parse_frontmatter(content)
        
        if not frontmatter:
            return None
        
        return {
            'metadata': frontmatter,
            'content': content,
            'filepath': str(filepath)
        }
    except Exception as e:
        logger.error(f"Error reading {filepath}: {e}")
        return None


def get_complaints_from_folder(folder: Path) -> List[Dict]:
    """Folder se saari complaints read karta hai."""
    complaints = []

    if not folder.exists():
        return complaints

    for file in folder.glob('COMPLAINT_*.md'):
        complaint_data = read_complaint_file(file)
        if complaint_data and complaint_data['metadata']:
            meta = complaint_data['metadata']
            
            # Determine platform from metadata or filename
            platform = "file"  # Default
            
            # Check for WhatsApp FIRST (more specific)
            if meta.get("type") == "whatsapp":
                platform = "whatsapp"
            elif "whatsapp" in meta.get("email_id", "").lower():
                platform = "whatsapp"
            elif "whatsapp" in meta.get("from", "").lower():
                platform = "whatsapp"
            # Check for Gmail
            elif meta.get("type") == "email":
                platform = "gmail"
            elif "gmail" in meta.get("email_id", "").lower():
                platform = "gmail"
            # Check explicit platform field
            elif meta.get("platform"):
                platform = meta.get("platform", "file")
            
            logger.debug(f"File: {file.name}, Type: {meta.get('type')}, Platform: {platform}")
            
            # Extract subject - try multiple fields
            subject = meta.get('subject', 'No Subject')
            if not subject or subject == 'No Subject':
                subject = meta.get('message', 'No Subject')
            if not subject or subject == 'No Subject':
                subject = file.stem  # Use filename as fallback
            
            # Extract received date - try multiple fields
            received = meta.get('received', '')
            if not received:
                received = meta.get('created', '')
            if not received:
                # Extract from filename
                try:
                    date_part = file.stem.split('_')[-2:]
                    if len(date_part) == 2:
                        received = f"{date_part[0]} {date_part[1]}"
                except:
                    received = datetime.now().strftime('%Y-%m-%d %H:%M')
            
            complaints.append({
                'id': meta.get('email_id', meta.get('complaint_number', file.stem)),
                'filename': file.name,
                'from_email': meta.get('from', meta.get('name', 'Unknown')),
                'subject': subject[:100],  # Limit length
                'received': received,
                'category': meta.get('category', 'GENERAL'),
                'priority': meta.get('priority', 'LOW'),
                'status': meta.get('status', 'pending'),
                'filepath': str(file),
                'platform': platform,
                'sentiment': meta.get('sentiment', 'neutral'),
                'urgency_score': int(meta.get('urgency_score', 50)) if meta.get('urgency_score') else 50
            })

    return complaints


# API Routes

@app.get("/")
async def root():
    """API health check."""
    return {
        "status": "healthy",
        "service": "K-Electric AI Employee API",
        "version": "0.1.0",
        "vault_path": str(VAULT_PATH)
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.get("/api/dashboard", response_model=DashboardMetrics)
async def get_dashboard():
    """Dashboard metrics return karta hai."""
    try:
        # Count complaints in different folders
        needs_action = VAULT_PATH / 'Needs_Action'
        done = VAULT_PATH / 'Done'

        pending_complaints = get_complaints_from_folder(needs_action)
        resolved_complaints = get_complaints_from_folder(done)

        # Calculate metrics
        pending_count = len(pending_complaints)

        # Count resolved today - Check filename date (most reliable)
        today = datetime.now().strftime('%Y%m%d')
        resolved_today = 0
        
        for c in resolved_complaints:
            filename = c.get('filename', '')
            received_date = c.get('received', '')
            
            # Method 1: Check filename for today's date (YYYYMMDD format)
            if today in filename:
                resolved_today += 1
            # Method 2: Check received date for today's date
            elif today in received_date.replace('-', ''):
                resolved_today += 1
            # Method 3: Check if status is resolved
            elif c.get('status') == 'resolved':
                resolved_today += 1

        logger.info(f"Resolved today count: {resolved_today} (checked {len(resolved_complaints)} files)")

        # Count emergencies
        emergency_count = sum(
            1 for c in pending_complaints
            if c.get('priority') == 'CRITICAL'
        )
        
        # Category breakdown
        categories = {
            'BILLING': {'pending': 0, 'resolved': 0},
            'TECHNICAL': {'pending': 0, 'resolved': 0},
            'EMERGENCY': {'pending': 0, 'resolved': 0},
            'GENERAL': {'pending': 0, 'resolved': 0}
        }
        
        for complaint in pending_complaints:
            cat = complaint.get('category', 'GENERAL')
            if cat in categories:
                categories[cat]['pending'] += 1
        
        for complaint in resolved_complaints:
            cat = complaint.get('category', 'GENERAL')
            if cat in categories:
                categories[cat]['resolved'] += 1
        
        # Recent activity (from Dashboard.md if exists)
        dashboard_path = VAULT_PATH / 'Dashboard.md'
        recent_activity = []
        
        if dashboard_path.exists():
            content = dashboard_path.read_text(encoding='utf-8')
            # Extract activity items (simple parsing)
            for line in content.split('\n'):
                if line.strip().startswith('- [') and ']' in line:
                    recent_activity.append(line.strip())
        
        # Calculate average response time (placeholder)
        avg_response_time = "2.5 hours"  # TODO: Calculate from actual data

        # Calculate sources breakdown (Silver Tier)
        sources = {"gmail": 0, "whatsapp": 0, "file": 0}
        for complaint in pending_complaints:
            platform = complaint.get('platform', 'file')
            if platform in sources:
                sources[platform] += 1

        return DashboardMetrics(
            pending_count=pending_count,
            resolved_today=resolved_today,
            emergency_count=emergency_count,
            avg_response_time=avg_response_time,
            categories=categories,
            recent_activity=recent_activity[-10:],  # Last 10 activities
            last_updated=datetime.now().isoformat(),
            sources=sources
        )
        
    except Exception as e:
        logger.error(f"Error getting dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/complaints", response_model=List[Complaint])
async def get_complaints(
    status: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50
):
    """Complaints list return karta hai with optional filters."""
    try:
        needs_action = VAULT_PATH / 'Needs_Action'
        done = VAULT_PATH / 'Done'
        
        all_complaints = []
        
        # Get pending complaints
        if status is None or status == 'pending':
            all_complaints.extend(get_complaints_from_folder(needs_action))
        
        # Get resolved complaints
        if status is None or status == 'resolved':
            resolved = get_complaints_from_folder(done)
            all_complaints.extend(resolved)
        
        # Apply filters
        if category:
            all_complaints = [c for c in all_complaints if c.get('category') == category.upper()]
        
        # Sort by received date (newest first)
        all_complaints.sort(key=lambda x: x.get('received', ''), reverse=True)
        
        # Apply limit
        return all_complaints[:limit]
        
    except Exception as e:
        logger.error(f"Error getting complaints: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/complaints/{complaint_id}")
async def get_complaint(complaint_id: str):
    """Specific complaint details return karta hai."""
    try:
        needs_action = VAULT_PATH / 'Needs_Action'
        done = VAULT_PATH / 'Done'
        
        # Search in both folders
        for folder in [needs_action, done]:
            for file in folder.glob(f'COMPLAINT_{complaint_id}*.md'):
                complaint_data = read_complaint_file(file)
                if complaint_data:
                    return complaint_data
        
        raise HTTPException(status_code=404, detail="Complaint not found")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting complaint {complaint_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/complaints/{complaint_id}/action")
async def complaint_action(complaint_id: str, action: ComplaintAction):
    """Complaint pe action perform karta hai (resolve, approve, reject)."""
    try:
        needs_action = VAULT_PATH / 'Needs_Action'
        done = VAULT_PATH / 'Done'
        pending_approval = VAULT_PATH / 'Pending_Approval'

        logger.info(f"Looking for complaint: {complaint_id}")

        # Find the complaint file
        complaint_file = None
        source_folder = None

        # Method 1: Search by complaint_id in filename
        for folder in [needs_action, pending_approval]:
            for file in folder.glob(f'COMPLAINT_{complaint_id}*.md'):
                complaint_file = file
                source_folder = folder
                logger.info(f"Found file by filename: {file.name}")
                break
        
        # Method 2: Search by complaint_number in file content
        if not complaint_file:
            for folder in [needs_action, pending_approval]:
                for file in folder.glob('COMPLAINT_*.md'):
                    try:
                        content = file.read_text(encoding='utf-8')
                        # Check if complaint_id is in the content
                        if complaint_id in content or f"number: {complaint_id}" in content or f"complaint_number: {complaint_id}" in content:
                            complaint_file = file
                            source_folder = folder
                            logger.info(f"Found file by content: {file.name}")
                            break
                    except:
                        pass
                
                if complaint_file:
                    break
        
        # Method 3: Search by partial match in filename
        if not complaint_file:
            for folder in [needs_action, pending_approval]:
                for file in folder.glob(f'*{complaint_id}*.md'):
                    complaint_file = file
                    source_folder = folder
                    logger.info(f"Found file by partial match: {file.name}")
                    break
        
        if not complaint_file:
            logger.error(f"Complaint {complaint_id} not found in any folder")
            raise HTTPException(status_code=404, detail=f"Complaint {complaint_id} not found")

        if action.action == 'resolve':
            # Move to Done folder
            dest_file = done / complaint_file.name
            
            try:
                complaint_file.rename(dest_file)
                logger.info(f"✓ Complaint {complaint_id} resolved - moved to {dest_file.name}")
                
                # Update the file to mark as resolved
                content = dest_file.read_text(encoding='utf-8')
                if 'status: pending' in content:
                    content = content.replace('status: pending', 'status: resolved')
                    content += f"\n\n## Resolved At\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                    dest_file.write_text(content, encoding='utf-8')
                
                return {
                    "status": "success",
                    "message": f"Complaint {complaint_id} marked as resolved",
                    "new_location": str(dest_file)
                }
            except Exception as e:
                logger.error(f"Error moving file: {e}")
                raise HTTPException(status_code=500, detail=f"Error moving file: {e}")
        
        elif action.action == 'approve':
            # Move from Pending_Approval to Done (or back to Needs_Action)
            if source_folder == pending_approval:
                dest_file = done / complaint_file.name
                complaint_file.rename(dest_file)
                logger.info(f"✓ Complaint {complaint_id} approved")
                
                return {
                    "status": "success",
                    "message": f"Complaint {complaint_id} approved",
                    "new_location": str(dest_file)
                }
        
        elif action.action == 'reject':
            # Move back to Needs_Action
            if source_folder == pending_approval:
                dest_file = needs_action / complaint_file.name
                complaint_file.rename(dest_file)
                logger.info(f"✓ Complaint {complaint_id} rejected")
                
                return {
                    "status": "success",
                    "message": f"Complaint {complaint_id} rejected",
                    "new_location": str(dest_file)
                }
        
        else:
            raise HTTPException(status_code=400, detail=f"Unknown action: {action.action}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error performing action on {complaint_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/logs/{date}")
async def get_logs(date: str):
    """Specific date ke logs return karta hai (format: YYYY-MM-DD)."""
    try:
        logs_folder = VAULT_PATH / 'Logs'
        log_file = logs_folder / f"{date}.json"
        
        if not log_file.exists():
            return {"logs": [], "date": date, "message": "No logs for this date"}
        
        logs = json.loads(log_file.read_text(encoding='utf-8'))
        return {"logs": logs, "date": date}
        
    except Exception as e:
        logger.error(f"Error getting logs for {date}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/logs")
async def create_log(entry: Dict[str, Any]):
    """New log entry create karta hai."""
    try:
        logs_folder = VAULT_PATH / 'Logs'
        logs_folder.mkdir(parents=True, exist_ok=True)
        
        today = datetime.now().strftime('%Y-%m-%d')
        log_file = logs_folder / f"{today}.json"
        
        # Load existing logs or create new
        if log_file.exists():
            logs = json.loads(log_file.read_text(encoding='utf-8'))
        else:
            logs = []
        
        # Add new entry
        entry['timestamp'] = datetime.now().isoformat()
        logs.append(entry)
        
        # Save logs
        log_file.write_text(json.dumps(logs, indent=2), encoding='utf-8')
        
        return {"status": "success", "message": "Log entry created"}
        
    except Exception as e:
        logger.error(f"Error creating log: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Main entry point
if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("K-Electric AI Employee API Server")
    logger.info("=" * 60)
    logger.info(f"Vault Path: {VAULT_PATH}")
    logger.info(f"Starting server on {BACKEND_HOST}:{BACKEND_PORT}")
    logger.info("=" * 60)
    
    uvicorn.run(
        app,
        host=BACKEND_HOST,
        port=BACKEND_PORT,
        log_level="info"
    )
