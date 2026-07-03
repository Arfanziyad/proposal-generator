from __future__ import annotations

from datetime import datetime

from proposal_generator.models import Job, Proposal, ProposalStatus
from proposal_generator.prompts import build_proposal_prompt


def _make_job(**kwargs) -> Job:
    defaults = {
        "unique_id": "upwork_123",
        "source": "upwork",
        "source_job_id": "123",
        "title": "Build a ChatGPT integration",
        "description": "Need a chatbot for customer support",
        "budget_min": 500.0,
        "budget_max": 2000.0,
        "currency": "USD",
        "skills": ["Python", "OpenAI"],
        "category": ["AI"],
        "client_country": "US",
        "job_url": "https://upwork.com/jobs/123",
        "posted_at": datetime.now(),
        "scraped_at": datetime.now(),
    }
    defaults.update(kwargs)
    return Job(**defaults)


COMPANY = {
    "name": "Wahid Solutions",
    "tagline": "AI Automation Agency",
    "services": ["AI/ML", "Automation"],
    "description": "We build AI solutions.",
    "proposition": "Production-ready AI with measurable outcomes.",
}


class TestBuildProposalPrompt:
    def test_basic_prompt(self) -> None:
        job = _make_job()
        prompt = build_proposal_prompt(job, COMPANY)
        assert "Wahid Solutions" in prompt
        assert "Build a ChatGPT integration" in prompt
        assert "upwork" in prompt
        assert "Python, OpenAI" in prompt
        assert "$500 - $2,000" in prompt

    def test_no_skills(self) -> None:
        job = _make_job(skills=[])
        prompt = build_proposal_prompt(job, COMPANY)
        assert "Not specified" in prompt

    def test_no_budget(self) -> None:
        job = _make_job(budget_min=None, budget_max=None)
        prompt = build_proposal_prompt(job, COMPANY)
        assert "Not specified" in prompt

    def test_tone(self) -> None:
        job = _make_job()
        prompt = build_proposal_prompt(job, COMPANY, tone="casual")
        assert "Tone: casual" in prompt

    def test_custom_instructions(self) -> None:
        job = _make_job()
        prompt = build_proposal_prompt(
            job, COMPANY, custom_instructions="Focus on speed"
        )
        assert "ADDITIONAL INSTRUCTIONS" in prompt
        assert "Focus on speed" in prompt

    def test_no_tone_no_custom(self) -> None:
        job = _make_job()
        prompt = build_proposal_prompt(job, COMPANY)
        assert "Tone:" not in prompt
        assert "ADDITIONAL INSTRUCTIONS" not in prompt

    def test_budget_only_max(self) -> None:
        job = _make_job(budget_min=None, budget_max=1000)
        prompt = build_proposal_prompt(job, COMPANY)
        assert "Up to $1,000" in prompt

    def test_budget_only_min(self) -> None:
        job = _make_job(budget_min=500, budget_max=None)
        prompt = build_proposal_prompt(job, COMPANY)
        assert "$500+" in prompt


class TestProposalModel:
    def test_to_dict(self) -> None:
        p = Proposal(
            proposal_id="prop_abc123",
            job_unique_id="upwork_123",
            job_title="Test Job",
            job_url="https://example.com",
            source="upwork",
            proposal_text="Hello",
            pdf_path="proposals/test.pdf",
            status=ProposalStatus.PENDING,
        )
        d = p.to_dict()
        assert d["proposal_id"] == "prop_abc123"
        assert d["status"] == "pending"
        assert d["regeneration_count"] == 0

    def test_from_dict(self) -> None:
        data = {
            "proposal_id": "prop_abc123",
            "job_unique_id": "upwork_123",
            "job_title": "Test Job",
            "job_url": "https://example.com",
            "source": "upwork",
            "proposal_text": "Hello",
            "pdf_path": "proposals/test.pdf",
            "status": "pending",
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
            "regeneration_count": 2,
        }
        p = Proposal.from_dict(data)
        assert p.proposal_id == "prop_abc123"
        assert p.regeneration_count == 2
        assert p.status == ProposalStatus.PENDING

    def test_from_dict_no_regen_count(self) -> None:
        data = {
            "proposal_id": "prop_abc123",
            "job_unique_id": "upwork_123",
            "job_title": "Test Job",
            "job_url": "https://example.com",
            "source": "upwork",
            "proposal_text": "Hello",
            "pdf_path": "proposals/test.pdf",
            "status": "approved",
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
        }
        p = Proposal.from_dict(data)
        assert p.regeneration_count == 0
        assert p.status == ProposalStatus.APPROVED

    def test_roundtrip(self) -> None:
        p = Proposal(
            proposal_id="prop_xyz",
            job_unique_id="upwork_456",
            job_title="API Integration",
            job_url="https://example.com",
            source="upwork",
            proposal_text="We can help",
            pdf_path="proposals/api.pdf",
            status=ProposalStatus.READY_TO_SUBMIT,
            regeneration_count=1,
        )
        d = p.to_dict()
        p2 = Proposal.from_dict(d)
        assert p2.proposal_id == p.proposal_id
        assert p2.regeneration_count == p.regeneration_count
        assert p2.status == p.status
