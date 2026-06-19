from __future__ import annotations

import argparse
import sys

from proposal_generator.settings import get_settings
from proposal_generator.sheets_reader import SheetsReader
from proposal_generator.llm_client import ProposalGenerator
from proposal_generator.proposal_manager import ProposalManager


def _build_manager() -> ProposalManager:
    settings = get_settings()

    if not settings.google_sheet_id:
        print("[ERROR] GOOGLE_SHEET_ID not set in .env", file=sys.stderr)
        sys.exit(1)
    if not settings.google_service_account_email:
        print("[ERROR] GOOGLE_SERVICE_ACCOUNT_EMAIL not set in .env", file=sys.stderr)
        sys.exit(1)
    if not settings.google_private_key:
        print("[ERROR] GOOGLE_PRIVATE_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    api_key = settings.active_api_key
    if not api_key:
        print(
            f"[ERROR] No API key for provider '{settings.llm_provider}'. "
            f"Set the corresponding key in .env",
            file=sys.stderr,
        )
        sys.exit(1)

    sheets = SheetsReader(
        sheet_id=settings.google_sheet_id,
        service_account_email=settings.google_service_account_email,
        private_key=settings.normalized_private_key,
        sheet_name=settings.sheet_name,
    )

    llm = ProposalGenerator(
        provider=settings.llm_provider,
        api_key=api_key,
        model=settings.default_model,
    )

    return ProposalManager(
        sheets_reader=sheets,
        llm_generator=llm,
        proposals_dir=settings.proposals_dir,
    )


def _handle_generate(args: argparse.Namespace) -> None:
    manager = _build_manager()

    if args.job_id:
        try:
            proposal = manager.generate_for_job(args.job_id)
            print(f"[OK] Generated proposal {proposal.proposal_id}")
            print(f"     Job:   {proposal.job_title}")
            print(f"     PDF:   {proposal.pdf_path}")
        except ValueError as e:
            print(f"[ERROR] {e}", file=sys.stderr)
            sys.exit(1)
    elif args.all:
        print("Generating proposals for all jobs without existing proposals...")
        proposals = manager.generate_for_all_pending()
        print(f"[OK] Generated {len(proposals)} proposal(s)")
        for p in proposals:
            print(f"  - {p.proposal_id}: {p.job_title} -> {p.pdf_path}")
    else:
        print("Specify --job-id <id> or --all", file=sys.stderr)
        sys.exit(1)


def _handle_list(args: argparse.Namespace) -> None:
    manager = _build_manager()
    proposals = manager.list_proposals(args.status)

    if not proposals:
        print("No proposals found.")
        return

    print(f"{'ID':<20} {'Status':<18} {'Source':<12} {'Job Title'}")
    print("-" * 80)
    for p in proposals:
        print(f"{p.proposal_id:<20} {p.status.value:<18} {p.source:<12} {p.job_title}")


def _handle_approve(args: argparse.Namespace) -> None:
    manager = _build_manager()
    try:
        proposal = manager.approve(args.proposal_id)
        print(f"[OK] Approved proposal {proposal.proposal_id}")
        print(f"     Job: {proposal.job_title}")
        print(f"     PDF: {proposal.pdf_path}")
    except ValueError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)


def _handle_submit(args: argparse.Namespace) -> None:
    manager = _build_manager()
    try:
        instructions = manager.get_submission_instructions(args.proposal_id)
    except ValueError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    print("=" * 60)
    print(f"  SUBMISSION INSTRUCTIONS — {instructions['proposal_id']}")
    print("=" * 60)
    print()
    print(f"Job:      {instructions['job_title']}")
    print(f"Platform: {instructions['platform']}")
    print(f"URL:      {instructions['job_url']}")
    print()
    print("-" * 60)
    print("COVER LETTER (copy & paste into proposal form):")
    print("-" * 60)
    print()
    print(instructions["cover_letter_text"])
    print()
    print("-" * 60)
    print(f"ATTACH PDF:  {instructions['pdf_path']}")
    print("-" * 60)
    print()
    print("STEPS:")
    print(instructions["instructions"])


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="proposal-gen",
        description="AI-powered freelance proposal generator with PDF output",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # generate
    gen_parser = subparsers.add_parser("generate", help="Generate proposals")
    gen_parser.add_argument("--job-id", help="Generate for a specific job unique ID")
    gen_parser.add_argument(
        "--all", action="store_true", help="Generate for all pending jobs"
    )

    # list
    list_parser = subparsers.add_parser("list", help="List proposals")
    list_parser.add_argument(
        "--status", help="Filter by status (pending, approved, ready_to_submit)"
    )

    # approve
    approve_parser = subparsers.add_parser("approve", help="Approve a proposal")
    approve_parser.add_argument("proposal_id", help="Proposal ID to approve")

    # submit
    submit_parser = subparsers.add_parser(
        "submit", help="Show submission instructions"
    )
    submit_parser.add_argument("proposal_id", help="Proposal ID to submit")

    args = parser.parse_args()

    handlers = {
        "generate": _handle_generate,
        "list": _handle_list,
        "approve": _handle_approve,
        "submit": _handle_submit,
    }
    handlers[args.command](args)


if __name__ == "__main__":
    main()
