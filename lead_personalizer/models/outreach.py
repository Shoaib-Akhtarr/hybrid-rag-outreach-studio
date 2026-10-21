from typing import List, Optional
from pydantic import BaseModel, Field


class PersonalizedOutreachCampaign(BaseModel):
    lead_id: str = Field(..., description="Lead ID matching the input profile")
    lead_name: str = Field(..., description="Recipient's name")
    company_name: str = Field(..., description="Recipient's company")
    
    # Intelligence synthesis
    key_hooks_identified: List[str] = Field(
        ...,
        description="The specific observations or triggers used to anchor personalization",
    )
    chosen_tone: str = Field(
        ...,
        description="Tone selected (e.g., 'peer-to-peer technical', 'concise executive', 'warm consultative')",
    )

    # 1. LinkedIn Connection Request (Character limit strict: <= 300)
    linkedin_connection_request: str = Field(
        ...,
        description="Personalized connection note under 300 characters. No sales pitch, high curiosity.",
    )

    # 2. LinkedIn Direct Message / InMail (60-100 words)
    linkedin_direct_message: str = Field(
        ...,
        description="Short conversational DM referencing a common challenge or recent activity.",
    )

    # 3. Cold Email Subject Lines (3 variations)
    cold_email_subject_lines: List[str] = Field(
        ...,
        description="3 high-open-rate subject lines (e.g. casual lower-case, pain-point, metric-focused)",
    )

    # 4. Cold Email Body (< 120 words)
    cold_email_body: str = Field(
        ...,
        description="Hook -> Relevant Pain Point -> Proof Point -> Low Friction CTA",
    )

    # 5. Contextual Follow-up Message
    follow_up_message: str = Field(
        ...,
        description="Value-add follow-up bump referencing a fresh angle or resource. Zero guilt-tripping.",
    )

    # 6. Tailored 1-Sentence Elevator Pitch
    sales_pitch_snippet: str = Field(
        ...,
        description="1-sentence value pitch customized to the lead's exact role and business model.",
    )

    # 7. RAG Semantic Evidence (Optional)
    retrieved_case_study: Optional[str] = Field(
        None, description="Title of the semantically retrieved case study"
    )
    rag_match_score: Optional[str] = Field(
        None, description="Semantic match percentage (e.g. '84.5%')"
    )
    retrieved_proof_point: Optional[str] = Field(
        None, description="Specific proof point metric retrieved from knowledge base"
    )

    # 8. Grounding & Hallucination Guardrails
    is_grounded: bool = Field(
        True, description="True if 100% of numerical/factual metrics are verified against evidence"
    )
    grounding_score: float = Field(
        1.0, description="Verification ratio of metrics matched against retrieved ground truth"
    )
    verified_metrics: List[str] = Field(
        default_factory=list, description="List of verified numerical claims in the outreach copy"
    )
    hallucinations_repaired: int = Field(
        0, description="Count of hallucinated numbers automatically repaired with ground truth"
    )
