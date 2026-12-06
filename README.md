# JobScout AI

A Python pipeline that collects software engineering job postings from Google Jobs and Greenhouse boards, filters and ranks IC engineering roles, evaluates top candidates using Gemini structured outputs, and exports a formatted Excel shortlist.

## Project Structure

- `main.py` — Runs the end-to-end pipeline across discovery queries and configured Greenhouse boards, evaluates the top 8 candidates, and writes the ranked shortlist.
- `collector.py` — Fetches job postings from the SerpApi Google Jobs endpoint (`fetch_google_jobs_search`) and Greenhouse Boards API (`fetch_greenhouse_jobs`), saving raw JSON snapshots under `data/raw/`.
- `parser.py` — Strips HTML from descriptions, filters for IC engineering roles, deduplicates identical postings via SHA-256 content hashes, assigns location tiers (Tier 1: Bengaluru, Tier 2: Other India / Remote, Tier 3: Outside India), and scores AI/distributed-systems keywords.
- `evaluator.py` — Evaluates candidate roles and company tiers into a `JobEvaluation` Pydantic schema using a Gemini model fallback chain.
- `reporter.py` — Exports the evaluated shortlist to `job_shortlist.xlsx` with wrapped text columns and clickable application hyperlinks.

## Setup

1. Create and activate a Python 3.12+ virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Set the required environment variables in PowerShell:

   ```powershell
   $env:SERPAPI_API_KEY = "your-serpapi-key"
   $env:GEMINI_API_KEY = "your-gemini-api-key"
   ```

## Usage

```powershell
python main.py
```

The ranked shortlist will be saved to `job_shortlist.xlsx` in the project root.
