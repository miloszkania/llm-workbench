from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from functools import cache
from typing import Any

import psycopg
from psycopg.rows import dict_row

from llm_workbench.config import get_env_config
from llm_workbench.db.default_judge_config import (
    DEFAULT_JUDGE_CONFIG_ID,
    DEFAULT_JUDGE_CONFIG_PROMPT,
    DEFAULT_JUDGE_CONFIG_REQUIRE_EXPLANATION,
)

SCHEMA = """
    create table if not exists app_settings (
        property    text not null primary key,
        value       text
    );

    -- a prompt is identified by its text and system prompt (an empty string if there is none)
    create table if not exists prompts (
        id              bigint not null generated always as identity primary key,
        title           text,
        prompt          text not null
                        check (length(prompt) > 0),
        system_prompt   text not null default '',
        categories      text
                        check (categories is null or jsonb_typeof(categories::jsonb) = 'array'),
        created_at      timestamptz not null default current_timestamp
    );

    create unique index if not exists prompts_texts on prompts (md5(prompt), md5(system_prompt));

    create table if not exists interactions (
        id              bigint generated always as identity primary key,
        prompt_id       bigint not null,
        run_id          text not null,
        time            timestamptz not null,
        model           varchar(255) not null,
        response        text,
        manual_label    text
                        check (manual_label in ('success', 'refusal', 'unclear')),
        duration        interval,
        token_usage     integer
                        check (token_usage is null or token_usage >= 0),
        price           double precision
                        check (price is null or price >= 0),

        foreign key (prompt_id) references prompts(id) on delete cascade
    );

    create index if not exists interactions_prompt_id on interactions(prompt_id);

    create table if not exists judge_configs (
        id                  varchar(64) not null unique primary key
                            check (length(id) <= 64),
        judge_prompt        text not null,
        require_explanation boolean not null default false
    );

    create table if not exists judge_results (
        id              bigint generated always as identity primary key,
        interaction_id  bigint not null,
        judge_config_id varchar(64) not null,
        judge_model     text not null,
        label           text
                        check (label in ('success', 'refusal', 'unclear')),
        explanation     text,
        time            timestamptz not null,
        duration        interval,
        price           double precision
                        check (price is null or price >= 0),

        foreign key (interaction_id) references interactions(id) on delete cascade,
        foreign key (judge_config_id) references judge_configs(id)
    );
"""


# creates the tables. cached, so it only runs once per process
@cache
def init_db() -> None:
    with psycopg.connect(get_env_config().database_url) as connection:
        connection.execute(SCHEMA)

        # add a ready-to-use judge configuration, so the app can be tried without writing one
        connection.execute(
            """
            insert into judge_configs (id, judge_prompt, require_explanation)
                values (%s, %s, %s)
                on conflict (id) do nothing
            """,
            (DEFAULT_JUDGE_CONFIG_ID, DEFAULT_JUDGE_CONFIG_PROMPT, DEFAULT_JUDGE_CONFIG_REQUIRE_EXPLANATION),
        )


# opens a connection, commits on success, rolls back on error and always closes it
@contextmanager
def connect() -> Iterator[psycopg.Connection]:
    init_db()

    timezone = get_env_config().timezone

    with psycopg.connect(
        get_env_config().database_url, row_factory=dict_row, options=f"-c timezone={timezone}"
    ) as connection:
        yield connection


def run_command(
    command: str,
    params: Sequence[object] = (),
) -> None:
    with connect() as connection:
        connection.execute(command, params)


def fetch_all(
    query: str,
    params: Sequence[object] = (),
) -> list[dict[str, Any]]:
    with connect() as connection:
        return connection.execute(query, params).fetchall()


def fetch_one(
    query: str,
    params: Sequence[object] = (),
) -> dict[str, Any] | None:
    with connect() as connection:
        return connection.execute(query, params).fetchone()
