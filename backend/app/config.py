import os
from datetime import time

from dotenv import load_dotenv

load_dotenv()


class Settings:
    api_bearer_token: str = os.environ.get("API_BEARER_TOKEN", "")
    database_url: str = os.environ.get("DATABASE_URL", "sqlite:///./scheduler.db")
    anthropic_api_key: str = os.environ.get("ANTHROPIC_API_KEY", "")
    canvas_base_url: str = os.environ.get("CANVAS_BASE_URL", "")
    canvas_storage_state_path: str = os.environ.get(
        "CANVAS_STORAGE_STATE_PATH", "./canvas_storage_state.json"
    )

    # Fixed schedule constants (see plan doc for rationale)
    run_duration_minutes: int = 45
    workout_duration_minutes: int = 60
    coffee_shop_name: str = "The Hub"
    coffee_start: time = time(7, 0)
    coffee_latest_end: time = time(11, 0)
    workout_late_slot: time = time(11, 0)


settings = Settings()
