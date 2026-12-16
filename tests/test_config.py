import os
import unittest
from unittest import mock
from zoneinfo import ZoneInfo

from llm_workbench.config import EnvironmentConfig, EnvironmentConfigError, get_env_config


class EnvironmentConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        get_env_config.cache_clear()
        self.addCleanup(get_env_config.cache_clear)

    def load_config(self, api_key: str, db_url: str, timezone) -> EnvironmentConfig:
        with mock.patch.dict(
            os.environ,
            {
                "OPENROUTER_API_KEY": api_key,
                "DATABASE_URL": db_url,
                "TIMEZONE": timezone,
            },
        ):
            return get_env_config()

    def test_timezone_is_loaded(self) -> None:
        config = self.load_config("api-key", "url", "Europe/Berlin")
        self.assertEqual(config.timezone, ZoneInfo("Europe/Berlin"))

    def test_invalid_timezone_raises_error(self) -> None:
        with self.assertRaisesRegex(EnvironmentConfigError, "timezone"):
            self.load_config("api-key", "url", "asdasd")

    def test_empty_timezone_redirects_to_utc(self) -> None:
        config = self.load_config("api-key", "url", " ")
        self.assertEqual(config.timezone, ZoneInfo("UTC"))

    def test_values_are_loaded_trimmed(self) -> None:
        config = self.load_config(
            "api-key ",
            " postgresql://user:password@localhost:5432/example  ",
            " Europe/Berlin  ",
        )

        self.assertEqual(config.openrouter_api_key, "api-key")
        self.assertEqual(config.database_url, "postgresql://user:password@localhost:5432/example")
        self.assertEqual(config.timezone, ZoneInfo("Europe/Berlin"))

    def test_blank_values_are_reported_as_missing(self) -> None:
        with self.assertRaisesRegex(EnvironmentConfigError, "DATABASE_URL"):
            self.load_config(" ", "  ", " ")


if __name__ == "__main__":
    unittest.main()
