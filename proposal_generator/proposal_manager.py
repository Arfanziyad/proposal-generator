from __future__ import annotations

from typing import List

from proposal_generator.config import COMPANY_INFO
from proposal_generator.llm_client import ProposalGenerator
from proposal_generator.models import Job, Proposal, ProposalStatus
from proposal_generator.pdf_generator import PDFGenerator
from proposal_generator.sheets_reader import SheetsReader
from proposal_generator.storage import ProposalStorage


class ProposalManager:
    def __init__(
        self,
        sheets_reader: SheetsReader,
        llm_generator: ProposalGenerator,
        proposals_dir: str = "proposals",
    ) -> None:
        self._sheets = sheets_reader
        self._llm = llm_generator
        self._pdf_gen = PDFGenerator()
        self._storage = ProposalStorage()
        self._proposals_dir = proposals_dir

    def generate_for_job(self, job_unique_id: str) -> Proposal:
        existing = self._storage.get_proposal_for_job(job_unique_id)
        if existing:
            raise ValueError(
                f"Proposal already exists for job {job_unique_id}: {existing.proposal_id}"
            )

        job = self._sheets.get_job_by_id(job_unique_id)
        if job is None:
            raise ValueError(f"Job not found in Google Sheets: {job_unique_id}")

        return self._generate_for_job_object(job)

    def _generate_for_job_object(self, job: Job) -> Proposal:
        proposal_text = self._llm.generate_proposal(job, COMPANY_INFO)

        proposal = Proposal(
            job_unique_id=job.unique_id,
            job_title=job.title,
            job_url=job.job_url,
            source=job.source,
            proposal_text=proposal_text,
            status=ProposalStatus.PENDING,
        )

        pdf_path = self._pdf_gen.generate(proposal, self._proposals_dir)
        proposal.pdf_path = pdf_path

        self._storage.save(proposal)
        return proposal

    def generate_for_all_pending(self) -> List[Proposal]:
        all_jobs = self._sheets.get_all_jobs()
        generated: List[Proposal] = []

        for job in all_jobs:
            existing = self._storage.get_proposal_for_job(job.unique_id)
            if existing is not None:
                continue

            try:
                proposal = self._generate_for_job_object(job)
                generated.append(proposal)
                print(f"  [OK] {proposal.proposal_id}: {proposal.job_title}")
            except Exception as e:
                print(f"  [SKIP] {job.unique_id}: {e}")

        return generated

    def list_proposals(self, status: str | None = None) -> List[Proposal]:
        return self._storage.list_all(status)

    def approve(self, proposal_id: str) -> Proposal:
        proposal = self._storage.get(proposal_id)
        if proposal is None:
            raise ValueError(f"Proposal not found: {proposal_id}")
        self._storage.update_status(proposal_id, ProposalStatus.APPROVED)
        return self._storage.get(proposal_id)  # type: ignore[return-value]

    def get_formatted_cover_letter(self, proposal_id: str) -> str:
        proposal = self._storage.get(proposal_id)
        if proposal is None:
            raise ValueError(f"Proposal not found: {proposal_id}")

        subject = f"Proposal: {proposal.job_title} — {COMPANY_INFO['name']}"

        lines = [
            subject,
            "",
            proposal.proposal_text,
            "",
            "---",
            f"{COMPANY_INFO['founder_name']}",
            f"{COMPANY_INFO['name']}",
            f"{COMPANY_INFO['contact_email']}",
        ]
        return "\n".join(lines)

    def get_submission_instructions(self, proposal_id: str) -> dict:
        proposal = self._storage.get(proposal_id)
        if proposal is None:
            raise ValueError(f"Proposal not found: {proposal_id}")

        return {
            "proposal_id": proposal.proposal_id,
            "job_title": proposal.job_title,
            "job_url": proposal.job_url,
            "platform": proposal.source,
            "pdf_path": proposal.pdf_path,
            "cover_letter_text": self.get_formatted_cover_letter(proposal_id),
            "status": proposal.status.value,
            "instructions": (
                f"1. Open the job posting: {proposal.job_url}\n"
                f"2. Copy the cover letter above and paste it into the proposal form\n"
                f"3. Attach the PDF file: {proposal.pdf_path}\n"
                f"4. Review and submit"
            ),
        }
