"""DOE/PA: the day's complete PDF, fetched directly (the portal search is unreliable)."""
from __future__ import annotations

from urllib.error import HTTPError

import config
from scrapers.common import normalize_date
from scrapers.public_api import get_bytes
from scrapers.public_pdf import save_matching_pdf


STATE = "PA"
PLAYWRIGHT_REQUIRED = False
PDF_URL = "https://www.ioepa.com.br/pages/{year}/{year}.{month}.{day}.DOE.pdf"


def scrape(playwright=None, *, keywords=None, date_value=None, headless=True) -> None:
    selected = [
        keyword
        for keyword in (config.KEYWORDS if keywords is None else keywords)
        if keyword and keyword.strip()
    ]
    if not selected:
        print(f"[{STATE}] nenhuma palavra-chave informada")
        return
    day = normalize_date(date_value)
    year, month, number = day.split("-")
    try:
        data = get_bytes(PDF_URL.format(year=year, month=month, day=number))
    except HTTPError as error:
        if error.code == 404:
            print(f"[{STATE}] nenhuma edição publicada em {day}")
            return
        raise
    saved = save_matching_pdf(data, STATE, selected, f"PA-{day}-DOE.pdf", day)
    print(f"[{STATE}] 1 edição consultada; {len(saved)} arquivo(s) com ocorrências")


if __name__ == "__main__":
    scrape()
