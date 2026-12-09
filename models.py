# models.py
"""Shared data structures for the web crawler."""

from typing import TypedDict


class PageData(TypedDict):
    """Structured data extracted from a single crawled page.

    Keys are stable — downstream modules (json_report, graph, scheduler)
    depend on the exact field names.
    """
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]   # all <a href>, resolved to absolute
    image_urls: list[str]        # all <img src>, resolved to absolute
    external_links: list[str]    # subset of outgoing_links whose host != base host
