from datetime import datetime, timezone
import json
import os
from pathlib import Path
import httpx


def fetch_greenhouse_jobs(board_token: str) -> dict:
    """Fetch the latest published jobs from Greenhouse and save a raw snapshot."""
    print(f"[Collector] Fetching latest Greenhouse jobs for '{board_token}'...")
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
    response = httpx.get(url, params={"content": "true"}, timeout=30.0)
    response.raise_for_status()

    snapshot = {
        "source": "greenhouse",
        "board_token": board_token,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "payload": response.json(),
    }

    snapshot_path = Path(f"data/raw/{board_token}_jobs.json")
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    return snapshot


def fetch_google_jobs_search(query: str) -> dict:
    """Fetch jobs across Big Tech & platforms (LinkedIn, Naukri, Company Portals) via Google Jobs."""
    api_key = os.environ.get("SERPAPI_API_KEY")
    if not api_key:
        raise RuntimeError("SERPAPI_API_KEY environment variable is not set in PowerShell.")

    print(f"[Collector] Searching Google Jobs for: '{query}'...")
    try:
        response = httpx.get(
            "https://serpapi.com/search",
            params={
                "engine": "google_jobs",
                "q": query,
                "hl": "en",
                "gl": "in",
                "api_key": api_key,
            },
            timeout=60.0,
        )
        response.raise_for_status()
        raw_data = response.json()
    except httpx.HTTPError as exc:
        print(f"[Collector] Warning: Search failed/timed out for '{query}' ({exc}). Skipping.")
        return {
            "source": "google_jobs",
            "board_token": "google_jobs_search",
            "collected_at": datetime.now(timezone.utc).isoformat(),
            "payload": {"jobs": []},
        }

    # Adapter Pattern: map Google Jobs fields into the same schema parser.py expects
    adapted_jobs = []
    for item in raw_data.get("jobs_results", []):
        apply_options = item.get("apply_options", [])
        apply_link = (
            apply_options[0].get("link", "")
            if apply_options
            else item.get("share_link", "")
        )
        company = item.get("company_name", "Unknown")
        via = item.get("via", "")
        company_label = f"{company} ({via})" if via else company

        adapted_jobs.append({
            "id": item.get("job_id", ""),
            "company_name": company_label,
            "title": item.get("title", ""),
            "location": {"name": item.get("location", "Bengaluru, India")},
            "updated_at": item.get("detected_extensions", {}).get("posted_at", ""),
            "absolute_url": apply_link,
            "content": item.get("description", ""),
        })

    snapshot = {
        "source": "google_jobs",
        "board_token": "google_jobs_search",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "payload": {"jobs": adapted_jobs},
    }

    snapshot_path = Path("data/raw/google_jobs_search.json")
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    return snapshot