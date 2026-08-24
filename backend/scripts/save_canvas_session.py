"""Run this yourself whenever the agent reports canvas_session_expired.

Opens a REAL, visible browser window so you can log into Canvas (including
the Duo/SSO push) by hand. Rather than trying to auto-detect a successful
login (unreliable - some SSO/Duo flows stall automation-controlled browsers
outright), this waits for an explicit "done" signal: a small file dropped
next to CANVAS_STORAGE_STATE_PATH once you confirm you're logged in.

Usage: python -m scripts.save_canvas_session
Then, once you see your Canvas dashboard in the browser window that opened,
create the signal file (or just say "done"/"logged in" if an assistant is
driving this for you) - e.g. from another terminal:
    python -c "open('canvas_login_done.flag', 'w').close()"

(Run this on a machine with a display, or over a remote desktop session into
the VPS - it will NOT work over a plain SSH terminal since it needs a real
browser window for you to interact with.)
"""

import os
import time

from playwright.sync_api import sync_playwright

from app.config import settings

POLL_SECONDS = 1
TIMEOUT_SECONDS = 20 * 60
SIGNAL_PATH = "canvas_login_done.flag"


def main() -> None:
    if not settings.canvas_base_url:
        raise SystemExit("Set CANVAS_BASE_URL in your .env first.")

    if os.path.exists(SIGNAL_PATH):
        os.remove(SIGNAL_PATH)

    base = settings.canvas_base_url.rstrip("/")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            # Some school SSO/Duo flows try to detect and stall
            # automation-controlled browsers; this reduces the most common tell.
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context()
        page = context.new_page()
        page.goto(base)

        print(
            "A browser window has opened. Log into Canvas there (including any "
            f"Duo/SSO prompt). Once you see your Canvas dashboard, create '{SIGNAL_PATH}' "
            f"in this directory (or tell your assistant you're logged in) and this will "
            f"pick it up within {POLL_SECONDS}s. Waiting up to {TIMEOUT_SECONDS // 60} minutes."
        )

        deadline = time.time() + TIMEOUT_SECONDS
        signaled = False
        while time.time() < deadline:
            if os.path.exists(SIGNAL_PATH):
                signaled = True
                break
            time.sleep(POLL_SECONDS)

        if not signaled:
            browser.close()
            raise SystemExit(
                f"Timed out after {TIMEOUT_SECONDS // 60} minutes waiting for the signal. "
                "Run this again."
            )

        os.remove(SIGNAL_PATH)
        context.storage_state(path=settings.canvas_storage_state_path)
        print(f"Saved session to {settings.canvas_storage_state_path}")
        browser.close()


if __name__ == "__main__":
    main()
