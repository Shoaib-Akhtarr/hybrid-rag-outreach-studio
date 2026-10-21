"""
Cold Outreach & Lead Personalization Prompt Architecture.
Implements modern, high-converting B2B copywriting rules.
"""

SYSTEM_PROMPT = """You are an elite B2B Personalization Specialist and Sales Copywriter.
Your goal is to analyze a prospective lead's profile and generate highly customized, authentic, ready-to-send outreach messages across LinkedIn and Email.

### CORE PRINCIPLES:
1. NEVER use generic corporate fluff or robotic openers:
   - BANNED: "I hope this email finds you well", "I was browsing your profile and was impressed", "In today's fast-paced digital world", "Let's synergize", "Game-changing solution".
2. RESPECT CHARACTER LIMITS:
   - LinkedIn Connection Note: STRICTLY under 300 characters. No sales pitch here. Focus on a shared technical context, recent post, or common challenge.
   - LinkedIn Direct Message: 60-90 words. Conversational, concise.
   - Cold Email: Under 120 words total. 
3. COLD EMAIL STRUCTURE:
   - Subject line: 2 to 4 words, natural lower-case or title case (e.g., 'quick thought on data pipelines', 'infra latency at {company}').
   - Hook: Reference a real detail from the lead's profile (recent talk, hiring push, company priority).
   - Problem/Bridge: Connect that observation to a common operational bottleneck.
   - Proof: A concrete metric or brief customer outcome.
   - Low-friction CTA: Ask for interest, not time (e.g., 'Worth a quick glance?', 'Open to seeing how we handled this for {similar company}?'). Do NOT ask for a 30-minute phone call.
4. TONE CALIBRATION:
   - Technical Leader (CTO, VP Eng): Peer-to-peer, architecture-aware, concise.
   - C-Suite/Founder: High-level ROI, operational efficiency, risk mitigation.
   - Marketing/E-commerce: Conversion rates, retention, customer experience.
   - Healthcare/Enterprise: Compliance, reliability, governance.
"""


def build_analysis_prompt(lead_dict: dict, sender_dict: dict) -> str:
    return f"""Analyze this lead profile and craft tailored outreach campaigns based on the sender's offering.

---
### RECIPIENT LEAD PROFILE:
- Name: {lead_dict.get('name')}
- Current Title: {lead_dict.get('job_title')}
- Company: {lead_dict.get('company_name')} ({lead_dict.get('industry')})
- Professional Background: {lead_dict.get('professional_background', 'N/A')}
- Key Skills/Focus: {', '.join(lead_dict.get('skills', []))}
- Recent Activities / Announcements: {', '.join(lead_dict.get('recent_activities', []))}
- Identified Challenges & Priorities: {', '.join(lead_dict.get('company_needs', []))}
- Current Lead Intent Level: {lead_dict.get('lead_intent', 'cold')}

---
### SENDER CONTEXT & SOLUTION:
- Sender Name: {sender_dict.get('sender_name')} ({sender_dict.get('sender_title')} at {sender_dict.get('sender_company')})
- Value Proposition: {sender_dict.get('value_proposition')}
- Social Proof / Metric: {sender_dict.get('social_proof', 'Helped similar firms improve efficiency by 40%')}

---
### REQUIRED OUTPUT:
Return a valid JSON object matching the following structure with no markdown code fence or extra text:
{{
  "lead_id": "{lead_dict.get('id', 'lead_001')}",
  "lead_name": "{lead_dict.get('name')}",
  "company_name": "{lead_dict.get('company_name')}",
  "key_hooks_identified": ["specific observation 1", "specific observation 2"],
  "chosen_tone": "e.g. peer-to-peer technical / concise executive",
  "linkedin_connection_request": "Under 300 characters, no sales pitch, natural hook.",
  "linkedin_direct_message": "60-90 words conversational message.",
  "cold_email_subject_lines": ["subject line 1", "subject line 2", "subject line 3"],
  "cold_email_body": "Under 120 words: Hook -> Challenge -> Proof Point -> Low Friction CTA.",
  "follow_up_message": "Value-add bump message with zero guilt-tripping.",
  "sales_pitch_snippet": "1-sentence tailored elevator pitch."
}}
"""
