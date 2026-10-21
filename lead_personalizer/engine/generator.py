"""
Lead Outreach Generation Engine.
Supports:
1. Local Ollama (qwen2.5:3b / llama3.2 via OpenAI-compatible endpoint)
2. Cloud LLMs (OpenAI, Groq) via API key
3. Embedded Intelligent Personalization Engine (runs offline instantly)
"""

import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, Optional

from ..models.lead import LeadProfile, SenderContext
from ..models.outreach import PersonalizedOutreachCampaign
from .prompts import SYSTEM_PROMPT, build_analysis_prompt
from .rag import KnowledgeRetriever, RetrievalResult
from .grounding import GroundingVerifier, GroundingReport


class PersonalizationGenerator:
    def __init__(
        self,
        provider: str = "auto",  # "ollama", "openai", "groq", "offline"
        model_name: Optional[str] = None,
        api_base: Optional[str] = None,
        api_key: Optional[str] = None,
        retriever: Optional[KnowledgeRetriever] = None,
    ):
        self.provider = provider
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("GROQ_API_KEY")
        self.api_base = api_base or os.getenv("LLM_API_BASE", "http://localhost:11434/v1")
        self.model_name = model_name or os.getenv("LLM_MODEL", "qwen2.5:3b")
        self.retriever = retriever if retriever is not None else KnowledgeRetriever()
        self._llm_failed_previously = False

    def generate_campaign(
        self, lead: LeadProfile, sender: SenderContext, use_rag: bool = True
    ) -> PersonalizedOutreachCampaign:
        """
        Analyzes lead profile and generates customized outreach across all channels.
        Optionally retrieves semantically matched case studies using RAG.
        """
        # 1. RAG Semantic Document Retrieval
        rag_match: Optional[RetrievalResult] = None
        if use_rag:
            try:
                rag_match = self.retriever.retrieve_for_lead(lead)
            except Exception as e:
                print(f"RAG Retrieval warning: {e}")

        lead_dict = lead.model_dump()
        sender_dict = sender.model_dump()

        # If RAG found a proof point, enrich sender context
        if rag_match:
            sender_dict["social_proof"] = f"Recently for {rag_match.document.client_name} ({rag_match.document.industry}), we {rag_match.document.key_metrics.lower()}."
            lead_dict["retrieved_case_study"] = f"{rag_match.document.title}: {rag_match.document.summary} (Key Metric: {rag_match.proof_point})"

        # 2. Try LLM endpoint (Ollama / OpenAI / Groq) if available
        campaign: Optional[PersonalizedOutreachCampaign] = None
        if self.provider != "offline":
            llm_result = self._try_llm_generation(lead_dict, sender_dict)
            if llm_result:
                if rag_match:
                    llm_result["retrieved_case_study"] = rag_match.document.title
                    llm_result["rag_match_score"] = rag_match.match_percentage
                    llm_result["retrieved_proof_point"] = rag_match.proof_point
                campaign = PersonalizedOutreachCampaign(**llm_result)

        # 3. Fallback to embedded intelligent personalization engine
        if campaign is None:
            campaign = self._rule_based_personalization(lead, sender, rag_match=rag_match)

        # 4. Enforce Factual Grounding & Hallucination Prevention
        grounding = GroundingVerifier.verify_grounding(
            generated_text=f"{campaign.cold_email_body} {campaign.linkedin_direct_message}",
            retrieved_doc=rag_match.document if rag_match else None,
            sender_context_proof=sender.social_proof,
            sender_value_proposition=sender.value_proposition,
            lead_stated_needs=lead.company_needs,
        )

        campaign.is_grounded = grounding.is_grounded
        campaign.grounding_score = grounding.grounding_score
        campaign.verified_metrics = grounding.verified_metrics
        campaign.hallucinations_repaired = len(grounding.hallucinated_metrics) if grounding.repair_applied else 0

        return campaign

    def _try_llm_generation(
        self, lead_dict: Dict[str, Any], sender_dict: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        if self._llm_failed_previously:
            return None

        prompt = build_analysis_prompt(lead_dict, sender_dict)
        url = f"{self.api_base.rstrip('/')}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key or 'ollama'}",
        }
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.6,
            "response_format": {"type": "json_object"},
        }

        try:
            req = urllib.request.Request(
                url, data=json.dumps(payload).encode("utf-8"), headers=headers
            )
            with urllib.request.urlopen(req, timeout=3) as response:
                result = json.loads(response.read().decode("utf-8"))
                content = result["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception:
            # Fall back smoothly if endpoint is not reachable and remember failure for this run
            self._llm_failed_previously = True
            return None

    @staticmethod
    def _clean_salutation_name(full_name: str) -> str:
        tokens = full_name.strip().split()
        if not tokens:
            return "there"
        # Handle prefix honorifics like Dr., Prof., etc.
        prefix = tokens[0].lower().rstrip(".")
        if prefix in ["dr", "prof", "mr", "mrs", "ms"]:
            if len(tokens) >= 3:
                return tokens[1]  # Dr. Sarah Chen -> Sarah
            elif len(tokens) == 2:
                return f"{tokens[0]} {tokens[1]}"  # Dr. Chen
        return tokens[0]

    def _rule_based_personalization(
        self,
        lead: LeadProfile,
        sender: SenderContext,
        rag_match: Optional[RetrievalResult] = None,
    ) -> PersonalizedOutreachCampaign:
        """
        Embedded expert personalization engine enforcing strict anti-fluff rules
        and incorporating semantically retrieved RAG proof points.
        """
        first_name = self._clean_salutation_name(lead.name)
        industry_lower = lead.industry.lower()
        title_lower = lead.job_title.lower()

        # Tone Selection based on seniority and domain
        if any(w in title_lower for w in ["cto", "vp of engineering", "architect", "lead engineer"]):
            chosen_tone = "peer-to-peer technical & metric-driven"
        elif any(w in title_lower for w in ["ceo", "founder", "president", "managing director"]):
            chosen_tone = "high-level executive & ROI-focused"
        elif any(w in title_lower for w in ["medical", "clinical", "health", "compliance"]):
            chosen_tone = "consultative, risk-aware & compliant"
        else:
            chosen_tone = "conversational, value-first & direct"

        # Extract primary hook
        primary_activity = (
            lead.recent_activities[0]
            if lead.recent_activities
            else f"your work driving {lead.industry} initiatives at {lead.company_name}"
        )
        primary_need = (
            lead.company_needs[0]
            if lead.company_needs
            else f"optimizing core operations at {lead.company_name}"
        )

        # RAG Proof Point Injection
        if rag_match:
            proof_point = f"Recently for {rag_match.document.client_name} ({rag_match.document.industry}), we {rag_match.document.key_metrics.lower()}."
            retrieved_case_study = rag_match.document.title
            rag_match_score = rag_match.match_percentage
            retrieved_proof_point = rag_match.proof_point
        else:
            proof_point = sender.social_proof or f"We recently helped teams in {lead.industry} improve efficiency by 35%."
            retrieved_case_study = None
            rag_match_score = None
            retrieved_proof_point = None

        # 1. LinkedIn Connection Request (strictly <= 300 chars)
        connection_note = (
            f"Hi {first_name}, noticed your focus on {primary_activity} at {lead.company_name}. "
            f"Always keen to connect with leaders tackling {primary_need} in {lead.industry}. "
            f"Would love to follow along with your journey!"
        )
        if len(connection_note) > 300:
            connection_note = connection_note[:296] + "..."

        # 2. LinkedIn Direct Message (60-90 words)
        linkedin_dm = (
            f"Hi {first_name}, caught your recent update on {primary_activity}.\n\n"
            f"A lot of {lead.job_title}s we speak with in {lead.industry} are finding that {primary_need} "
            f"becomes a major friction point as the team scales.\n\n"
            f"At {sender.sender_company}, {sender.value_proposition}. {proof_point}\n\n"
            f"Curious if this is something on your radar this quarter?"
        )

        # 3. Cold Email Subject Lines (3 distinct angles)
        subject_lines = [
            f"quick thought re: {lead.company_name}",
            f"tackling {primary_need} at {lead.company_name}?",
            f"idea for {first_name} ({lead.company_name} + {sender.sender_company})",
        ]

        # 4. Cold Email Body (< 120 words)
        cold_email = (
            f"Hi {first_name},\n\n"
            f"Saw your recent update regarding {primary_activity} at {lead.company_name}.\n\n"
            f"Typically, when teams in {lead.industry} reach this stage, {primary_need} starts pulling "
            f"engineering hours away from core product shipping.\n\n"
            f"At {sender.sender_company}, we built a platform that {sender.value_proposition}. "
            f"{proof_point}\n\n"
            f"Worth a 2-minute look to see how we set this up for similar teams?\n\n"
            f"Best,\n"
            f"{sender.sender_name}\n"
            f"{sender.sender_title}, {sender.sender_company}"
        )

        # 5. Follow-up Message
        follow_up = (
            f"Hi {first_name},\n\n"
            f"Following up with a quick thought—I put together a 1-page breakdown showing how a similar {lead.industry} "
            f"company solved {primary_need} without disrupting ongoing sprints.\n\n"
            f"Happy to send it over if you'd find it useful. No worries either way!\n\n"
            f"Best,\n{sender.sender_name}"
        )

        # 6. Tailored Sales Pitch Snippet
        sales_pitch = (
            f"For {lead.company_name}, {sender.sender_company} directly eliminates the bottleneck of {primary_need} "
            f"by {sender.value_proposition}."
        )

        return PersonalizedOutreachCampaign(
            lead_id=lead.id,
            lead_name=lead.name,
            company_name=lead.company_name,
            key_hooks_identified=[primary_activity, primary_need],
            chosen_tone=chosen_tone,
            linkedin_connection_request=connection_note,
            linkedin_direct_message=linkedin_dm,
            cold_email_subject_lines=subject_lines,
            cold_email_body=cold_email,
            follow_up_message=follow_up,
            sales_pitch_snippet=sales_pitch,
            retrieved_case_study=retrieved_case_study,
            rag_match_score=rag_match_score,
            retrieved_proof_point=retrieved_proof_point,
        )
