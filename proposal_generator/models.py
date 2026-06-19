from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Literal
import uuid


Category = Literal["AI", "Automation", "Operations"]


@dataclass
class Job:
    unique_id: str
    source: str
    source_job_id: str
    title: str
    description: str
    budget_min: float | None
    budget_max: float | None
    currency: str | None
    skills: List[str]
    category: List[Category]
    client_country: str | None
    job_url: str
    posted_at: datetime | None
    scraped_at: datetime
    is_active: bool = True


class ProposalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    READY_TO_SUBMIT = "ready_to_submit"


@dataclass
class Proposal:
    proposal_id: str = field(default_factory=lambda: f"prop_{uuid.uuid4().hex[:8]}")
    job_unique_id: str = ""
    job_title: str = ""
    job_url: str = ""
    source: str = ""
    proposal_text: str = ""
    pdf_path: str = ""
    status: ProposalStatus = ProposalStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "proposal_id": self.proposal_id,
            "job_unique_id": self.job_unique_id,
            "job_title": self.job_title,
            "job_url": self.job_url,
            "source": self.source,
            "proposal_text": self.proposal_text,
            "pdf_path": self.pdf_path,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Proposal:
        return cls(
            proposal_id=data["proposal_id"],
            job_unique_id=data["job_unique_id"],
            job_title=data["job_title"],
            job_url=data["job_url"],
            source=data["source"],
            proposal_text=data["proposal_text"],
            pdf_path=data["pdf_path"],
            status=ProposalStatus(data["status"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
        )
