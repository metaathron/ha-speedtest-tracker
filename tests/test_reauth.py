"""Tests of replacing a token that stopped working."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.speedtest_tracker.const import (
    CONF_BEARER_TOKEN,
    DOMAIN,
    LATEST_PATH,
)

from .test_init import BASE_URL, ENTRY_DATA, _mock_api


async def test_reauth(hass: HomeAssistant, aioclient_mock) -> None:
    """A refused token is asked for again, without touching other settings."""
    _mock_api(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", status=401)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    (flow,) = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH

    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_BEARER_TOKEN: "wrong"}
    )
    assert result["errors"] == {"base": "invalid_auth"}

    aioclient_mock.clear_requests()
    _mock_api(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_BEARER_TOKEN: " new "}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data == {**ENTRY_DATA, CONF_BEARER_TOKEN: "new"}
    assert entry.state is ConfigEntryState.LOADED


@pytest.mark.parametrize("status", [403, 500])
async def test_other_errors_do_not_ask_for_a_token(
    hass: HomeAssistant, aioclient_mock, status: int
) -> None:
    """Only a refused token starts the repair."""
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", status=status)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert not hass.config_entries.flow.async_progress()
