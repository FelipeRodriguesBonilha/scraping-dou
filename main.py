from __future__ import annotations

import argparse
from collections.abc import Iterable
from contextlib import nullcontext
import os
from pathlib import Path
import subprocess
import sys
import time

from proc_tree import kill_tree, popen_new_group

from scrapers import (
    ac,
    al,
    am,
    ap,
    ba,
    ce,
    df,
    es,
    go,
    ma,
    mg,
    ms,
    mt,
    pa,
    pb,
    pe,
    pi,
    pr,
    rj,
    rn,
    ro,
    rr,
    rs,
    sc,
    se,
    sp,
    to,
)


SCRAPERS = [
    ac,
    al,
    am,
    ap,
    ba,
    ce,
    df,
    es,
    go,
    ma,
    mg,
    ms,
    mt,
    pa,
    pb,
    pe,
    pi,
    pr,
    rj,
    rn,
    ro,
    rr,
    rs,
    sc,
    se,
    sp,
    to,
]


DEFAULT_WORKERS = 3
DEFAULT_STATE_TIMEOUT_MINUTES = 30


def _env_int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, default)))
    except ValueError:
        return default


def _run_scraper(
    scraper,
    playwright,
    *,
    keywords,
    date_value,
    headless: bool,
) -> None:
    arguments = {"keywords": keywords, "date_value": date_value, "headless": headless}
    if getattr(scraper, "PLAYWRIGHT_REQUIRED", True):
        scraper.scrape(playwright, **arguments)
    else:
        scraper.scrape(**arguments)


def _run_in_process(
    selected_scrapers,
    *,
    keywords,
    date_value,
    headless: bool,
) -> int:
    failures = 0
    requires_browser = any(
        getattr(scraper, "PLAYWRIGHT_REQUIRED", True) for scraper in selected_scrapers
    )
    if requires_browser:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("Playwright não está instalado. Execute: pip install -r requirements.txt")
            print("Depois instale o navegador: playwright install chromium")
            return len(selected_scrapers)
        playwright_context = sync_playwright()
    else:
        playwright_context = nullcontext(None)

    with playwright_context as playwright:
        for scraper in selected_scrapers:
            print(f"[{scraper.STATE}] iniciando...", flush=True)
            try:
                _run_scraper(
                    scraper,
                    playwright,
                    keywords=keywords,
                    date_value=date_value,
                    headless=headless,
                )
            except Exception as error:
                failures += 1
                print(f"[{scraper.STATE}] falhou: {error}", flush=True)
            else:
                print(f"[{scraper.STATE}] concluído.", flush=True)
    return failures


def _child_command(
    state: str,
    *,
    keywords,
    date_value,
    headless: bool,
) -> list[str]:
    command = [sys.executable, "-u", str(Path(__file__).resolve()), "--in-process", "--child", "--state", state]
    if date_value:
        command += ["--date", str(date_value)]
    for keyword in keywords or []:
        command += ["--keyword", keyword]
    if not headless:
        command.append("--headed")
    return command


def _run_isolated(
    selected_scrapers,
    *,
    keywords,
    date_value,
    headless: bool,
    workers: int,
    timeout_minutes: int,
) -> int:
    pending = list(selected_scrapers)
    running: dict[str, tuple[subprocess.Popen, float]] = {}
    failures = 0
    timeout_seconds = timeout_minutes * 60
    environment = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    try:
        while pending or running:
            while pending and len(running) < workers:
                scraper = pending.pop(0)
                running[scraper.STATE] = (
                    popen_new_group(
                        _child_command(
                            scraper.STATE,
                            keywords=keywords,
                            date_value=date_value,
                            headless=headless,
                        ),
                        env=environment,
                        stdin=subprocess.DEVNULL,
                    ),
                    time.monotonic(),
                )
            time.sleep(1)
            for state, (process, started) in list(running.items()):
                code = process.poll()
                if code is None and time.monotonic() - started > timeout_seconds:
                    kill_tree(process)
                    failures += 1
                    print(
                        f"[{state}] interrompido: excedeu {timeout_minutes} min sem concluir.",
                        flush=True,
                    )
                    del running[state]
                elif code is not None:
                    failures += 1 if code else 0
                    del running[state]
    finally:
        for process, _ in running.values():
            kill_tree(process)
    return failures


def main(
    *,
    keywords: Iterable[str] | None = None,
    date_value: str | None = None,
    headless: bool = True,
    states: Iterable[str] | None = None,
    isolated: bool = True,
    workers: int | None = None,
    timeout_minutes: int | None = None,
    announce: bool = True,
) -> int:
    selected_states = {state.upper() for state in states} if states else None
    selected_scrapers = [
        scraper
        for scraper in SCRAPERS
        if selected_states is None or scraper.STATE in selected_states
    ]
    if not selected_scrapers:
        print("Nenhum scraper corresponde às UFs informadas.")
        return 2

    keyword_list = list(keywords) if keywords is not None else None
    if announce:
        print(f"[sistema] {len(selected_scrapers)} UF(s) selecionada(s).", flush=True)

    if isolated:
        failures = _run_isolated(
            selected_scrapers,
            keywords=keyword_list,
            date_value=date_value,
            headless=headless,
            workers=workers or _env_int("DOU_WORKERS", DEFAULT_WORKERS),
            timeout_minutes=timeout_minutes
            or _env_int("DOU_STATE_TIMEOUT_MINUTES", DEFAULT_STATE_TIMEOUT_MINUTES),
        )
    else:
        failures = _run_in_process(
            selected_scrapers,
            keywords=keyword_list,
            date_value=date_value,
            headless=headless,
        )

    if announce:
        print(
            f"[sistema] execução concluída: {len(selected_scrapers)} UF(s), "
            f"{failures} falha(s).",
            flush=True,
        )
    return 1 if failures else 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pesquisa os diários oficiais e salva os resultados."
    )
    parser.add_argument(
        "--date",
        dest="date_value",
        help="Data da pesquisa, em YYYY-MM-DD ou DD/MM/YYYY (padrão: hoje).",
    )
    parser.add_argument(
        "--keyword",
        action="append",
        dest="keywords",
        help="Pesquisa apenas esta palavra-chave; pode ser repetido.",
    )
    parser.add_argument(
        "--state",
        action="append",
        dest="states",
        help="Executa apenas a UF indicada; pode ser repetido.",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Mostra a janela do navegador durante a execução.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        help=f"UFs em paralelo (padrão: {DEFAULT_WORKERS}, ou DOU_WORKERS).",
    )
    parser.add_argument(
        "--timeout-minutes",
        type=int,
        help=(
            "Tempo máximo por UF antes de interrompê-la "
            f"(padrão: {DEFAULT_STATE_TIMEOUT_MINUTES}, ou DOU_STATE_TIMEOUT_MINUTES)."
        ),
    )
    parser.add_argument(
        "--in-process",
        action="store_true",
        help="Executa as UFs em sequência neste processo, sem isolamento nem prazo.",
    )
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    raise SystemExit(
        main(
            keywords=arguments.keywords,
            date_value=arguments.date_value,
            states=arguments.states,
            headless=not arguments.headed,
            isolated=not arguments.in_process,
            workers=arguments.workers,
            timeout_minutes=arguments.timeout_minutes,
            announce=not arguments.child,
        )
    )
