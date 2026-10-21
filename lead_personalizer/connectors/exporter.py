import csv
import json
import os
from typing import List
from ..models.outreach import PersonalizedOutreachCampaign


def export_to_json(campaigns: List[PersonalizedOutreachCampaign], output_path: str):
    """Exports campaign list to a clean JSON file."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump([c.model_dump() for c in campaigns], f, indent=2, ensure_ascii=False)
    print(f"Exported {len(campaigns)} campaigns to JSON: {output_path}")


def export_to_csv(campaigns: List[PersonalizedOutreachCampaign], output_path: str):
    """Exports campaigns to CSV formatted for sales engagement platforms (Apollo, Lemlist, Instantly)."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    fieldnames = [
        "lead_id",
        "lead_name",
        "company_name",
        "chosen_tone",
        "linkedin_connection_request",
        "linkedin_direct_message",
        "cold_email_subject_1",
        "cold_email_subject_2",
        "cold_email_subject_3",
        "cold_email_body",
        "follow_up_message",
        "sales_pitch_snippet",
    ]

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in campaigns:
            writer.writerow({
                "lead_id": c.lead_id,
                "lead_name": c.lead_name,
                "company_name": c.company_name,
                "chosen_tone": c.chosen_tone,
                "linkedin_connection_request": c.linkedin_connection_request,
                "linkedin_direct_message": c.linkedin_direct_message,
                "cold_email_subject_1": c.cold_email_subject_lines[0] if len(c.cold_email_subject_lines) > 0 else "",
                "cold_email_subject_2": c.cold_email_subject_lines[1] if len(c.cold_email_subject_lines) > 1 else "",
                "cold_email_subject_3": c.cold_email_subject_lines[2] if len(c.cold_email_subject_lines) > 2 else "",
                "cold_email_body": c.cold_email_body,
                "follow_up_message": c.follow_up_message,
                "sales_pitch_snippet": c.sales_pitch_snippet,
            })
    print(f"Exported {len(campaigns)} campaigns to CSV: {output_path}")


def export_to_markdown_report(campaigns: List[PersonalizedOutreachCampaign], output_path: str):
    """Exports a beautiful Markdown summary of all personalized outreach for visual review."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    lines = ["# 📬 Personalized Outreach Campaign Dossier\n\n"]
    for idx, c in enumerate(campaigns, 1):
        lines.append(f"## {idx}. {c.lead_name} — {c.company_name}\n")
        lines.append(f"**Tone:** `{c.chosen_tone}`\n")
        lines.append(f"**Identified Hooks:** {', '.join(c.key_hooks_identified)}\n\n")

        lines.append("### 🔗 1. LinkedIn Connection Request (Character Count: {len})\n".format(len=len(c.linkedin_connection_request)))
        lines.append(f"> {c.linkedin_connection_request}\n\n")

        lines.append("### 💬 2. LinkedIn Direct Message\n")
        lines.append("```text\n" + c.linkedin_direct_message + "\n```\n\n")

        lines.append("### 📧 3. Cold Email\n")
        lines.append(f"**Subject Options:**\n")
        for s in c.cold_email_subject_lines:
            lines.append(f"- `{s}`\n")
        lines.append("\n**Body:**\n```text\n" + c.cold_email_body + "\n```\n\n")

        lines.append("### 🔄 4. Follow-up Message\n")
        lines.append("```text\n" + c.follow_up_message + "\n```\n\n")

        lines.append("### 🎯 5. Custom Elevator Pitch\n")
        lines.append(f"> *{c.sales_pitch_snippet}*\n\n")
        lines.append("---\n\n")

    with open(output_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"Exported Markdown dossier: {output_path}")
