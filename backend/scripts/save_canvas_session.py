"""Run this yourself whenever the agent reports canvas_session_expired.

Opens a REAL, visible browser window so you can log into Canvas (including
the Duo/SSO push) by hand. Once you land on the Canvas dashboard, it saves
the logged-in session to CANVAS_STORAGE_STATE_PATH so the headless cron runs
can reuse it without you having to log in every time.

Usage: python -m scripts.save_canvas_session
(Run this on a machine with a display, or over a remote desktop session into
the VPS - it will NOT work over a plain SSH terminal since it needs a real
browser window for you to interact with.)
"""

from playwright.sync_api import sync_playwright

from app.config import settings


def main() -> None:
    if not settings.canvas_base_url:
        raise SystemExit("Set CANVAS_BASE_URL in your .env first.")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto(settings.canvas_base_url)

        input(
            "A browser window has opened. Log into Canvas there (including any "
            "Duo/SSO prompt) until you land on your Canvas dashboard, then come "
            "back here and press Enter... "
        )

        context.storage_state(path=settings.canvas_storage_state_path)
        print(f"Saved session to {settings.canvas_storage_state_path}")
        browser.close()


if __name__ == "__main__":
    main()
