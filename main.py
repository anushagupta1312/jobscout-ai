from collector import fetch_google_jobs_search, fetch_greenhouse_jobs
from evaluator import evaluate_candidates
from parser import normalize_and_filter_jobs
from reporter import export_to_excel

# 1. Broad role-based queries (discovers Fortune 500 & top tech companies hiring in Bengaluru)
DISCOVERY_QUERIES = [
    "Senior Software Engineer Backend Distributed Systems Bengaluru",
    "Senior Software Engineer AI Platform Machine Learning Bengaluru",
]

# 2. Direct official Greenhouse boards of top engineering companies with Bengaluru hubs
GREENHOUSE_BOARDS = [
    "databricks",
    "gleanwork",
    "rubrik",
    "stripe",
    "cloudflare",
]


def run_pipeline() -> None:
    all_candidates = []

    # Collect from broad Google Jobs search (covers Google, Adobe, PayPal, Atlassian, Microsoft, etc.)
    for query in DISCOVERY_QUERIES:
        snapshot = fetch_google_jobs_search(query)
        candidates = normalize_and_filter_jobs(snapshot)
        print(f"[Parser] Google Jobs '{query}': {len(candidates)} IC roles")
        all_candidates.extend(candidates)

    # Collect from direct Greenhouse boards
    for board in GREENHOUSE_BOARDS:
        snapshot = fetch_greenhouse_jobs(board)
        candidates = normalize_and_filter_jobs(snapshot)
        tier_1 = sum(1 for j in candidates if j["location_tier"] == 1)
        print(f"[Parser] Greenhouse '{board}': {len(candidates)} IC roles ({tier_1} in Bengaluru)")
        all_candidates.extend(candidates)

    # Sort combined pool by Location Tier (1 first), then AI/Distributed signal score
    all_candidates.sort(key=lambda item: (item["location_tier"], -item["signal_score"]))
    print(f"\n[Pipeline] Total integrated candidates collected: {len(all_candidates)}\n")

    if not all_candidates:
        print("[Pipeline] No matching candidates found.")
        return

    # Evaluate top 8 candidates and sort descending by (Company Score + Role Score)
    shortlist = evaluate_candidates(all_candidates, max_jobs=8)
    excel_file = export_to_excel(shortlist)
    print(f"\n[Reporter] Success! Saved {len(shortlist)} ranked roles to: {excel_file.resolve()}")


if __name__ == "__main__":
    run_pipeline()