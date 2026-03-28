#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Classifier using Gemini API

Silver Tier: Real AI classification aur response drafting ke liye
Gemini API use hota hai instead of simple keywords.

Features:
- Complaint classification (category, priority)
- Auto response draft generation
- Sentiment analysis
- Urgency detection

Setup:
1. Get free API key: https://aistudio.google.com/app/apikey
2. Add to .env: GEMINI_API_KEY=your_key_here

Usage:
    python ai_classifier.py "Test complaint text"
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Google Generative AI import
try:
    import google.generativeai as genai
except ImportError:
    print("Installing google-generativeai package...")
    os.system('pip install google-generativeai')
    import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configuration
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
VAULT_PATH = Path(os.getenv('VAULT_PATH', '../KE_AI_Vault')).resolve()

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class GeminiClassifier:
    """Gemini AI se complaints classify aur response draft karta hai."""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or GEMINI_API_KEY
        
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY not found! Please:\n"
                "1. Get free API key from: https://aistudio.google.com/app/apikey\n"
                "2. Add to backend/.env: GEMINI_API_KEY=your_key_here"
            )

        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # Try multiple model names (fallback chain)
        models_to_try =  ['gemini-1.5-flash', 'gemini-pro','gemini-1.5-flash', 'gemini-1.5-pro']
        
        for model_name in models_to_try:
            try:
                self.model = genai.GenerativeModel(model_name)
                logger.info(f"Using model: {model_name}")
                break
            except Exception as e:
                logger.warning(f"Model {model_name} not available: {e}")
                continue
        else:
            # If all fail, use default
            logger.warning("Using default model")
            self.model = genai.GenerativeModel()

        # Load Company Handbook for context
        self.handbook = self._load_handbook()

        logger.info("Gemini AI initialized successfully")

    def _load_handbook(self) -> str:
        """Company Handbook load karta hai for context."""
        handbook_path = VAULT_PATH / 'Company_Handbook.md'
        if handbook_path.exists():
            return handbook_path.read_text(encoding='utf-8')
        return ""

    def classify_complaint(self, complaint_text: str) -> Dict[str, Any]:
        """
        Complaint ko classify karta hai using AI.
        
        Returns:
            {
                'category': 'BILLING' | 'TECHNICAL' | 'EMERGENCY' | 'GENERAL',
                'priority': 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW',
                'sentiment': 'positive' | 'neutral' | 'negative' | 'angry',
                'urgency_score': 0-100,
                'summary': 'Brief summary of the complaint',
                'matched_keyword': 'primary issue keyword'
            }
        """
        prompt = f"""
You are a K-Electric customer support AI classifier. Analyze this complaint and return JSON only.

Complaint Text:
{complaint_text}

Return ONLY valid JSON in this exact format:
{{
    "category": "BILLING or TECHNICAL or EMERGENCY or GENERAL",
    "priority": "CRITICAL or HIGH or MEDIUM or LOW",
    "sentiment": "positive or neutral or negative or angry",
    "urgency_score": 0-100,
    "summary": "One line summary",
    "matched_keyword": "main issue keyword",
    "requires_immediate_action": true/false,
    "escalate_to_human": true/false
}}

Classification Guidelines:
- EMERGENCY: spark, fire, shock, dangerous, life-threatening
- TECHNICAL: no power, outage, transformer, fault, electricity
- BILLING: bill, overbilling, meter, payment, invoice
- GENERAL: inquiry, information, new connection

Priority Rules:
- CRITICAL: Life-threatening situations, fire hazards
- HIGH: Complete power outage, dangerous conditions
- MEDIUM: Billing issues, partial problems
- LOW: General inquiries, information requests
"""

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Extract JSON from response (handle markdown code blocks)
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()
            
            result = json.loads(response_text)
            
            # Validate required fields
            required_fields = ['category', 'priority', 'sentiment', 'urgency_score', 
                             'summary', 'matched_keyword']
            for field in required_fields:
                if field not in result:
                    result[field] = 'N/A' if field in ['category', 'priority', 'sentiment', 'matched_keyword'] else 50
            
            logger.info(f"Classification complete: {result['category']} - {result['priority']}")
            return result
            
        except Exception as e:
            logger.error(f"Classification error: {e}")
            # Fallback to keyword-based classification
            return self._fallback_classification(complaint_text)

    def _fallback_classification(self, text: str) -> Dict[str, Any]:
        """Agar AI fail ho jaye to keyword-based fallback."""
        text_lower = text.lower()
        
        categories = {
            'EMERGENCY': ['spark', 'fire', 'shock', 'dangerous', 'emergency', 'burning', 'smoke'],
            'TECHNICAL': ['no power', 'outage', 'transformer', 'fault', 'electricity', 'trip'],
            'BILLING': ['bill', 'overbilling', 'meter', 'payment', 'invoice', 'expensive'],
            'GENERAL': ['inquiry', 'information', 'new connection', 'procedure']
        }
        
        for category, keywords in categories.items():
            for keyword in keywords:
                if keyword in text_lower:
                    priority = 'CRITICAL' if category == 'EMERGENCY' else 'HIGH' if category == 'TECHNICAL' else 'MEDIUM'
                    return {
                        'category': category,
                        'priority': priority,
                        'sentiment': 'negative',
                        'urgency_score': 75 if category == 'EMERGENCY' else 50,
                        'summary': text.split('\n')[0][:100],
                        'matched_keyword': keyword,
                        'requires_immediate_action': category == 'EMERGENCY',
                        'escalate_to_human': False
                    }
        
        return {
            'category': 'GENERAL',
            'priority': 'LOW',
            'sentiment': 'neutral',
            'urgency_score': 25,
            'summary': text.split('\n')[0][:100],
            'matched_keyword': 'general',
            'requires_immediate_action': False,
            'escalate_to_human': False
        }

    def generate_response_draft(self, complaint_data: Dict[str, Any], complaint_number: str = None) -> str:
        """
        Complaint ka AI-generated response draft banata hai.
        
        Args:
            complaint_data: Complaint metadata
            complaint_number: Dynamic complaint number (optional)
        
        Returns:
            Response draft string
        """
        complaint_num = complaint_number or "[Complaint Number]"
        
        prompt = f"""
You are a K-Electric customer support representative. Write a professional, empathetic email response.

Complaint Details:
- Category: {complaint_data.get('category', 'GENERAL')}
- Priority: {complaint_data.get('priority', 'MEDIUM')}
- Summary: {complaint_data.get('summary', 'Customer complaint')}
- Sentiment: {complaint_data.get('sentiment', 'neutral')}
- Urgency Score: {complaint_data.get('urgency_score', 50)}/100

Write a response that:
1. Acknowledges the issue with empathy and mentions the specific problem
2. Provides the complaint reference number: {complaint_num}
3. Explains next steps clearly with timeline
4. Gives expected resolution time based on priority
5. Provides contact information for follow-up
6. Includes a sincere apology

Keep it professional, concise, and helpful. Use proper formatting with paragraphs.
"""

        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"Response generation error: {e}")
            return self._generate_fallback_response(complaint_data, complaint_num)

    def _generate_fallback_response(self, complaint_data: Dict[str, Any], complaint_number: str) -> str:
        """Fallback template-based response with dynamic complaint number."""
        category = complaint_data.get('category', 'GENERAL')
        priority = complaint_data.get('priority', 'MEDIUM')
        
        # Dynamic resolution times based on priority
        resolution_times = {
            'CRITICAL': '30 minutes',
            'HIGH': '2-4 hours',
            'MEDIUM': '24 hours',
            'LOW': '48 hours'
        }
        resolution_time = resolution_times.get(priority, '24 hours')
        
        templates = {
            'EMERGENCY': f"""Dear Valued Customer,

Thank you for reporting this emergency to K-Electric. We understand the urgency of this situation and take it very seriously.

**Complaint Reference: {complaint_number}**

Our emergency response team has been notified and will contact you within 30 minutes. A technical team will be dispatched immediately to address the issue.

**Expected Resolution:** {resolution_time}

**Emergency Hotline:** 118 (24/7)

For your safety, please avoid any contact with electrical equipment and keep others away from the area.

We apologize for any inconvenience and appreciate your patience.

Best regards,
K-Electric Emergency Response Team""",
            
            'TECHNICAL': f"""Dear Valued Customer,

Thank you for contacting K-Electric regarding the power issue in your area.

**Complaint Reference: {complaint_number}**

Our technical team has been assigned to investigate the fault. We understand the inconvenience caused by power outages and are working to restore supply as quickly as possible.

**Expected Resolution:** {resolution_time}

You will receive SMS/email updates as we work on your complaint.

We apologize for the inconvenience and appreciate your understanding.

Best regards,
K-Electric Technical Support Team""",
            
            'BILLING': f"""Dear Valued Customer,

Thank you for bringing this billing concern to our attention.

**Complaint Reference: {complaint_number}**

Our billing department will review your case within 24 hours. If an adjustment is needed, it will be reflected in your next bill or a credit will be issued.

**Expected Resolution:** {resolution_time}

If you have any questions, please don't hesitate to contact our billing helpline.

Best regards,
K-Electric Billing Department""",
            
            'GENERAL': f"""Dear Valued Customer,

Thank you for your inquiry to K-Electric Customer Support.

**Complaint Reference: {complaint_number}**

Our customer support team will respond with the requested information within 24 hours.

**Expected Response Time:** {resolution_time}

For urgent matters, please call our helpline at 118.

Best regards,
K-Electric Customer Support Team"""
        }
        
        return templates.get(category, templates['GENERAL'])

    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Text ka detailed sentiment analysis karta hai.
        """
        prompt = f"""
