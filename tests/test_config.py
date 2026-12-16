import os
import unittest
from unittest import mock

from llm_workbench.config import EnvironmentConfig, EnvironmentConfigError, get_env_config


class EnvironmentConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        get_env_config.cache_clear()
        self.addCleanup(get_env_config.cache_clear)

    def load_config(self, api_key: str, db_url: str) -> EnvironmentConfig:
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": api_key, "DATABASE_URL": db_url}):
            return get_env_config()

    def test_values_are_loaded_trimmed(self) -> None:
        config = self.load_config("api-key ", " postgresql://user:password@localhost:5432/example  ")

        self.assertEqual(config.openrouter_api_key, "api-key")
        self.assertEqual(config.database_url, "postgresql://user:password@localhost:5432/example")

    def test_blank_values_are_reported_as_missing(self) -> None:
        with self.assertRaisesRegex(EnvironmentConfigError, "DATABASE_URL"):
            self.load_config(" ", "  ")


if __name__ == "__main__":
    unittest.main()
