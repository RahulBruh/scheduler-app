"""Reads your Canvas calendar + dashboard via a real (headless) browser, reusing
a saved login session, since the school does not grant API access.

Cannot complete a live Duo/SSO login itself — see scripts/save_canvas_session.py.
If the saved session has expired, this returns session_ok=False so the caller
can surface that to you instead of silently failing.
"""

MAX_CHARS = 20000


def get_canvas_content(base_url: str, storage_state_path: str) -> dict:
    from playwright.sync_api import sync_playwright

    if not base_url:
        return {"session_ok": False, "error": "CANVAS_BASE_URL is not configured"}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(storage_state=storage_state_path)
        page = context.new_page()

        page.goto(f"{base_url.rstrip('/')}/calendar", wait_until="networkidle")
        if "login" in page.url.lower():
            browser.close()
            return {"session_ok": False}
        calendar_text = page.inner_text("body")

        page.goto(f"{base_url.rstrip('/')}/", wait_until="networkidle")
        if "login" in page.url.lower():
            browser.close()
            return {"session_ok": False}
        dashboard_text = page.inner_text("body")

        browser.close()
        return {
            "session_ok": True,
            "calendar_text": calendar_text[:MAX_CHARS],
            "dashboard_text": dashboard_text[:MAX_CHARS],
        }
