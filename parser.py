import hashlib
import html
import re

INCLUDE_TITLE_KEYWORDS = (
    "software",
    "backend",
    "distributed",
    "systems",
    "platform",
    "infrastructure",
    "ai",
    "ml",
    "machine learning",
    "data engineer",
    "staff engineer",
    "principal engineer",
    "senior engineer",
)

EXCLUDE_TITLE_KEYWORDS = (
    "intern",
    "new grad",
    "university",
    "junior",
    "manager",
    "director",
    "technical solutions",
    "sales",
    "account",
    "solutions architect",
    "field",
    "customer",
    "support",
    "recruiter",
    "marketing",
    "legal",
    "finance",
)

PRIORITY_SIGNAL_KEYWORDS = (
    "model serving",
    "inference",
    "retrieval",
    "rag",
    "llm",
    "genai",
    "generative ai",
    "ai platform",
    "machine learning",
    "distributed systems",
    "high availability",
    "microservices",
)


def clean_html_text(raw_html: str) -> str:
    """Convert Greenhouse HTML-escaped content into clean plain text."""
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    without_tags = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", without_tags).strip()


def get_location_tier(location_name: str) -> tuple[int, str]:
    """Assign location priority based on preferences:
    Tier 1: Bengaluru / Bangalore, India
    Tier 2: Other India locations or Remote
    Tier 3: Outside India
    """
    loc = location_name.lower()
    if "bengaluru" in loc or "bangalore" in loc:
        return 1, "Tier 1: Bengaluru, India"

    india_or_remote = (
        "india",
        "hyderabad",
        "pune",
        "mumbai",
        "gurugram",
        "gurgaon",
        "noida",
        "chennai",
        "delhi",
        "remote",
    )
    if any(keyword in loc for keyword in india_or_remote):
        return 2, "Tier 2: Other India / Remote"

    return 3, "Tier 3: Outside India"


def is_target_engineering_title(title: str) -> bool:
    """Keep core IC engineering titles and exclude management, sales, support, or intern roles."""
    t = title.lower()
    if any(bad in t for bad in EXCLUDE_TITLE_KEYWORDS):
        return False
    return any(good in t for good in INCLUDE_TITLE_KEYWORDS)


def compute_signal_score(title: str, description: str) -> int:
    """Count how many AI and distributed-systems signal keywords appear in the role."""
    combined = f"{title} {description}".lower()
    return sum(1 for kw in PRIORITY_SIGNAL_KEYWORDS if kw in combined)


def normalize_and_filter_jobs(snapshot: dict) -> list[dict]:
    """Normalize raw jobs, deduplicate exact content clones, and rank candidates."""
    raw_jobs = snapshot["payload"].get("jobs", [])
    default_company = snapshot.get("board_token", "unknown").capitalize()
    collected_at = snapshot.get("collected_at", "")

    candidates = []
    seen_content_hashes = set()

    for job in raw_jobs:
        title = job.get("title", "")
        if not is_target_engineering_title(title):
            continue

        company = job.get("company_name") or default_company
        clean_desc = clean_html_text(job.get("content", ""))
        location_name = job.get("location", {}).get("name", "Unknown")

        # Only deduplicate if company, location, AND exact description text are 100% identical
        fingerprint = hashlib.sha256(
            f"{company}|{location_name}|{clean_desc}".encode("utf-8")
        ).hexdigest()
        if fingerprint in seen_content_hashes:
            continue
        seen_content_hashes.add(fingerprint)

        tier_num, tier_label = get_location_tier(location_name)
        signal_score = compute_signal_score(title, clean_desc)

        candidates.append({
            "job_id": job.get("id"),
            "company": company,
            "title": title,
            "location": location_name,
            "location_tier": tier_num,
            "location_tier_label": tier_label,
            "signal_score": signal_score,
            "url": job.get("absolute_url", ""),
            "updated_at": job.get("updated_at", ""),
            "last_checked": collected_at,
            "description": clean_desc,
        })

    # Sort by location_tier ascending (1 first), then highest AI/distributed signal_score
    candidates.sort(key=lambda item: (item["location_tier"], -item["signal_score"]))
    return candidates