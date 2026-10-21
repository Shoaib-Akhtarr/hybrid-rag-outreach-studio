import csv
import json
import os
from typing import List
from ..models.lead import LeadProfile


def load_leads_from_json(file_path: str) -> List[LeadProfile]:
    """Loads a list of LeadProfile objects from a JSON file."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return [LeadProfile(**item) for item in data]
    elif isinstance(data, dict) and "leads" in data:
        return [LeadProfile(**item) for item in data["leads"]]
    else:
        return [LeadProfile(**data)]


def load_leads_from_csv(file_path: str) -> List[LeadProfile]:
    """Loads leads from a CSV file."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    leads = []
    with open(file_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            skills = [s.strip() for s in row.get("skills", "").split(";") if s.strip()]
            activities = [a.strip() for a in row.get("recent_activities", "").split(";") if a.strip()]
            needs = [n.strip() for n in row.get("company_needs", "").split(";") if n.strip()]

            lead = LeadProfile(
                id=row.get("id", f"lead_{idx+1}"),
                name=row.get("name", "Unknown"),
                job_title=row.get("job_title", "Leader"),
                company_name=row.get("company_name", "Company"),
                industry=row.get("industry", "Technology"),
                linkedin_url=row.get("linkedin_url"),
                professional_background=row.get("professional_background"),
                skills=skills,
                recent_activities=activities,
                company_needs=needs,
                lead_intent=row.get("lead_intent", "cold"),
            )
            leads.append(lead)
    return leads
