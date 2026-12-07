from __future__ import annotations

from .common import run_http_keywords
from .ionews import search_ionews

STATE = "GO"
PLAYWRIGHT_REQUIRED = False
BASE_URL = "https://diariooficial.abc.go.gov.br"


def search(keyword: str, date_value: str) -> None:
    search_ionews(keyword, date_value, state=STATE, base_url=BASE_URL)


def scrape(playwright=None, *, keywords=None, date_value=None, headless=True) -> None:
    run_http_keywords(STATE, search, keywords=keywords, date_value=date_value)


if __name__ == "__main__":
    scrape()
