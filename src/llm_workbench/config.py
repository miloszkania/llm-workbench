import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv


class EnvironmentConfigError(RuntimeError):
    pass


@dataclass
class EnvironmentConfig:
    openrouter_api_key: str
    database_url: str
    timezone: ZoneInfo


@lru_cache(maxsize=1)
def get_env_config() -> EnvironmentConfig:
    # the project root is two directories above this package
    project_root = Path(__file__).resolve().parents[2]

    load_dotenv(project_root / ".env")

    # extract data from env
    env_values = {
        "OPENROUTER_API_KEY": os.getenv("OPENROUTER_API_KEY"),
        "DATABASE_URL": os.getenv("DATABASE_URL"),
        "TIMEZONE": (os.getenv("TIMEZONE") or "").strip() or "UTC",  # if empty, set UTC as default
    }

    # filter variables which did not get any value (like "ENV_VAR=")
    missing_values = [name for name, value in env_values.items() if not value or not value.strip()]

    if len(missing_values) > 0:
        raise EnvironmentConfigError(f"The following environment variables are missing: {', '.join(missing_values)}")

    # try to parse the timezone
    try:
        parsed_timezone = ZoneInfo(env_values["TIMEZONE"].strip())
    except (KeyError, ValueError) as error:
        raise EnvironmentConfigError(f"Invalid timezone: {env_values['TIMEZONE']}") from error

    # prepare the object to be returned
    retrieved_config = EnvironmentConfig(
        openrouter_api_key=env_values["OPENROUTER_API_KEY"].strip(),
        database_url=env_values["DATABASE_URL"].strip(),
        timezone=parsed_timezone,
    )

    return retrieved_config
