"""Tests for the reconfigure dialog."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.speedtest_tracker.const import (
    CONF_BASE_URL,
    CONF_BEARER_TOKEN,
    CONF_LOCAL_ONLY,
    CONF_RESULT_TIMEZONE,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_VERIFY_SSL,
    CONF_WEBHOOK_ID,
    DOMAIN,
)

from .test_init import BASE_URL, ENTRY_DATA, _mock_api


async def test_reconfigure_after_saved_options(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Saved options must not win over the values of the reconfigure dialog."""
    _mock_api(aioclient_mock)
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=BASE_URL,
        data=ENTRY_DATA,
        options={
            CONF_SCAN_INTERVAL: 120,
            CONF_TIMEOUT: 30,
            CONF_VERIFY_SSL: True,
            CONF_RESULT_TIMEZONE: "Europe/Prague",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_BASE_URL: BASE_URL,
            CONF_BEARER_TOKEN: "test-token",
            CONF_TIMEOUT: 60,
            CONF_VERIFY_SSL: False,
            CONF_WEBHOOK_ID: ENTRY_DATA[CONF_WEBHOOK_ID],
            CONF_LOCAL_ONLY: True,
        },
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"

    api = entry.runtime_data.api
    assert api._timeout.total == 60
    assert api._verify_ssl is False
    # The options that the dialog does not offer stay.
    assert entry.options == {
        CONF_SCAN_INTERVAL: 120,
        CONF_RESULT_TIMEZONE: "Europe/Prague",
    }

    # Both dialogs show the new values.
    result = await entry.start_reconfigure_flow(hass)
    values = result["data_schema"]({})
    assert (values[CONF_TIMEOUT], values[CONF_VERIFY_SSL]) == (60, False)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    values = result["data_schema"]({})
    assert (values[CONF_TIMEOUT], values[CONF_VERIFY_SSL]) == (60, False)
