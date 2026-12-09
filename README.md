# Web Crawler

A concurrent web crawler built in Python with `asyncio` and `aiohttp`.
Crawls a website, extracts structured data from every page, and exports
a sorted JSON report. Also includes graph visualization, scheduled
crawl-and-email automation, and Docker support.

## Features

- **Concurrent crawling** — fetches multiple pages in parallel (`max_concurrency` cap)
- **Bounded crawl** — hard page-count cap (`max_pages`), with graceful drain of in-flight tasks
- **Same-domain restriction** — never leaves the target site
- **URL normalization** — four spellings of the same URL collapse to one
- **Per-page extraction** — heading, first paragraph, outgoing links, external links, images
- **Robots.txt compliance** — respects `Disallow` rules
- **Retry with exponential backoff** — retries transient network failures (DNS, timeouts, socket errors), skips permanent ones (404, non-HTML)
- **Per-domain rate limiting** — ≥1s between hits to the same host
- **JSON report** — sorted by URL, indented, UTF-8, safe for `jq` / `pandas` / `git diff`
- **Graph visualization** — PageRank, orphan pages, hub detection, PNG rendering
- **Scheduled crawls + email** — run on a timer, email the JSON report as an attachment
- **Docker** — one-command deployment without Python installed

## Requirements

- **Python 3.13** (pinned via `.python-version`)
- **[uv](https://github.com/astral-sh/uv)** for dependency management
- **Docker** (optional, for containerized deployment)
- **SMTP credentials** (optional, for the scheduler's email feature)

## Quick Start

```bash
git clone https://github.com/Mikhael913/webcrawler.git
cd webcrawler
uv sync
uv run main.py https://example.com

This creates report.json in the current directory.

Usage
Copy
uv run main.py <base_url> [max_concurrency] [max_pages]
Argument	Default	Meaning
base_url	(required)	The URL to start crawling from
max_concurrency	5	Number of pages fetched concurrently
max_pages	100	Maximum number of pages to crawl
Examples
Copy
bash
# Crawl with defaults (5 concurrent, 100 page cap)
uv run main.py https://example.com

# Crawl 3 at a time, stop after 10 pages
uv run main.py https://example.com 3 10

# Crawl 10 at a time, cap at 500 pages
uv run main.py https://example.com 10 500
Graph Visualization
Build a link graph and analyses from an existing report.json:

Copy
bash
uv run graph.py
This prints graph metrics (page count, orphan pages, hub pages, PageRank ranking) and saves link_graph.png.

Requires scipy (already in pyproject.toml) for PageRank.

Scheduled Crawls + Email
Run the crawler on a timer and email the JSON report as an attachment.

1. Configure
Copy
bash
cp .env.example .env
Edit .env and fill in:

Copy
bash
CRAWL_URL=https://example.com/
CRAWL_INTERVAL_HOURS=24
CRAWL_MAX_PAGES=100
CRAWL_CONCURRENCY=5

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASSWORD=your-16-char-app-password
EMAIL_FROM=you@gmail.com
EMAIL_TO=you@gmail.com
Gmail users: generate an App Password at https://myaccount.google.com/apppasswords (requires 2FA). Paste it without spaces.

2. Run once (for testing)
Copy
bash
uv run scheduler.py once
3. Run forever (daemon mode)
Copy
bash
uv run scheduler.py
Runs immediately, then sleeps CRAWL_INTERVAL_HOURS between cycles. Ctrl+C to stop.

Docker
Build once:

Copy
bash
docker build -t webcrawler:latest .
Run a single crawl (cron-style):

Copy
bash
docker run --rm \
  --env-file .env \
  -v "$(pwd)/reports:/app/reports" \
  -e REPORT_PATH=/app/reports/report.json \
  webcrawler:latest \
  python scheduler.py once
Or use Docker Compose:

Copy
bash
# One-shot crawl
docker compose run --rm crawler-once

# Long-running daemon
docker compose --profile daemon up -d
The Docker image:

Pins Python 3.13 via .python-version
Installs deps from uv.lock (reproducible)
Never contains .env — env vars come from --env-file at runtime
Project Structure
Copy
.
├── crawl.py            # Core crawler: extraction + AsyncCrawler class
├── main.py             # CLI entry point
├── models.py           # PageData TypedDict (shared data shape)
├── json_report.py      # report.json writer (sorted, indented, UTF-8)
├── scheduler.py        # Timer + email automation
├── graph.py            # networkx link analysis + PNG rendering
├── test_crawl.py       # ~42 unit tests
├── pyproject.toml      # Project metadata + dependencies
├── uv.lock             # Locked dependency graph
├── .python-version     # Python version pin (3.13)
├── Dockerfile          # Multi-stage build
├── .dockerignore       # Never ships .env, .venv, or .git
├── docker-compose.yml  # One-shot + daemon services
├── .env.example        # Template (never commit .env)
└── .gitignore          # Ignores .env, .venv, report.json, etc.
Testing
Copy
bash
uv run -m unittest -v
~42 unit tests cover URL normalization, HTML extraction, external link filtering, and the PageData contract.

Report Format
report.json is a JSON array of page objects, sorted by URL:

Copy
json
[
  {
    "url": "https://example.com/",
    "heading": "Welcome",
    "first_paragraph": "The first paragraph...",
    "outgoing_links": [
      "https://example.com/about",
      "https://twitter.com/example"
    ],
    "external_links": [
      "https://twitter.com/example"
    ],
    "image_urls": [
      "https://example.com/logo.svg"
    ]
  }
]
All *_links and image_urls are absolute URLs (relative paths resolved against the page's URL).

Environment Variables
All configurable via .env (local) or --env-file (Docker):

Variable	Default	Purpose
CRAWL_URL	(learnwebscraping.dev)	URL to crawl
CRAWL_INTERVAL_HOURS	24	Hours between scheduled runs
CRAWL_MAX_PAGES	100	Page cap per crawl
CRAWL_CONCURRENCY	5	Concurrent fetches
SMTP_HOST	smtp.gmail.com	SMTP server
SMTP_PORT	587	SMTP port (587 = STARTTLS, 465 = implicit TLS)
SMTP_USER	(empty)	SMTP username
SMTP_PASSWORD	(empty)	SMTP password (Gmail: App Password)
EMAIL_FROM	SMTP_USER	From address
EMAIL_TO	(empty)	Report recipient
REPORT_PATH	report.json	Where to write the report
Security note: .env is gitignored. Set real credentials only in .env (local) or via --env-file (Docker). Never commit secrets.

Limitations
No JavaScript rendering — only static HTML is parsed
No sitemap.xml output (would be a next step, easy to add from report.json)
No incremental crawl (each run starts from scratch)
robots.txt is fetched once at crawl start (rotation mid-crawl not handled)
Subdomains count as external per strict netloc comparison

License
MIT
