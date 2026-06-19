from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from proposal_generator.models import Proposal, ProposalStatus


class ProposalStorage:
    def __init__(self, filepath: str = "data/proposals.json") -> None:
        self._filepath = Path(filepath)
        self._filepath.parent.mkdir(parents=True, exist_ok=True)
        self._proposals: dict[str, Proposal] = {}
        self._load()

    def _load(self) -> None:
        if not self._filepath.exists():
            self._proposals = {}
            return
        try:
            data = json.loads(self._filepath.read_text(encoding="utf-8"))
            self._proposals = {
                p["proposal_id"]: Proposal.from_dict(p) for p in data
            }
        except (json.JSONDecodeError, KeyError):
            self._proposals = {}

    def _save(self) -> None:
        data = [p.to_dict() for p in self._proposals.values()]
        self._filepath.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def save(self, proposal: Proposal) -> None:
        self._proposals[proposal.proposal_id] = proposal
        self._save()

    def get(self, proposal_id: str) -> Optional[Proposal]:
        return self._proposals.get(proposal_id)

    def list_all(self, status: str | None = None) -> List[Proposal]:
        proposals = list(self._proposals.values())
        if status:
            try:
                filter_status = ProposalStatus(status)
                proposals = [p for p in proposals if p.status == filter_status]
            except ValueError:
                pass
        return sorted(proposals, key=lambda p: p.created_at, reverse=True)

    def update_status(self, proposal_id: str, status: ProposalStatus) -> None:
        proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise ValueError(f"Proposal not found: {proposal_id}")
        proposal.status = status
        proposal.updated_at = proposal.updated_at.now()
        self._save()

    def get_proposal_for_job(self, job_unique_id: str) -> Optional[Proposal]:
        for proposal in self._proposals.values():
            if proposal.job_unique_id == job_unique_id:
                return proposal
        return None
