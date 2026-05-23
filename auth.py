import asyncio
import json
import sys
from datetime import datetime, timezone
from playwright.async_api import async_playwright, BrowserContext, Page


def _log(msg):
    print(msg, file=sys.stderr, flush=True)

from config import SESSION_PROFILE_DIR, SESSION_META_FILE, COOKIES_FILE, ALOT_BASE_URL, PAGE_LOAD_TIMEOUT


async def _launch_context(playwright, headless: bool) -> BrowserContext:
    SESSION_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    return await playwright.chromium.launch_persistent_context(
        user_data_dir=str(SESSION_PROFILE_DIR),
        headless=headless,
        viewport={"width": 1280, "height": 800},
        user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        locale="ru-RU",
        timezone_id="Europe/Moscow",
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
        ],
        ignore_default_args=["--enable-automation"],
    )


async def _save_cookies(context: BrowserContext) -> dict:
    cookies = await context.cookies("https://alot.pro")
    cookie_dict = {c["name"]: c["value"] for c in cookies}
    COOKIES_FILE.write_text(
        json.dumps({
            "cookies": cookie_dict,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return cookie_dict


def load_cookies() -> dict:
    if not COOKIES_FILE.exists():
        return {}
    try:
        data = json.loads(COOKIES_FILE.read_text(encoding="utf-8"))
        return data.get("cookies", {})
    except Exception:
        return {}


async def _is_session_valid(context: BrowserContext) -> bool:
    """Check by navigating to /projects/ — without auth it redirects to /wizard/"""
    page = await context.new_page()
    try:
        await page.goto(
            f"{ALOT_BASE_URL}/projects/",
            timeout=PAGE_LOAD_TIMEOUT,
            wait_until="domcontentloaded",
        )
        await asyncio.sleep(3)
        url = page.url
        return "wizard" not in url and "login" not in url.lower()
    except Exception:
        return False
    finally:
        await page.close()


async def run_auth_flow() -> dict:
    """Open headed browser, let user log in via Google, save cookies."""
    async with async_playwright() as playwright:
        _log("\n" + "="*60)
        _log("ВХОД НА ALOT.PRO ЧЕРЕЗ GOOGLE")
        _log("="*60)
        _log("Открывается браузер...")

        context = await _launch_context(playwright, headless=False)
        page = await context.new_page()
        await page.goto(f"{ALOT_BASE_URL}/projects/", timeout=PAGE_LOAD_TIMEOUT, wait_until="domcontentloaded")
        await asyncio.sleep(2)

        _log("Браузер открыт. Залогинься через Google.")
        _log("Скрипт автоматически определит вход (ждёт до 3 минут)...")

        deadline = 180
        interval = 3
        elapsed = 0
        while elapsed < deadline:
            await asyncio.sleep(interval)
            elapsed += interval
            url = page.url
            if "wizard" not in url and "login" not in url.lower():
                # Verify by checking /projects/ doesn't redirect
                await page.goto(f"{ALOT_BASE_URL}/projects/", timeout=10_000, wait_until="domcontentloaded")
                await asyncio.sleep(2)
                if "wizard" not in page.url and "login" not in page.url.lower():
                    _log(f"[Auth] Вход обнаружен ({elapsed}с)! Сохраняю сессию...")
                    break
            if elapsed % 15 == 0:
                _log(f"[Auth] Ожидание... ({elapsed}/{deadline}с)")
        else:
            _log("[Auth] Тайм-аут. Сохраняю что есть...")

        cookie_dict = await _save_cookies(context)
        SESSION_META_FILE.write_text(
            json.dumps({"saved_at": datetime.now(timezone.utc).isoformat()}, indent=2),
            encoding="utf-8",
        )
        await context.close()
        _log("[Auth] Сессия сохранена.")
        return cookie_dict


async def ensure_cookies() -> dict:
    """Return valid cookies, running auth flow if needed."""
    cookies = load_cookies()
    if not cookies:
        _log("[Auth] Cookies не найдены. Запускаю вход...")
        return await run_auth_flow()

    # Quick validation via httpx (no Playwright needed)
    import httpx
    headers = _make_headers(cookies)
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(
                "https://alot.pro/api/v2/",
                json={"action": "getSession"},
                headers=headers,
            )
            data = r.json()
            if data.get("user"):
                _log("[Auth] Сессия активна.")
                return cookies
    except Exception as e:
        _log(f"[Auth] Ошибка проверки: {e}")

    _log("[Auth] Сессия истекла. Повторный вход...")
    return await run_auth_flow()


def _make_headers(cookies: dict) -> dict:
    cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
    return {
        "Content-Type": "application/json",
        "Origin": "https://alot.pro",
        "Referer": "https://alot.pro/projects/",
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Cookie": cookie_str,
    }
