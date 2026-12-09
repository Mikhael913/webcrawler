import json

from models import PageData

# ---  Write json report function ---

def write_json_report(
    page_data: dict[str, PageData],
    filename: str = "report.json",
) -> None:
    pages = sorted(page_data.values(), key=lambda p: p["url"])
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=2, ensure_ascii=False)
    print(f"Report written to {filename}")
