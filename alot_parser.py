#!/usr/bin/env python3
"""
alot.pro scraper — выводит новые проекты в stdout как JSON.
Оценку и отправку в Telegram выполняет Claude Code loop.
Не требует запущенного браузера — использует сохранённые cookies.
"""
import asyncio
import json
import re
import sys
import httpx

from config import (
    CATEGORY_KEYWORDS, load_last_id, save_last_id,
)
from auth import ensure_cookies, _make_headers

API_URL = "https://alot.pro/api/v2/"


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _matches_categories(project: dict) -> bool:
    text = " ".join([
        project.get("category", ""),
        project.get("title", ""),
        project.get("description", ""),
        " ".join(project.get("alotCategories", [])),
    ]).lower()
    return any(kw in text for kw in CATEGORY_KEYWORDS)


def _parse_project(raw: dict) -> dict:
    pid = raw.get("internalId") or raw.get("id")
    price_str = raw.get("price", "")
    description = _strip_html(raw.get("body", ""))

    return {
        "id": str(pid) if pid else None,
        "title": raw.get("title", "").strip(),
        "description": description,
        "price": price_str,
        "price_numeric": raw.get("internalPrice"),
        "currency": raw.get("currency", "RUB"),
        "category": raw.get("category", "").strip(),
        "alot_categories": raw.get("alotCategories", []),
        "source_platform": raw.get("site", ""),
        "url": raw.get("shareUrl") or raw.get("url", ""),
        "published_ms": raw.get("date"),
    }


async def fetch_new_projects(cookies: dict, last_id: int) -> list:
    headers = _make_headers(cookies)
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            API_URL,
            json={"action": "getNew", "lastProjectId": last_id},
            headers=headers,
        )
        data = r.json()

    items = data.get("items", [])
    projects = []
    for raw in items:
        p = _parse_project(raw)
        if p["id"]:
            projects.append(p)
    return projects


async def main():
    cookies = await ensure_cookies()
    last_id = load_last_id()
    print(f"[Parser] Загружаю проекты новее ID={last_id}...", file=sys.stderr)

    all_projects = await fetch_new_projects(cookies, last_id)
    print(f"[Parser] Получено проектов: {len(all_projects)}", file=sys.stderr)

    relevant = [p for p in all_projects if _matches_categories(p)]
    print(f"[Parser] По категориям (программирование/AI): {len(relevant)}", file=sys.stderr)

    if not relevant:
        print(json.dumps({"status": "no_new_projects", "last_id": last_id}))
        return

    # Update last_id to highest seen
    max_id = max(int(p["id"]) for p in all_projects if p["id"])
    save_last_id(max_id)
    print(f"[Parser] Новый last_id: {max_id}", file=sys.stderr)

    print(json.dumps({"status": "new_projects", "projects": relevant}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
