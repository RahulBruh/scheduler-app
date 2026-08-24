# Personal Adaptive Scheduler App

## Context

This is a brand-new, single-user (you only) mobile scheduling app — no existing codebase, so this plan defines the project from scratch. The core problem: your day has a fixed skeleton (wake window, run, workout, fixed class times, a coffee-shop work block, sleep), but on top of that you need visibility into Canvas assignments/notifications that your school will not expose via API. You want an agent that logs into Canvas itself (browser automation) twice a day, folds what it finds into your schedule, and — critically — uses your own end-of-day notes ("did the workout," "didn't finish the assignment") to adjust how it builds tomorrow's schedule. The UI should be day-first (today's timeline, Google-Calendar-day-view style) with month view one tap away, which is the reverse of how Google Calendar defaults.

Decisions already made with you:
- **Frontend:** Expo (React Native + TypeScript) — accepted that this is the one place you'll touch JS/TS; kept minimal (UI/navigation/API calls only).
- **Backend + agent logic:** Python (FastAPI + SQLite) — all real logic (Canvas scraping, LLM reasoning, scheduling rules) lives here.
- **Agent runtime:** a small always-on cloud VPS running the backend + two scheduled agent runs per day (cron), independent of your phone being open.
- **Canvas login:** your school uses SSO/Duo 2FA, so the agent cannot fully automate login. It reuses a saved, logged-in browser session (Playwright `storage_state`) that you refresh manually every so often.
- **Agent reasoning:** LLM-powered via the Claude API — it parses messy scraped Canvas HTML into structured assignments and makes the rescheduling judgment calls, rather than brittle fixed rules.
- **Notifications:** Expo push notifications when the morning/night agent run changes your schedule.

## Architecture

```
[Expo mobile app] <--HTTPS/REST(bearer token)--> [FastAPI backend + SQLite] <--> [Agent runner (cron)]
                                                                                     |-- Playwright: scrape Canvas (saved session)
                                                                                     |-- Claude API: parse + reason
                                                                                     |-- writes Task rows, triggers Expo push
```

Single VPS runs: FastAPI (uvicorn, behind Caddy for HTTPS), SQLite file, and two systemd-timer/cron jobs calling the agent entrypoint (default **3:30am** — finishes before your 4-5am wake window — and **9:30pm** — catches evening notifications, preps tomorrow).

## Data model (SQLite via SQLAlchemy/SQLModel)

- **Task**: `id, date, start_time, end_time, title, category` (`sleep|run|workout|class|coffee|assignment|custom`), `source` (`fixed|agent|user`), `status` (`pending|done|skipped`), `note` (free text you type), `canvas_url` (nullable), `created_at/updated_at`.
- **Preferences** (single row, since single-user): `wake_time_default`, `sleep_target_hours`, `workout_slot_preference` (overridable per day).
- **AgentRun**: `id, ran_at, kind` (`morning|night`), `status` (`ok|canvas_session_expired|error`), `summary` — lets the app show "last synced" and surfaces session-expiry clearly.

## Fixed schedule generation (deterministic rules, run before the LLM overlays Canvas items)

Priority order when resolving overlaps: **class > sleep > run > workout > coffee-shop block > Canvas work blocks (fills remaining gaps)**.

- Wake: `wake_time_default` (settable in-app, e.g. 4:30am); bedtime = wake time − `sleep_target_hours`.
- Run: immediately after wake.
- Workout: right after the run, *unless* that day has a class conflicting with the 11am slot working better — concretely: **Tue/Thu default to the 5am slot** (11am would run into Algorithms ending 11:05am), **Mon/Wed/other days default to 11am**. Always editable per-day in the app; repeated overrides get reflected back to the agent via your notes.
- Coffee shop ("The Hub"): 7:00am until `min(first class start, 11:00am)`.
- Classes (fixed weekly anchors):
  - Mon/Wed: CS3 Intro to Software 12:40-2:05pm; Computer Org & Architecture 2:20-3:45pm.
  - Tue/Thu: Design/Analysis of Algorithms 9:40-11:05am; Intro to Linear Algebra 1:00-2:25pm.
