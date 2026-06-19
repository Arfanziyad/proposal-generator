from __future__ import annotations

from proposal_generator.models import Job


def build_proposal_prompt(job: Job, company_info: dict) -> str:
    skills_section = ", ".join(job.skills) if job.skills else "Not specified"
    budget_section = _format_budget(job)
    categories_section = ", ".join(job.category) if job.category else "Not specified"

    return f"""You are a professional proposal writer for {company_info['name']}, a {company_info['tagline']}.

Your task: Write a compelling freelance proposal for the following job listing.

=== JOB DETAILS ===
Title: {job.title}
Platform: {job.source}
Required Skills: {skills_section}
Categories: {categories_section}
Budget: {budget_section}
Client Country: {job.client_country or 'Not specified'}
Job URL: {job.job_url}

=== JOB DESCRIPTION ===
{job.description}

=== ABOUT THE COMPANY ===
{company_info['description']}

Our services include:
{chr(10).join(f'- {s}' for s in company_info['services'])}

Our value proposition:
{company_info['proposition']}

=== INSTRUCTIONS ===
Write a professional, concise proposal that:
1. Opens with a brief, confident introduction (1-2 sentences)
2. Demonstrates understanding of the client's specific needs based on the description
3. Outlines a clear approach to solving their problem (3-4 bullet points or short paragraphs)
4. Mentions relevant experience or capabilities that match the required skills
5. Includes a realistic timeline estimate based on the scope
6. Ends with a clear call to action

Style guidelines:
- Be professional but personable — avoid overly corporate language
- Be specific to THIS job — do not write a generic proposal
- Keep it under 400 words
- Do NOT use placeholders like [Client Name] — address them as "you" or "your team"
- Do NOT invent specific past projects — speak to capabilities and process
- Format as clean paragraphs suitable for pasting into a proposal form

Write the proposal now:"""


def _format_budget(job: Job) -> str:
    if job.budget_min is not None and job.budget_max is not None:
        if job.budget_min == job.budget_max:
            return f"{job.currency or '$'}{job.budget_min:,.0f}"
        return f"{job.currency or '$'}{job.budget_min:,.0f} - {job.currency or '$'}{job.budget_max:,.0f}"
    if job.budget_min is not None:
        return f"{job.currency or '$'}{job.budget_min:,.0f}+"
    if job.budget_max is not None:
        return f"Up to {job.currency or '$'}{job.budget_max:,.0f}"
    return "Not specified"
