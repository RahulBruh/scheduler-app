"""Uses the Claude API to turn messy scraped Canvas text into structured tasks,
and to fold in your own completion notes when suggesting rescheduling.
"""

import json

from app.config import settings

MODEL = "claude-sonnet-5"

SYSTEM_PROMPT = """You help maintain a personal daily schedule. You will be given:
1. Raw text scraped from the user's Canvas LMS calendar and dashboard pages.
2. The tasks already scheduled for the target date.
3. Notes the user left yesterday about what they did or didn't complete.

Extract any assignments/due items relevant to the target date that are not
already represented in the existing tasks. For each, suggest a specific work
block (start/end time, HH:MM 24h) that would plausibly fit given how much
buffer already exists in a busy day. Ignore anything already listed in
existing tasks. Also produce short, concrete reschedule_notes only when the
user's notes reveal an actual pattern worth adjusting (e.g. repeatedly missing
a 5am workout) - do not invent notes when there's nothing meaningful.

Respond with ONLY minified JSON, no prose, matching exactly:
{"assignments": [{"title": str, "canvas_url": str|null, "suggested_date": "YYYY-MM-DD", "suggested_start": "HH:MM", "suggested_end": "HH:MM"}], "reschedule_notes": [str]}
"""


def parse_canvas_content(calendar_text: str, dashboard_text: str, context: dict) -> dict:
    from anthropic import Anthropic

    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured")

    client = Anthropic(api_key=settings.anthropic_api_key)

    user_content = (
        f"Target date: {context['target_date']}\n\n"
        f"Existing tasks for that date: {json.dumps(context['existing_tasks'])}\n\n"
        f"Yesterday's completion notes: {json.dumps(context['yesterday_notes'])}\n\n"
        f"--- Canvas calendar page text ---\n{calendar_text}\n\n"
        f"--- Canvas dashboard page text ---\n{dashboard_text}\n"
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw = "".join(block.text for block in response.content if block.type == "text")
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON found in model response: {raw[:200]}")
    return json.loads(raw[start : end + 1])
