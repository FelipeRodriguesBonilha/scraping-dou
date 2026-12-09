"""DODF: the day's complete editions (including extras), listed by the daily index."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urljoin, urlparse

import config
from .common import matches_date, normalize_date
from .public_pdf import save_matching_pdf


STATE = "DF"
BASE_URL = "https://dodf.df.gov.br/"
BRASILIA = timezone(timedelta(hours=-3))


def _day_url(day: str) -> str:
    midnight = datetime.fromisoformat(day).replace(tzinfo=BRASILIA)
    return f"{BASE_URL}dodf/jornal/diario?data={int(midnight.timestamp())}"


def _edition_links(page, day: str) -> list[str]:
    page.goto(_day_url(day), wait_until="domcontentloaded")
    links = page.locator("a[href*='/dodf/jornal/visualizar-pdf']")
    try:
        links.first.wait_for(timeout=20_000)
    except Exception:
        return []
    found: dict[str, None] = {}
    for index in range(links.count()):
        href = links.nth(index).get_attribute("href") or ""
        url = urljoin(page.url, href)
        if matches_date(parse_qs(urlparse(url).query).get("arquivo", [""])[0], day):
            found[url] = None
    return list(found)


def scrape(playwright=None, keywords=None, date_value=None, headless: bool = True) -> None:
    if playwright is None:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as browser_tool:
            return scrape(browser_tool, keywords, date_value, headless)
    selected = [
        keyword
        for keyword in (config.KEYWORDS if keywords is None else keywords)
        if keyword and keyword.strip()
    ]
    if not selected:
        print(f"[{STATE}] nenhuma palavra-chave informada")
        return
    day = normalize_date(date_value)
    browser = playwright.chromium.launch(headless=headless)
    context = browser.new_context()
    saved = 0
    failures: list[str] = []
    try:
        page = context.new_page()
        links = _edition_links(page, day)
        if not links:
            print(f"[{STATE}] nenhuma edição publicada em {day}")
            return
        for url in links:
            filename = parse_qs(urlparse(url).query).get("arquivo", ["DODF.pdf"])[0]
            try:
                response = context.request.get(url, timeout=120_000)
                content = response.body()
                if response.status != 200 or not content.startswith(b"%PDF"):
                    raise RuntimeError(f"PDF do DODF indisponível (HTTP {response.status})")
                saved += len(save_matching_pdf(content, STATE, selected, filename, day))
            except Exception as error:
                failures.append(f"{filename}: {error}")
                print(f"[{STATE}] falha em {filename}: {error}")
    finally:
        context.close()
        browser.close()
    print(f"[{STATE}] {len(links)} edição(ões) consultada(s); {saved} arquivo(s) com ocorrências")
    if failures:
        raise RuntimeError(f"{len(failures)} edição(ões) falharam: " + "; ".join(failures))


if __name__ == "__main__":
    scrape()
