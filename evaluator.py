import time
from typing import Literal
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

MODEL_FALLBACK_CHAIN = [
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
]


class JobEvaluation(BaseModel):
    work_arrangement: Literal["Remote", "Hybrid", "Onsite", "Not specified"] = Field(
        description="Work arrangement explicitly stated in the job description."
    )
    published_compensation: str = Field(
        description="Exact compensation/salary range if explicitly stated in the text; otherwise 'Not disclosed'. Never estimate or guess."
    )
    backend_match: bool = Field(
        description="True if the role involves building or scaling backend services or APIs."
    )
    distributed_systems_match: bool = Field(
        description="True if the role involves distributed systems, large-scale data/compute infrastructure, concurrency, or fault-tolerant systems."
    )
    ai_engineering_match: bool = Field(
        description="True ONLY if the role involves meaningful AI engineering (building AI-powered backend services, model serving, retrieval/RAG systems, or AI/ML platform infrastructure). False if AI is only mentioned as a general company buzzword or coding assistant."
    )
    overall_score: int = Field(
        description="Role technical match score from 1 to 10 for backend, distributed systems, and meaningful AI work."
    )
    company_score: int = Field(
        description="Employer quality score from 1 to 10 based on reputation for software engineering culture, compensation tier, employee benefits, work-life balance, and growth (9-10 for top Fortune/Tier-1 product tech companies; lower for generic IT staffing/service firms)."
    )
    company_notes: str = Field(
        description="1-sentence summary of the company's tier (e.g., Fortune 500 / Tier-1 Product Tech / AI Leader) across work culture, pay scale reputation, tech bar, and benefits."
    )
    match_explanation: str = Field(
        description="Concise 2-3 sentence evidence-based explanation of why the role matches or misses the backend, distributed systems, and AI criteria."
    )


def evaluate_job(job: dict) -> JobEvaluation:
    """Evaluate both the role and company tier using a fallback chain of Gemini models."""
    client = genai.Client()

    prompt = f"""
You are evaluating a software engineering job posting for a senior engineer.
1. For role responsibilities and published_compensation, use ONLY facts explicitly present in the job description below. Do not invent salary numbers.
2. For company_score and company_notes, evaluate the employer ({job['company']}) based on its industry reputation for engineering culture, pay scale tier, work-life balance, benefits, and career growth.

Job Title: {job['title']}
Company: {job['company']}
Location: {job['location']}

Job Description:
{job['description']}
"""

    last_error = None
    for model_name in list(MODEL_FALLBACK_CHAIN):
        start_time = time.perf_counter()
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=JobEvaluation,
                    temperature=0.1,
                    thinking_config=types.ThinkingConfig(thinking_budget=256),
                ),
            )
            elapsed = time.perf_counter() - start_time
            usage = response.usage_metadata
            in_tok = getattr(usage, "prompt_token_count", 0) or 0
            think_tok = getattr(usage, "thoughts_token_count", 0) or 0
            out_tok = getattr(usage, "candidates_token_count", 0) or 0

            print(
                f"[Evaluator] Completed using '{model_name}' in {elapsed:.1f}s "
                f"(input={in_tok}, thinking={think_tok}, output={out_tok} tokens)"
            )

            if model_name != MODEL_FALLBACK_CHAIN[0]:
                MODEL_FALLBACK_CHAIN.remove(model_name)
                MODEL_FALLBACK_CHAIN.insert(0, model_name)

            return JobEvaluation.model_validate_json(response.text)
        except Exception as exc:
            elapsed = time.perf_counter() - start_time
            print(f"[Evaluator] '{model_name}' failed after {elapsed:.1f}s, trying next fallback...")
            last_error = exc
            time.sleep(1)

    raise RuntimeError(f"All models in fallback chain failed. Last error: {last_error}")


def evaluate_candidates(candidates: list[dict], max_jobs: int = 8) -> list[dict]:
    """Evaluate up to max_jobs candidates and sort descending by Company + Role score."""
    shortlist = []
    batch = candidates[:max_jobs]

    for index, job in enumerate(batch, start=1):
        print(f"[Evaluator {index}/{len(batch)}] {job['company']} — {job['title']} ({job['location']})...")
        evaluation = evaluate_job(job)
        combined_score = evaluation.company_score + evaluation.overall_score

        shortlist.append({
            **job,
            "work_arrangement": evaluation.work_arrangement,
            "published_compensation": evaluation.published_compensation,
            "backend_match": evaluation.backend_match,
            "distributed_systems_match": evaluation.distributed_systems_match,
            "ai_engineering_match": evaluation.ai_engineering_match,
            "company_score": evaluation.company_score,
            "overall_score": evaluation.overall_score,
            "combined_score": combined_score,
            "company_notes": evaluation.company_notes,
            "match_explanation": evaluation.match_explanation,
        })

        if index < len(batch):
            time.sleep(2)

    # Sort by Location Tier (1 first), then highest Combined Score (Company + Role) descending
    shortlist.sort(
        key=lambda item: (
            item["location_tier"],
            -item["combined_score"],
            -item["company_score"],
        )
    )
    return shortlist