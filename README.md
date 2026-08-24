# Personal Adaptive Scheduler

A single-user scheduling app: a fixed daily skeleton (wake/run/workout/classes/coffee/sleep)
overlaid twice a day by an agent that logs into Canvas (browser automation, since the school
won't grant API access), reads assignments/notifications, and uses Claude to fold new work
into the schedule and adjust based on your own completion notes.

See `PLAN.md` (copied from the approved planning doc) for the full design rationale.

## Layout

- `backend/` — Python (FastAPI + SQLite) API, the fixed-schedule generator, and the
  Canvas-scraping/Claude-powered agent. See `backend/README.md`... (not yet written —
  the essentials are below).
- `mobile/` — Expo (React Native + TypeScript) app: day-first timeline, calendar view,
  task completion notes, push notifications.

## Backend quick start

```
cd backend
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -r requirements.txt
playwright install chromium
copy .env.example .env   # then fill in API_BEARER_TOKEN, ANTHROPIC_API_KEY, CANVAS_BASE_URL
uvicorn app.main:app --reload
```

Run the scheduler tests: `pytest tests/`

The very first time (and whenever a run reports `canvas_session_expired`), log into Canvas
by hand so the headless agent can reuse that session:

```
python -m scripts.save_canvas_session
```

Trigger an agent run manually while developing: `POST /agent/run?kind=morning` (bearer auth).

## Mobile quick start

```
cd mobile
npm install
npx expo start
```

In the app's Settings screen, point it at your backend's URL and paste the same
`API_BEARER_TOKEN` from `backend/.env`.

## Deployment

See `backend/deploy/` for the Caddyfile and systemd service/timer units that run the API
plus the 3:30am / 9:30pm agent cron jobs on a small always-on VPS.
