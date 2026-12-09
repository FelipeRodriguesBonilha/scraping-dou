"""DOERS: the day's complete PDF (the portal's text search lags and misses recent days)."""
from __future__ import annotations

import json
from urllib.error import HTTPError
from urllib.parse import urlencode

import config
from scrapers.common import normalize_date
from scrapers.public_api import get_bytes
from scrapers.public_pdf import save_matching_pdf


STATE = "RS"
PLAYWRIGHT_REQUIRED = False
API_BASE = "https://doe-backend.pro.rs.gov.br/public"


def _diary(day: str) -> dict | None:
    query = urlencode({"tipoDiario": 1, "data": day, "tipoRetorno": 2})
    try:
        body = get_bytes(f"{API_BASE}/diarios/consultar/?{query}")
    except HTTPError as error:
        if error.code == 404:
            return None
        raise
    if not body.strip():
        return None
    diary = json.loads(body)
    if not isinstance(diary, dict) or not str(diary.get("id") or "").isdigit():
        return None
    if diary.get("dataString") != day:
        raise RuntimeError("o RS retornou uma edição fora da data solicitada")
    return diary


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
    diary = _diary(day)
    if diary is None:
        print(f"[{STATE}] nenhuma edição publicada em {day}")
        return
    data = get_bytes(f"{API_BASE}/diarios/download/{diary['id']}/pdf")
    pages = diary.get("qtdPaginas")
    saved = save_matching_pdf(
        data,
        STATE,
        selected,
        f"DORS-{day}-edicao-{diary['id']}.pdf",
        day,
        expected_pages=int(pages) if str(pages).isdigit() and int(pages) > 0 else None,
    )
    print(f"[{STATE}] 1 edição consultada; {len(saved)} arquivo(s) com ocorrências")


if __name__ == "__main__":
    scrape()
