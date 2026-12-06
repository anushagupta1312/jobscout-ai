from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font


def export_to_excel(shortlist: list[dict], output_path: str = "job_shortlist.xlsx") -> Path:
    """Export the evaluated job shortlist to a formatted Excel (.xlsx) file."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Job Shortlist"

    headers = [
        "Company",
        "Job Title",
        "Location",
        "Location Tier",
        "Work Arrangement",
        "Company Score (1-10)",
        "Role Score (1-10)",
        "Combined Score (20)",
        "Company Culture, Pay & Growth Tier",
        "Published Compensation",
        "Backend Match",
        "Distributed Systems Match",
        "Meaningful AI Match",
        "Role Match Explanation",
        "Job & Application Link",
        "Last Checked (UTC)",
    ]
    ws.append(headers)

    for cell in ws[1]:
        cell.font = Font(bold=True)

    for job in shortlist:
        ws.append([
            job.get("company", ""),
            job.get("title", ""),
            job.get("location", ""),
            job.get("location_tier_label", ""),
            job.get("work_arrangement", "Not specified"),
            job.get("company_score", 0),
            job.get("overall_score", 0),
            job.get("combined_score", 0),
            job.get("company_notes", ""),
            job.get("published_compensation", "Not disclosed"),
            "Yes" if job.get("backend_match") else "No",
            "Yes" if job.get("distributed_systems_match") else "No",
            "Yes" if job.get("ai_engineering_match") else "No",
            job.get("match_explanation", ""),
            job.get("url", ""),
            job.get("last_checked", ""),
        ])

        row_idx = ws.max_row
        ws.cell(row=row_idx, column=9).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=row_idx, column=14).alignment = Alignment(wrap_text=True, vertical="top")
        url_cell = ws.cell(row=row_idx, column=15)
        if url_cell.value:
            url_cell.hyperlink = url_cell.value
            url_cell.style = "Hyperlink"

    column_widths = {
        "A": 24,
        "B": 40,
        "C": 22,
        "D": 22,
        "E": 18,
        "F": 20,
        "G": 18,
        "H": 20,
        "I": 48,
        "J": 24,
        "K": 15,
        "L": 22,
        "M": 18,
        "N": 65,
        "O": 45,
        "P": 26,
    }
    for col_letter, width in column_widths.items():
        ws.column_dimensions[col_letter].width = width

    file_path = Path(output_path)
    wb.save(file_path)
    return file_path