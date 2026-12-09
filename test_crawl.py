import unittest
from crawl import (
    normalize_url,
    get_heading_from_html,
    get_first_paragraph_from_html,
    get_images_from_html,
    get_urls_from_html,
    get_external_links_from_html,   # NEW
    extract_page_data,
)


class TestCrawl(unittest.TestCase):

    # --- Core: the four variants from the lesson all normalize the same ---
    def test_normalize_url_strips_scheme_and_trailing_slash(self):
        self.assertEqual(
            normalize_url("https://www.boot.dev/blog/path/"),
            "www.boot.dev/blog/path",
        )

    def test_normalize_url_without_trailing_slash(self):
        self.assertEqual(
            normalize_url("https://www.boot.dev/blog/path"),
            "www.boot.dev/blog/path",
        )

    def test_normalize_url_uses_http(self):
        self.assertEqual(
            normalize_url("http://www.boot.dev/blog/path"),
            "www.boot.dev/blog/path",
        )

    def test_normalize_url_http_and_trailing_slash(self):
        self.assertEqual(
            normalize_url("http://www.boot.dev/blog/path/"),
            "www.boot.dev/blog/path",
        )

    # --- Edge cases ---
    def test_normalize_url_lowercases_host(self):
        self.assertEqual(
            normalize_url("https://WWW.Boot.Dev/blog/path"),
            "www.boot.dev/blog/path",
        )

    def test_normalize_url_root_with_slash(self):
        self.assertEqual(
            normalize_url("https://www.boot.dev/"),
            "www.boot.dev",
        )

    def test_normalize_url_root_without_slash(self):
        self.assertEqual(
            normalize_url("https://www.boot.dev"),
            "www.boot.dev",
        )

    def test_normalize_url_multiple_trailing_slashes(self):
        self.assertEqual(
            normalize_url("https://www.boot.dev/blog/path///"),
            "www.boot.dev/blog/path",
        )

    def test_normalize_url_all_variants_collapse(self):
        variants = [
            "https://www.boot.dev/blog/path/",
            "https://www.boot.dev/blog/path",
            "http://www.boot.dev/blog/path/",
            "http://www.boot.dev/blog/path",
        ]
        expected = "www.boot.dev/blog/path"
        for v in variants:
            with self.subTest(variant=v):
                self.assertEqual(normalize_url(v), expected)

    # ===== get_heading_from_html =====
    def test_get_heading_h1_present(self):
        html = "<html><body><h1>Test Title</h1></body></html>"
        self.assertEqual(get_heading_from_html(html), "Test Title")

    def test_get_heading_falls_back_to_h2(self):
        html = "<html><body><h2>Fallback Title</h2></body></html>"
        self.assertEqual(get_heading_from_html(html), "Fallback Title")

    def test_get_heading_prefers_h1_over_h2(self):
        html = "<html><body><h2>Sub</h2><h1>Main</h1></body></html>"
        self.assertEqual(get_heading_from_html(html), "Main")

    def test_get_heading_returns_empty_when_missing(self):
        html = "<html><body><p>No headings here.</p></body></html>"
        self.assertEqual(get_heading_from_html(html), "")

    def test_get_heading_strips_whitespace(self):
        html = "<html><body><h1>\n   Padded Title   \n</h1></body></html>"
        self.assertEqual(get_heading_from_html(html), "Padded Title")

    # ===== get_first_paragraph_from_html =====
    def test_get_first_paragraph_basic(self):
        html = "<html><body><p>Hello paragraph.</p></body></html>"
        self.assertEqual(get_first_paragraph_from_html(html), "Hello paragraph.")

    def test_get_first_paragraph_main_priority(self):
        html = """<html><body>
            <p>Outside paragraph.</p>
            <main>
                <p>Main paragraph.</p>
            </main>
        </body></html>"""
        self.assertEqual(get_first_paragraph_from_html(html), "Main paragraph.")

    def test_get_first_paragraph_falls_back_to_body(self):
        html = """<html><body>
            <header><p>Boilerplate.</p></header>
            <p>Real content.</p>
        </body></html>"""
        self.assertEqual(get_first_paragraph_from_html(html), "Boilerplate.")

    def test_get_first_paragraph_empty_when_missing(self):
        html = "<html><body><div>No paragraphs.</div></body></html>"
        self.assertEqual(get_first_paragraph_from_html(html), "")

    def test_get_first_paragraph_main_exists_but_empty(self):
        html = """<html><body>
            <p>Outside paragraph.</p>
            <main></main>
        </body></html>"""
        self.assertEqual(get_first_paragraph_from_html(html), "Outside paragraph.")

    # ===== get_urls_from_html =====
    def test_get_urls_from_html_absolute(self):
        html = '<html><body><a href="https://crawler-test.com"><span>Boot.dev</span></a></body></html>'
        self.assertEqual(
            get_urls_from_html(html, "https://crawler-test.com"),
            ["https://crawler-test.com"],
        )

    def test_get_urls_from_html_root_relative(self):
        html = '<html><body><a href="/about">About</a></body></html>'
        self.assertEqual(
            get_urls_from_html(html, "https://crawler-test.com"),
            ["https://crawler-test.com/about"],
        )

    def test_get_urls_from_html_sibling_relative(self):
        html = '<html><body><a href="page2">Next</a></body></html>'
        self.assertEqual(
            get_urls_from_html(html, "https://crawler-test.com/blog/post"),
            ["https://crawler-test.com/blog/page2"],
        )

    def test_get_urls_from_html_parent_relative(self):
        html = '<html><body><a href="../up">Up</a></body></html>'
        self.assertEqual(
            get_urls_from_html(html, "https://crawler-test.com/blog/post"),
            ["https://crawler-test.com/up"],
        )

    def test_get_urls_from_html_multiple_in_document_order(self):
        html = """<html><body>
            <a href="/one">1</a>
            <a href="/two">2</a>
            <a href="/three">3</a>
        </body></html>"""
        self.assertEqual(
            get_urls_from_html(html, "https://crawler-test.com"),
            [
                "https://crawler-test.com/one",
                "https://crawler-test.com/two",
                "https://crawler-test.com/three",
            ],
        )

    def test_get_urls_from_html_skips_anchors_without_href(self):
        html = '<html><body><a name="top">Top</a><a href="/x">X</a></body></html>'
        self.assertEqual(
            get_urls_from_html(html, "https://crawler-test.com"),
            ["https://crawler-test.com/x"],
        )

    def test_get_urls_from_html_empty_when_no_links(self):
        html = "<html><body><p>No links.</p></body></html>"
        self.assertEqual(get_urls_from_html(html, "https://x.com"), [])

    def test_get_urls_from_html_preserves_duplicates(self):
        html = '<a href="/x">1</a><a href="/x">2</a>'
        self.assertEqual(
            get_urls_from_html(html, "https://example.com"),
            ["https://example.com/x", "https://example.com/x"],
        )

    # ===== get_images_from_html =====
    def test_get_images_from_html_relative(self):
        html = '<html><body><img src="/logo.png" alt="Logo"></body></html>'
        self.assertEqual(
            get_images_from_html(html, "https://crawler-test.com"),
            ["https://crawler-test.com/logo.png"],
        )

    def test_get_images_from_html_absolute(self):
        html = '<html><body><img src="https://cdn.x.com/a.png"></body></html>'
        self.assertEqual(
            get_images_from_html(html, "https://crawler-test.com"),
            ["https://cdn.x.com/a.png"],
        )

    def test_get_images_from_html_multiple(self):
        html = """<html><body>
            <img src="/a.png">
            <img src="/b.png">
            <img src="/c.png">
        </body></html>"""
        self.assertEqual(
            get_images_from_html(html, "https://crawler-test.com"),
            [
                "https://crawler-test.com/a.png",
                "https://crawler-test.com/b.png",
                "https://crawler-test.com/c.png",
            ],
        )

    def test_get_images_from_html_skips_images_without_src(self):
        html = '<html><body><img alt="broken"><img src="/ok.png"></body></html>'
        self.assertEqual(
            get_images_from_html(html, "https://crawler-test.com"),
            ["https://crawler-test.com/ok.png"],
        )

    def test_get_images_from_html_empty_when_no_images(self):
        html = "<html><body><p>No images.</p></body></html>"
        self.assertEqual(get_images_from_html(html, "https://x.com"), [])

    # ===== get_external_links_from_html =====
    def test_get_external_links_from_html_basic(self):
        html = """<html><body>
            <a href="/internal">Internal</a>
            <a href="https://twitter.com/x">Tweet</a>
            <a href="https://other.com/y">Other</a>
        </body></html>"""
        actual = get_external_links_from_html(html, "https://crawler-test.com")
        self.assertEqual(
            actual,
            ["https://twitter.com/x", "https://other.com/y"],
        )

    def test_get_external_links_from_html_empty_when_all_internal(self):
        html = '<a href="/a">A</a><a href="/b">B</a>'
        self.assertEqual(
            get_external_links_from_html(html, "https://x.com"),
            [],
        )

    def test_get_external_links_from_html_empty_when_no_links(self):
        html = "<html><body><p>No links.</p></body></html>"
        self.assertEqual(get_external_links_from_html(html, "https://x.com"), [])

    def test_get_external_links_from_html_different_port_is_external(self):
        # netloc includes port, so example.com:8080 != example.com
        html = '<a href="https://example.com:8080/x">Port</a>'
        self.assertEqual(
            get_external_links_from_html(html, "https://example.com"),
            ["https://example.com:8080/x"],
        )

    def test_get_external_links_from_html_subdomain_is_external(self):
        # Known limitation: subdomains count as external per netloc comparison
        html = '<a href="https://blog.example.com/x">Blog</a>'
        self.assertEqual(
            get_external_links_from_html(html, "https://example.com"),
            ["https://blog.example.com/x"],
        )

    def test_get_external_links_from_html_preserves_duplicates_and_order(self):
        html = """<a href="https://x.com/1">1</a>
                  <a href="https://y.com/2">2</a>
                  <a href="https://x.com/1">1 again</a>"""
        self.assertEqual(
            get_external_links_from_html(html, "https://crawler-test.com"),
            ["https://x.com/1", "https://y.com/2", "https://x.com/1"],
        )

    # ===== extract_page_data =====
    def test_extract_page_data_basic(self):
        input_url = "https://crawler-test.com"
        input_body = """<html><body>
            <h1>Test Title</h1>
            <p>This is the first paragraph.</p>
            <a href="/link1">Link 1</a>
            <a href="https://twitter.com/x">Tweet</a>
            <img src="/image1.jpg" alt="Image 1">
        </body></html>"""
        actual = extract_page_data(input_body, input_url)
        expected = {
            "url": "https://crawler-test.com",
            "heading": "Test Title",
            "first_paragraph": "This is the first paragraph.",
            "outgoing_links": [
                "https://crawler-test.com/link1",
                "https://twitter.com/x",
            ],
            "image_urls": ["https://crawler-test.com/image1.jpg"],
            "external_links": ["https://twitter.com/x"],
        }
        self.assertEqual(actual, expected)

    def test_extract_page_data_empty_page(self):
        html = "<html><body></body></html>"
        actual = extract_page_data(html, "https://example.com")
        self.assertEqual(actual, {
            "url": "https://example.com",
            "heading": "",
            "first_paragraph": "",
            "outgoing_links": [],
            "image_urls": [],
            "external_links": [],
        })

    def test_extract_page_data_sentinel_values_are_correct_types(self):
        html = "<html><body></body></html>"
        actual = extract_page_data(html, "https://example.com")
        self.assertIsInstance(actual["heading"], str)
        self.assertIsInstance(actual["first_paragraph"], str)
        self.assertIsInstance(actual["outgoing_links"], list)
        self.assertIsInstance(actual["image_urls"], list)
        self.assertIsInstance(actual["external_links"], list)   # NEW

    def test_extract_page_data_uses_page_url_as_base(self):
        html = '<a href="about">About</a>'
        actual_root = extract_page_data(html, "https://example.com/")
        actual_nested = extract_page_data(html, "https://example.com/blog/post")
        self.assertEqual(actual_root["outgoing_links"],
                         ["https://example.com/about"])
        self.assertEqual(actual_nested["outgoing_links"],
                         ["https://example.com/blog/about"])

    def test_extract_page_data_keeps_url_verbatim(self):
        html = "<p>x</p>"
        actual = extract_page_data(html, "https://Example.com/path/")
        self.assertEqual(actual["url"], "https://Example.com/path/")

    def test_extract_page_data_has_all_six_keys(self):   # renamed from _five_keys
        html = "<html><body></body></html>"
        actual = extract_page_data(html, "https://x.com")
        self.assertEqual(
            set(actual.keys()),
            {"url", "heading", "first_paragraph",
             "outgoing_links", "image_urls", "external_links"},   # NEW key
        )

    def test_extract_page_data_no_external_links(self):   # NEW
        html = '<a href="/a">A</a><a href="/b">B</a>'
        actual = extract_page_data(html, "https://example.com")
        self.assertEqual(actual["external_links"], [])

    def test_extract_page_data_external_links_subset_of_outgoing(self):   # NEW
        # Every external link must also appear in outgoing_links
        html = '<a href="/i">I</a><a href="https://x.com/e">E</a>'
        actual = extract_page_data(html, "https://example.com")
        for url in actual["external_links"]:
            self.assertIn(url, actual["outgoing_links"])


if __name__ == "__main__":
    unittest.main()
