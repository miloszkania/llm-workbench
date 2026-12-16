from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import streamlit as st
from openrouter import operations

from llm_workbench import records
from llm_workbench.config import get_env_config
from llm_workbench.errors import OpenRouterRequestError
from llm_workbench.llm import openrouter_api
from llm_workbench.ui import error_display, prompt_controls


def prompt_picker(canvas: Any = st.sidebar) -> None:
    saved_prompts = records.get_prompts_by_recent_use()

    if not saved_prompts:
        return

    canvas.subheader("Show prompt results")

    prompt_id = canvas.selectbox(
        "Prompt",
        options=list(saved_prompts),
        format_func=lambda prompt_id: prompt_controls.format_prompt_option(saved_prompts[prompt_id]),
        index=None,
        placeholder="Select a prompt",
        key="sidebar_prompt_id",
    )

    if canvas.button("Open", disabled=prompt_id is None, key="sidebar_open_prompt_button"):
        st.switch_page("pages/experiment_results.py", query_params={"prompt": prompt_id})

    canvas.divider()


# short TTL so credits and usage stay reasonably fresh after runs
@st.cache_data(ttl="1m", show_spinner=False)
def get_key_metadata() -> operations.GetCurrentKeyData:
    return openrouter_api.get_key_metadata()


@st.cache_data(ttl="1m", show_spinner=False)
def get_credits() -> operations.GetCreditsData:
    return openrouter_api.get_credits()


def api_key_details(canvas: Any = st.sidebar) -> None:
    canvas.subheader("OpenRouter Details")

    # check if the api key can be authentified
    with canvas.spinner(text="Fetching account information…"):
        # get key metadata
        try:
            metadata = get_key_metadata()
        except OpenRouterRequestError as error:
            error_display.display_error(error, canvas, context="Could not fetch API key information.")
            return

        # get credits
        try:
            credits = get_credits()
        except OpenRouterRequestError as error:
            error_display.display_error(error, canvas, context="Could not fetch credit information.")
            return

    # key label
    canvas.write(f"**API Key:** 🟢 `{metadata.label}`")

    # key expiration
    if metadata.expires_at:
        local_expiration_date = metadata.expires_at.astimezone(get_env_config().timezone)

        # check if the key expires in less than 24 hours
        if metadata.expires_at - datetime.now(ZoneInfo("UTC")) < timedelta(days=1):
            canvas.write(f"**Expires at:** ⚠️ {local_expiration_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            canvas.write(f"**Expires at:** {local_expiration_date.strftime('%Y-%m-%d %H:%M:%S')}")

    # credits
    remaining_credits = credits.total_credits - credits.total_usage
    canvas.write(f"**Remaining credits:** ${remaining_credits:.4f}")

    canvas.space("xxsmall")

    # key limit
    if metadata.limit:
        canvas.progress(metadata.limit_remaining / metadata.limit)
        canvas.write(f"**Credit limit:** ${metadata.limit_remaining:.4f} / ${metadata.limit:.4f} remaining")

        canvas.space("xxsmall")

    # usage
    canvas.write(f"**Daily usage:** ${metadata.usage_daily:.4f}")
    canvas.write(f"**Weekly usage:** ${metadata.usage_weekly:.4f}")
    canvas.write(f"**Monthly usage:** ${metadata.usage_monthly:.4f}")
