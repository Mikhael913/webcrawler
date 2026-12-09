import asyncio
import aiohttp


from urllib.parse import urlsplit, urljoin
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup, Tag

from models import PageData


def extract_page_data(html: str, page_url: str) -> PageData:
    return {
        "url": page_url,
        "heading": get_heading_from_html(html),
        "first_paragraph": get_first_paragraph_from_html(html),
        "outgoing_links": get_urls_from_html(html, page_url),
        "image_urls": get_images_from_html(html, page_url),
        "external_links": get_external_links_from_html(html, page_url),   # ← ADDED
    }

#=== tests ===
def normalize_url(url: str) -> str:
    split = urlsplit(url)
    host = split.netloc.lower()
    path = split.path.rstrip("/")
    return host + path

def get_heading_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    h1 = soup.find("h1")
    if isinstance(h1, Tag):
        return h1.get_text(strip=True)

    h2 = soup.find("h2")
    if isinstance(h2, Tag):
        return h2.get_text(strip=True)

    return ""


def get_first_paragraph_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    main = soup.find("main")
    if isinstance(main, Tag):
        main_p = main.find("p")
        if isinstance(main_p, Tag):
            return main_p.get_text(strip=True)
        # <main> exists but has no <p>: fall through to global search.

    first_p = soup.find("p")
    if isinstance(first_p, Tag):
        return first_p.get_text(strip=True)

    return ""

def get_urls_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    urls: list[str] = []
    for a in soup.find_all("a"):
        href = a.get("href")
        if href:
            urls.append(urljoin(base_url, href))
    return urls

#--- External links Extraction function ---
def get_external_links_from_html(html: str, base_url: str) -> list[str]:
    """Return only <a href> URLs whose host differs from base_url's host."""
    base_host = urlsplit(base_url).netloc
    all_links = get_urls_from_html(html, base_url)
    return [u for u in all_links if urlsplit(u).netloc != base_host]

def get_images_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    images: list[str] = []
    for img in soup.find_all("img"):
        src = img.get("src")
        if src:
            images.append(urljoin(base_url, src))
    return images

#==== definition for Agent in performing get_html =====
def get_html(url: str) -> str:
    response = requests.get(
        url,
        headers={"User-Agent": "BootCrawler/1.0"},
    )
    response.raise_for_status()

    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type:
        raise ValueError(f"Non-HTML content-type: {content_type!r}")

    return response.text

#=== definition for crwal_page ===
def crawl_page(
    base_url: str,
    current_url: str | None = None,
    page_data: dict[str, PageData] | None = None,
) -> dict[str, PageData]:
    # Defaults (avoid mutable-default-args trap)
    if current_url is None:
        current_url = base_url
    if page_data is None:
        page_data = {}

    # GATE 1: same-domain restriction
    base_host = urlsplit(base_url).netloc
    current_host = urlsplit(current_url).netloc
    if base_host != current_host:
        return page_data

    # GATE 2: visited restriction
    normalized = normalize_url(current_url)
    if normalized in page_data:
        return page_data

    # Fetch
    print(f"crawling: {current_url}")
    try:
        html = get_html(current_url)
    except Exception as e:
        # Don't crash the whole crawl for one bad page
        print(f"  error crawling {current_url}: {e}")
        return page_data

    # Extract + store
    data = extract_page_data(html, current_url)
    page_data[normalized] = data

    # GATE 3 + recursion: leaf pages fall through naturally
    for link in data["outgoing_links"]:
        crawl_page(base_url, link, page_data)

    return page_data

#=== asyncio class ===
class AsyncCrawler:
    def __init__(
        self,
        base_url: str,
        max_concurrency: int = 5,
        max_pages: int = 100,
    ) -> None:
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).netloc
        self.page_data: dict[str, PageData] = {}
        self.visited: set[str] = set()
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.session: aiohttp.ClientSession | None = None
        # ── new in this lesson, stop gap for max number of pages
        self.max_pages = max_pages
        self.should_stop = False
        self.all_tasks: set[asyncio.Task] = set()
        #--- Robot.txt compliance ---
        self.robots: RobotFileParser | None = None
        #--- per-domain rate limiting ---
        self._last_hit: dict[str, float] = {}


    async def __aenter__(self) -> "AsyncCrawler":
        timeout = aiohttp.ClientTimeout(total=30, connect=10, sock_read=20)
        self.session = aiohttp.ClientSession(timeout=timeout)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.session is not None:
            await self.session.close()

    #--- per-domain rate limiting----
    async def _rate_limit(self, url: str) -> None:
        """Ensure at least 1s between hits to the same host."""
        host = urlsplit(url).netloc
        now = asyncio.get_event_loop().time()
        last = self._last_hit.get(host, 0)
        wait = 1.0 - (now - last)
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_hit[host] = asyncio.get_event_loop().time()
    #--- per-domain rate limiting----

