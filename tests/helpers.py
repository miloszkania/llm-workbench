import os
import unittest
from unittest import mock

import psycopg

from llm_workbench.config import get_env_config
from llm_workbench.db.connection import init_db

TEST_DATABASE_URL = "postgresql://workbench:workbench@localhost:5432/workbench_test"
TIMEZONE = "Europe/Berlin"


class TemporaryDatabaseTestCase(unittest.TestCase):
    def setUp(self) -> None:
        # clear the test db
        with psycopg.connect(TEST_DATABASE_URL) as connection:
            connection.execute("drop schema public cascade")
            connection.execute("create schema public")

        # make the tests use the test db instead of the real one
        environment = mock.patch.dict(
            os.environ,
            {
                "OPENROUTER_API_KEY": "test",
                "DATABASE_URL": TEST_DATABASE_URL,
                "TIMEZONE": TIMEZONE,
            },
        )
        environment.start()

        self.addCleanup(environment.stop)  # stop the environment after running the test

        # clear caches
        self._clear_caches()
        self.addCleanup(self._clear_caches)

    @staticmethod
    def _clear_caches() -> None:
        get_env_config.cache_clear()
        init_db.cache_clear()
