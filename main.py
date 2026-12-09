import sys
import asyncio
from crawl import crawl_site_async
from json_report import write_json_report


async def main() -> None:
# If the number of CLI arguments is less than 2, print "no website provided" and exit with code 1.
    if len(sys.argv) < 2:
        print("no website provided")
        sys.exit(1)

# If the number of CLI arguments is more than 4, print "too many arguments provided" and exit with code 1.
    elif len(sys.argv) > 4:
        print("too many arguments provided")
        sys.exit(1)

# If we have exactly two CLI arguments, the second is the BASE_URL, so print a message letting the user know the crawler is starting at that URL: starting crawl of: BASE_URL, where BASE_URL is the URL provided as the CLI argument.
    base_url = sys.argv[1]

# new try segment to address concurrency spiel
    try:
        max_concurrency = int(sys.argv[2]) if len(sys.argv) > 2 else 4
        max_pages = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    except ValueError:
        print("max_concurrency and max_pages must be integers")
        sys.exit(1)
    print(f"starting crawl of: {base_url}")
    print(f" max_concurrency={max_concurrency} max_pages={max_pages}")
# crawl_page + report execution
    page_data = await crawl_site_async(base_url, max_concurrency,max_pages)

    write_json_report(page_data) # --transcribing information into json reporting
    print(f"\n=== Crawl complete: {len(page_data)} pages exported to report.json ===\n")


if __name__ == "__main__":
    asyncio.run(main())