#---- robot.txt compliance ----
    async def _load_robots(self) -> None:
        """Fetch and parse robots.txt once at crawl start."""
        robots_url = urljoin(self.base_url, "/robots.txt")
        try:
            # Use the raw fetch (no HTML content-type check) — robots.txt is text/plain
            async with self.session.get(robots_url) as response:
                if response.status >= 400:
                    self.robots = None  # missing robots.txt → allow all
                    return
                text = await response.text()
            parser = RobotFileParser()
            parser.parse(text.splitlines())
            self.robots = parser
        except Exception as e:
                # Network error fetching robots.txt — treat as "allow all"
            print(f" robot.txt fetch failed ({e}); allowing all")
            self.robots = None

    def _is_allowed(self, url: str) -> bool:
        if self.robots is None:
            return True
        return self.robots.can_fetch("BootCrawler/1.0", url)
#--- robot.txt compliance end -----

    async def add_page_visit(self, normalized_url: str) -> bool:
        async with self.lock:
            #modified to include stop gap for page crawl
            if self.should_stop:
                return False
            if len(self.visited) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl")
                return False
            if normalized_url in self.visited:
                return False
            self.visited.add(normalized_url)
            return True

    async def get_html(self, url: str) -> str:
        assert self.session is not None, "Use AsyncCrawler inside an `async with` block"
        headers = {"User-Agent": "BootCrawler/1.0"}
        async with self.session.get(url, headers=headers) as response:
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type:
                raise ValueError(
                    f"non-HTML content-type: {content_type!r} for {url}"
                )
            return await response.text()

    #--- retries with exponential backoff ---
    async def get_html_with_retry(self, url: str, max_attempts: int = 3) -> str:
        last_exc: Exception | None = None
        for attempt in range(max_attempts):
            try:
                return await self.get_html(url)
            except (
                aiohttp.ClientConnectorError,
                aiohttp.ServerTimeoutError,
                aiohttp.ClientOSError,
            ) as e:
                # Transient network failure — retry with backoff
                last_exc = e
                if attempt < max_attempts - 1:
                    wait = 2 ** attempt  # 1s, 2s, 4s
                    print(f"  transient error on {url}, retry in {wait}s: {e}")
                    await asyncio.sleep(wait)

            except (aiohttp.ClientResponseError, ValueError) as e:
                # Permanent failure (404, wrong content-type) — don't retry
                raise
        assert last_exec is not None
        raise last_exc  # type: ignore[misc]


    async def crawl_page(self, current_url: str) -> None:
        # new checkpoint pre-Gate 1
        if self.should_stop:
            return

        # GATE 1: same-domain
        if urlsplit(current_url).netloc != self.base_domain:
            return

        if not self._is_allowed(current_url):
            return

        normalized = normalize_url(current_url)

        # GATE 2: atomic "have we seen this?"
        is_new = await self.add_page_visit(normalized)
        if not is_new:
            return

        print(f"crawling: {current_url}")

        # Semaphore ONLY wraps the network fetch.
        async with self.semaphore:
            await self._rate_limit(current_url)
            try:
                html = await self.get_html_with_retry(current_url)
            except Exception as e:
                print(f"  error crawling {current_url}: {e}")
                return

        data = extract_page_data(html, current_url)

        async with self.lock:
            self.page_data[normalized] = data
        if self.should_stop: # new checkpoint, gate 3
            return
        # Fan-out: spawn all children concurrently, then wait.
        tasks : list[asyncio.Task] = []
        for link in data["outgoing_links"]:
             task = asyncio.create_task(self.crawl_page(link))
             self.all_tasks.add(task)
             task.add_done_callback(self.all_tasks.discard)
             tasks.append(task)
        if tasks:
            await asyncio.gather(*tasks)

    async def crawl(self) -> dict[str, PageData]:
        await self._load_robots()
        await self.crawl_page(self.base_url)
        return self.page_data


async def crawl_site_async(
    base_url: str,
    max_concurrency: int = 5,
    max_pages: int = 100, #new stop gap parameter
) -> dict[str, PageData]:
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()
