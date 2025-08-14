from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

try:
    from playwright.async_api import Browser, BrowserContext, Page, async_playwright  # type: ignore
except Exception:  # pragma: no cover
    Browser = BrowserContext = Page = async_playwright = None  # type: ignore

from ..config import settings

DATA_DIR = Path("data")
CAPTURE_DIR = DATA_DIR / "skybet_captures"
MAP_FILE = DATA_DIR / "book_competitions.json"


async def run_discovery() -> Dict[str, Any]:
    if async_playwright is None:
        raise RuntimeError("Playwright is not installed in this environment. Install 'playwright' to run discovery.")

    DATA_DIR.mkdir(exist_ok=True)
    CAPTURE_DIR.mkdir(exist_ok=True)

    async with async_playwright() as pw:  # type: ignore
        browser: Browser = await pw.chromium.launch(headless=True)  # type: ignore
        context: BrowserContext = await browser.new_context()  # type: ignore
        page: Page = await context.new_page()  # type: ignore

        captured: List[Dict[str, Any]] = []

        async def handle_response(response):
            try:
                req = response.request
                if req.resource_type != "xhr":
                    return
                url = response.url
                content_type = response.headers.get("content-type", "")
                if "application/json" not in content_type:
                    return
                body = await response.text()
                captured.append({
                    "url": url,
                    "status": response.status,
                    "headers": dict(response.headers),
                    "json": json.loads(body),
                })
            except Exception:
                return

        page.on("response", handle_response)

        await page.goto(settings.skybet_hub_url, wait_until="networkidle")
        await page.wait_for_timeout(3000)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_path = CAPTURE_DIR / f"capture_{timestamp}.json"
        out_path.write_text(json.dumps(captured, indent=2), encoding="utf-8")

        mapping = _extract_competitions_and_markets(captured)
        MAP_FILE.write_text(json.dumps(mapping, indent=2), encoding="utf-8")

        await context.close()
        await browser.close()

    return mapping


def _extract_competitions_and_markets(captured: List[Dict[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "book": "SkyBet",
        "competitions": {},
        "markets": {},
        "meta": {"source_count": len(captured)},
    }
    comp_targets = {
        "premiership": ["premiership", "english premiership", "gallagher"],
        "six_nations": ["six nations"],
        "rugby_world_cup": ["world cup"],
    }

    for entry in captured:
        data = entry.get("json")
        if not isinstance(data, dict):
            continue
        text_blob = json.dumps(data).lower()
        for key, needles in comp_targets.items():
            if key in result["competitions"]:
                continue
            if any(n in text_blob for n in needles):
                result["competitions"][key] = {
                    "comp_id": _find_first_id_like(data),
                    "slug": _find_first_slug_like(data),
                }
        if "match result" in text_blob and "market" in text_blob:
            result["markets"]["match_result"] = {
                "market_id": _find_first_id_like(data),
                "template": "match result",
            }
    return result


def _find_first_id_like(data: Any) -> str:
    if isinstance(data, dict):
        for k, v in data.items():
            if k.lower() in {"id", "marketid", "competitionid", "eventid"} and isinstance(v, (str, int)):
                return str(v)
            val = _find_first_id_like(v)
            if val:
                return val
    if isinstance(data, list):
        for item in data:
            val = _find_first_id_like(item)
            if val:
                return val
    return ""


def _find_first_slug_like(data: Any) -> str:
    if isinstance(data, dict):
        for k, v in data.items():
            if k.lower() in {"slug", "path", "url"} and isinstance(v, str):
                return v
            val = _find_first_slug_like(v)
            if val:
                return val
    if isinstance(data, list):
        for item in data:
            val = _find_first_slug_like(item)
            if val:
                return val
    return ""


if __name__ == "__main__":
    asyncio.run(run_discovery())