from __future__ import annotations

from scrapers.common import run_http_keywords
from scrapers.public_reader import search_public_reader


STATE = "BA"
PLAYWRIGHT_REQUIRED = False
BASE_URL = "https://egbanet.egba.ba.gov.br"
READER_BASE_URL = "https://do.ba.gov.br"


def search(keyword: str, date_value: str) -> None:
    search_public_reader(
        keyword,
        date_value,
        state=STATE,
        base_url=BASE_URL,
        viewer="html",
        reader_base_url=READER_BASE_URL,
    )


def scrape(playwright=None, *, keywords=None, date_value=None, headless=True) -> None:
    run_http_keywords(STATE, search, keywords=keywords, date_value=date_value)


if __name__ == "__main__":
    scrape()
