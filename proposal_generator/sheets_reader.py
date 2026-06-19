from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Set

import gspread
from google.oauth2.service_account import Credentials

from proposal_generator.models import Job

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

SHEET_HEADERS = [
    "uniqueId", "source", "sourceJobId", "title", "description",
    "budgetMin", "budgetMax", "currency", "skills", "category",
    "clientCountry", "jobUrl", "postedAt", "scrapedAt", "isActive",
]


def _create_sheets_client(
    service_account_email: str, private_key: str
) -> gspread.Client:
    credentials = Credentials.from_service_account_info(
        {
            "type": "service_account",
            "client_email": service_account_email,
            "private_key": private_key,
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        },
        scopes=SCOPES,
    )
    return gspread.authorize(credentials)


def _row_to_job(row: list[str]) -> Job:
    if len(row) < len(SHEET_HEADERS):
        row.extend([""] * (len(SHEET_HEADERS) - len(row)))

    def _parse_float(value: str) -> float | None:
        try:
            return float(value) if value.strip() else None
        except ValueError:
            return None

    def _parse_datetime(value: str) -> datetime | None:
        if not value.strip():
            return None
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None

    skills_raw = row[8].strip() if row[8].strip() else ""
    skills = [s.strip() for s in skills_raw.split(",") if s.strip()]

    category_raw = row[9].strip() if row[9].strip() else ""
    categories: list = []
    for c in category_raw.split(","):
        c = c.strip()
        if c in ("AI", "Automation", "Operations"):
            categories.append(c)

    return Job(
        unique_id=row[0].strip(),
        source=row[1].strip(),
        source_job_id=row[2].strip(),
        title=row[3].strip() or "Untitled",
        description=row[4].strip(),
        budget_min=_parse_float(row[5]),
        budget_max=_parse_float(row[6]),
        currency=row[7].strip() or None,
        skills=skills,
        category=categories,
        client_country=row[10].strip() or None,
        job_url=row[11].strip(),
        posted_at=_parse_datetime(row[12]),
        scraped_at=_parse_datetime(row[13]) or datetime.now(),
        is_active=row[14].strip().lower() == "true" if row[14].strip() else True,
    )


class SheetsReader:
    """Reads job listings from a Google Sheet."""

    def __init__(
        self,
        sheet_id: str,
        service_account_email: str,
        private_key: str,
        sheet_name: str = "Opportunities",
    ) -> None:
        self._client = _create_sheets_client(service_account_email, private_key)
        self._sheet_id = sheet_id
        self._sheet_name = sheet_name

    def _get_worksheet(self) -> gspread.Worksheet:
        spreadsheet = self._client.open_by_key(self._sheet_id)
        return spreadsheet.worksheet(self._sheet_name)

    def get_all_jobs(self) -> List[Job]:
        worksheet = self._get_worksheet()
        all_rows = worksheet.get_all_values()
        if len(all_rows) <= 1:
            return []
        return [_row_to_job(row) for row in all_rows[1:] if row and row[0].strip()]

    def get_job_by_id(self, unique_id: str) -> Optional[Job]:
        worksheet = self._get_worksheet()
        try:
            cell = worksheet.find(unique_id, in_column=1)
            if cell is None:
                return None
            row = worksheet.row_values(cell.row)
            return _row_to_job(row)
        except gspread.exceptions.CellNotFound:
            return None