- Remaining open slots each day are candidates for Canvas-derived assignment/work blocks.

## Backend (Python/FastAPI) — key modules

- `app/models.py` — Task, Preferences, AgentRun (SQLModel).
- `app/api.py` — routes:
  - `GET /days/{date}` — full timeline for a day.
  - `GET /calendar?month=YYYY-MM` — status-per-day summary for month view.
  - `POST /tasks`, `PATCH /tasks/{id}` — manual create/edit, and this is also how you mark done/skipped and type a completion note.
  - `POST /agent/run` — manual trigger (useful for testing without waiting for cron).
  - `POST /devices` — register Expo push token.
  - Auth: single shared bearer token (env-configured), checked on every request — no multi-user auth system needed.
- `agent/canvas_scraper.py` — Playwright, loads Canvas calendar + notifications pages using saved `storage_state.json`; if it lands on a login page instead, aborts and marks the run `canvas_session_expired`.
- `agent/llm_agent.py` — sends scraped text + today's/tomorrow's existing tasks + yesterday's completion notes to Claude, gets back structured JSON: new assignment tasks (title, due date, suggested work block) and any rescheduling suggestions (e.g., "workout skipped twice this week at 5am → try 11am tomorrow").
- `agent/scheduler.py` — applies the fixed-rule generation above, then merges in the LLM's structured output, resolving conflicts by the priority order.
- `agent/run_agent.py` — cron entrypoint: scrape → LLM parse → merge → write `Task`/`AgentRun` rows → send Expo push if anything changed or if session expired.
- `agent/notifications.py` — thin wrapper posting to Expo's push API.
- `scripts/save_canvas_session.py` — **manual/operational script**, not automated: run headed (or via remote desktop into the VPS) so you can complete the Duo push yourself; saves Playwright `storage_state.json` for the headless cron runs to reuse. Documented as a runbook step, re-run whenever a run comes back `canvas_session_expired`.

## Mobile app (Expo/React Native + TypeScript)

- **Day View (home screen)** — vertical timeline of today's tasks with timestamps (Google Calendar day-view look), each row tappable to expand: mark done/skipped, type a free-text note. Swipe/arrows for prev/next day. Pull-to-refresh. Banner if last agent run hit `canvas_session_expired`.
- **Calendar View** — reached via a button (not the default screen, inverting Google Calendar's flow): month grid, colored/dotted by day status; tapping a date opens Day View for it.
- **Task detail** — modal: status toggle + note field, and a link to the source Canvas assignment when present.
- Push notification registration on launch (`POST /devices`), tapping a notification deep-links to that day's Day View.
- Data layer: plain `fetch` calls to the backend with the bearer token in `SecureStore`; no need for heavier state management given the small surface area.

## Deployment

- VPS (any cheap always-on Linux box): Caddy (auto-HTTPS) → uvicorn/FastAPI; SQLite file on disk; two systemd timers (or cron) firing `run_agent.py --kind morning` (3:30am) and `--kind night` (9:30pm).
- Mobile app distributed to your own phone via an EAS internal/ad-hoc build (not the App Store) so it runs standalone without a dev server.
- Secrets on the VPS: Anthropic API key, Expo push credentials, shared bearer token, Playwright `storage_state.json` — never committed to git.

## Verification

- Backend: run FastAPI locally against SQLite, hit each route with `curl`/httpie, confirm the fixed-schedule generator produces the correct Mon/Wed vs Tue/Thu layouts (including the workout-slot and coffee-block edge cases above).
- Agent: run `run_agent.py` manually against a real saved Canvas session once deployed; verify it correctly flags `canvas_session_expired` when given a stale/invalid session, and produces sane structured output from real scraped Canvas HTML via the Claude API.
- Mobile app: run in Expo Go during development against the local backend; verify Day View ⇄ Calendar View navigation, marking a task done/skipped with a note, and that a push notification received while backgrounded deep-links to the right day.
- End-to-end: let one real morning/night cron cycle run on the VPS and confirm the phone receives the push and the Day View reflects the new Canvas-derived tasks.
