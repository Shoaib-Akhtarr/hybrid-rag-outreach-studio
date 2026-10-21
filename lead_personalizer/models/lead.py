from typing import List, Optional
from pydantic import BaseModel, Field


class LeadProfile(BaseModel):
    id: str = Field(..., description="Unique lead identifier")
    name: str = Field(..., description="Full name of the lead")
    job_title: str = Field(..., description="Current job title / position")
    company_name: str = Field(..., description="Current company name")
    industry: str = Field(..., description="Industry sector (e.g. FinTech, B2B SaaS, Healthcare)")
    linkedin_url: Optional[str] = Field(None, description="LinkedIn profile URL")
    professional_background: Optional[str] = Field(
        None, description="Summary of past roles, achievements, or career path"
    )
    skills: List[str] = Field(default_factory=list, description="Core technical or business skills")
    recent_activities: List[str] = Field(
        default_factory=list,
        description="Recent posts, public talks, company announcements, or hiring news",
    )
    company_needs: List[str] = Field(
        default_factory=list,
        description="Identified challenges, hiring goals, tech stack migrations, or growth targets",
    )
    lead_intent: str = Field(
        default="cold",
        description="Lead status / intent level: 'cold', 'warm', 'inbound', or 'referral'",
    )


class SenderContext(BaseModel):
    sender_name: str = Field("Alex", description="Name of the person sending outreach")
    sender_title: str = Field("Head of Partnerships", description="Title of the sender")
    sender_company: str = Field("Vortex AI", description="Company offering the solution")
    value_proposition: str = Field(
        ..., description="What problem the sender solves and core benefit"
    )
    social_proof: Optional[str] = Field(
        None, description="Case study metric, reputable client, or verified result"
    )