Analyze the sentiment of this customer message:

{text}

Return JSON only:
{{
    "overall_sentiment": "positive|neutral|negative|angry",
    "emotion_scores": {{
        "anger": 0-100,
        "frustration": 0-100,
        "urgency": 0-100,
        "satisfaction": 0-100
    }},
    "key_phrases": ["phrase1", "phrase2"],
    "requires_empathy": true/false,
    "escalation_recommended": true/false
}}
"""

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            
            return json.loads(response_text)
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")
            return {
                'overall_sentiment': 'neutral',
                'emotion_scores': {'anger': 0, 'frustration': 0, 'urgency': 0, 'satisfaction': 50},
                'key_phrases': [],
                'requires_empathy': False,
                'escalation_recommended': False
            }


# CLI interface for testing
if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python ai_classifier.py <complaint_text>")
        print("\nExample:")
        print('python ai_classifier.py "There is sparking from the transformer on my street, very dangerous!"')
        sys.exit(1)

    # Initialize classifier
    try:
        classifier = GeminiClassifier()
    except ValueError as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

    # Get complaint text from command line
    complaint_text = ' '.join(sys.argv[1:])

    print("\n" + "=" * 60)
    print("K-Electric AI Classifier - Silver Tier")
    print("=" * 60)
    print(f"\nAnalyzing: {complaint_text[:100]}...\n")

    # Classify
    print("🔄 Classifying complaint...")
    classification = classifier.classify_complaint(complaint_text)
    
    print("\n📊 Classification Results:")
    print(f"   Category: {classification['category']}")
    print(f"   Priority: {classification['priority']}")
    print(f"   Sentiment: {classification['sentiment']}")
    print(f"   Urgency Score: {classification['urgency_score']}/100")
    print(f"   Summary: {classification['summary']}")
    print(f"   Keyword: {classification['matched_keyword']}")
    print(f"   Immediate Action: {classification['requires_immediate_action']}")
    print(f"   Escalate: {classification['escalate_to_human']}")

    # Generate response draft
    print("\n📝 Generating response draft...")
    response_draft = classifier.generate_response_draft(classification)
    print(f"\n{response_draft}\n")

    print("=" * 60)
    print("✅ Classification complete!")
    print("=" * 60)
