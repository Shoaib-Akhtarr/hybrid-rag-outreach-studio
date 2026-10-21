"""
1-Click Lead Personalizer CLI & Campaign Generator.
Analyzes leads and generates custom LinkedIn & Cold Email outreach.
"""

import os
import sys
import json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from lead_personalizer.models.lead import LeadProfile, SenderContext
from lead_personalizer.engine.generator import PersonalizationGenerator
from lead_personalizer.connectors.lead_loader import load_leads_from_json
from lead_personalizer.connectors.exporter import (
    export_to_json,
    export_to_csv,
    export_to_markdown_report,
)

DEFAULT_SAMPLES = "lead_personalizer/samples/leads.json"
OUTPUT_DIR = "output"

DEFAULT_SENDER = SenderContext(
    sender_name="Alex Mercer",
    sender_title="Growth & Solutions Lead",
    sender_company="Nexus Technologies",
    value_proposition="automates data workflows and cuts operational latency by 40% with zero DevOps disruption",
    social_proof="Helped 45+ enterprise teams reduce workflow turnaround time by 60% without adding headcount.",
)


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def print_banner():
    print("=" * 68)
    print("      🎯 AI LEAD PERSONALIZER & OUTREACH CAMPAIGN ENGINE")
    print("=" * 68)


def display_campaign(campaign):
    print("\n" + "=" * 68)
    print(f"👤 LEAD: {campaign.lead_name} | {campaign.company_name}")
    print(f"🎨 CHOSEN TONE: {campaign.chosen_tone}")
    print(f"🎯 HOOKS IDENTIFIED: {', '.join(campaign.key_hooks_identified)}")
    print("=" * 68)

    print("\n[1] 🔗 LINKEDIN CONNECTION NOTE (Length: {} chars / max 300):".format(len(campaign.linkedin_connection_request)))
    print(f"\"{campaign.linkedin_connection_request}\"")

    print("\n[2] 💬 LINKEDIN DIRECT MESSAGE:")
    print("-" * 50)
    print(campaign.linkedin_direct_message)
    print("-" * 50)

    print("\n[3] 📧 COLD EMAIL:")
    print("Subject Line Options:")
    for i, subj in enumerate(campaign.cold_email_subject_lines, 1):
        print(f"  ({i}) {subj}")
    print("-" * 50)
    print(campaign.cold_email_body)
    print("-" * 50)

    print("\n[4] 🔄 FOLLOW-UP MESSAGE:")
    print("-" * 50)
    print(campaign.follow_up_message)
    print("-" * 50)

    print(f"\n[5] ⚡ CUSTOM ELEVATOR PITCH:\n\"{campaign.sales_pitch_snippet}\"")
    print("=" * 68 + "\n")


def main():
    generator = PersonalizationGenerator()

    while True:
        clear_screen()
        print_banner()
        print("  [0] 🌐 Launch Interactive Web UI (Playground & Campaign Studio)")
        print("  [1] ⚡ Instant Demo: Generate Outreach for Sample Leads (CLI)")
        print("  [2] 📁 Batch Process Leads & Export (CSV, JSON, Markdown Dossier)")
        print("  [3] ✍️ Enter a Custom Lead Profile & Generate Outreach")
        print("  [4] ⚙️ View / Edit Sender Profile & Value Proposition")
        print("  [5] 🚪 Exit")
        print("=" * 68)

        choice = input("Select an option (0-5) [default: 0]: ").strip()
        if choice == "" or choice == "0":
            from launch_ui import main as launch_web_ui
            launch_web_ui()
            break
        elif choice == "1":
            run_sample_demo(generator)
        elif choice == "2":
            run_batch_export(generator)
        elif choice == "3":
            run_custom_lead(generator)
        elif choice == "4":
            view_sender_info()
        elif choice == "5":
            print("\nExiting. Happy prospecting!\n")
            break


def run_sample_demo(generator):
    clear_screen()
    print_banner()
    leads = load_leads_from_json(DEFAULT_SAMPLES)
    print(f"Loaded {len(leads)} Diverse Sample Leads:\n")
    for idx, l in enumerate(leads, 1):
        print(f"  [{idx}] {l.name} — {l.job_title} at {l.company_name} ({l.industry})")
    print("  [4] Process All 3 Leads sequentially")
    print("  [5] ⬅️ Back to Menu")
    print("=" * 68)

    c = input("Select lead to personalize (1-5) [default: 1]: ").strip()
    if c == "5":
        return

    selected = leads[:1]
    if c == "2":
        selected = [leads[1]]
    elif c == "3":
        selected = [leads[2]]
    elif c == "4":
        selected = leads

    for lead in selected:
        campaign = generator.generate_campaign(lead, DEFAULT_SENDER)
        display_campaign(campaign)

    input("Press Enter to return to main menu...")


def run_batch_export(generator):
    clear_screen()
    print_banner()
    leads = load_leads_from_json(DEFAULT_SAMPLES)
    print(f"Processing {len(leads)} leads in batch mode...\n")

    campaigns = [generator.generate_campaign(l, DEFAULT_SENDER) for l in leads]

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    json_path = os.path.join(OUTPUT_DIR, "personalized_campaigns.json")
    csv_path = os.path.join(OUTPUT_DIR, "personalized_campaigns.csv")
    md_path = os.path.join(OUTPUT_DIR, "campaign_dossier.md")

    export_to_json(campaigns, json_path)
    export_to_csv(campaigns, csv_path)
    export_to_markdown_report(campaigns, md_path)

    print("\n✅ All campaigns generated and exported successfully!")
    print(f"📁 JSON: {json_path}")
    print(f"📁 CSV (Apollo/Lemlist/Instantly ready): {csv_path}")
    print(f"📁 Markdown Report: {md_path}")
    input("\nPress Enter to return...")


def run_custom_lead(generator):
    clear_screen()
    print_banner()
    print("ENTER CUSTOM LEAD DETAILS:\n")
    name = input("Lead Name (e.g. David Miller): ").strip() or "David Miller"
    title = input("Job Title (e.g. Head of Product): ").strip() or "Head of Product"
    company = input("Company Name (e.g. RetailFlow): ").strip() or "RetailFlow"
    industry = input("Industry (e.g. E-Commerce): ").strip() or "E-Commerce"
    activity = input("Recent activity / announcement: ").strip() or "Mentioned expanding mobile checkout experience"
    need = input("Known pain point / need: ").strip() or "Reducing mobile cart abandonment rate"

    lead = LeadProfile(
        id="custom_001",
        name=name,
        job_title=title,
        company_name=company,
        industry=industry,
        recent_activities=[activity],
        company_needs=[need],
        lead_intent="cold",
    )

    print("\nGenerating personalized outreach...")
    campaign = generator.generate_campaign(lead, DEFAULT_SENDER)
    display_campaign(campaign)
    input("Press Enter to return...")


def view_sender_info():
    clear_screen()
    print_banner()
    print("CURRENT SENDER PROFILE:")
    print(f"  Name: {DEFAULT_SENDER.sender_name} ({DEFAULT_SENDER.sender_title})")
    print(f"  Company: {DEFAULT_SENDER.sender_company}")
    print(f"  Value Prop: {DEFAULT_SENDER.value_proposition}")
    print(f"  Social Proof: {DEFAULT_SENDER.social_proof}")
    print("=" * 68)
    input("\nPress Enter to return...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
