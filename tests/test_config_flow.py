"""Tests for the Speedtest Tracker config and options flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.speedtest_tracker.api import (
    SpeedtestTrackerApiClientAuthenticationError,
    SpeedtestTrackerApiClientCommunicationError,
    SpeedtestTrackerApiClientForbiddenError,
    SpeedtestTrackerApiClientSSLError,
)
from custom_components.speedtest_tracker.const import (
    CONF_BASE_URL,
    CONF_BEARER_TOKEN,
    CONF_RESULT_TIMEZONE,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_VERIFY_SSL,
    CONF_WEBHOOK_ID,
    DOMAIN,
    RESULT_TIMEZONE_UTC,
)

USER_INPUT = {
    CONF_BASE_URL: "https://speedtest.example.com/",
    CONF_BEARER_TOKEN: "test-token",
    CONF_SCAN_INTERVAL: 300,
    CONF_TIMEOUT: 20,
    CONF_VERIFY_SSL: True,
    CONF_WEBHOOK_ID: "a" * 32,
}


def _ok_responses():
    """Return patched (latest, stats) coroutine results for a successful validation."""
    return (
        AsyncMock(return_value={"message": "ok", "data": {}}),
        AsyncMock(return_value={"message": "ok", "data": {}}),
    )


async def test_user_flow_success(hass: HomeAssistant) -> None:
    latest, stats = _ok_responses()
    with (
        patch(
            "custom_components.speedtest_tracker.config_flow.SpeedtestTrackerApiClient.get_latest_result",
            latest,
        ),
        patch(
            "custom_components.speedtest_tracker.config_flow.SpeedtestTrackerApiClient.get_stats",
            stats,
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"

        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Speedtest Tracker"
    assert result2["data"][CONF_BASE_URL] == "https://speedtest.example.com"
    assert result2["data"][CONF_WEBHOOK_ID] == "a" * 32


async def test_user_flow_duplicate_aborts(hass: HomeAssistant) -> None:
    MockConfigEntry(
        domain=DOMAIN,
        unique_id="https://speedtest.example.com",
        data=USER_INPUT,
    ).add_to_hass(hass)

    latest, stats = _ok_responses()
    with (
        patch(
            "custom_components.speedtest_tracker.config_flow.SpeedtestTrackerApiClient.get_latest_result",
            latest,
        ),
        patch(
            "custom_components.speedtest_tracker.config_flow.SpeedtestTrackerApiClient.get_stats",
            stats,
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )

    assert result2["type"] is FlowResultType.ABORT
    assert result2["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("side_effect", "error_base"),
    [
        (SpeedtestTrackerApiClientAuthenticationError, "invalid_auth"),
        (SpeedtestTrackerApiClientForbiddenError, "forbidden"),
        (SpeedtestTrackerApiClientSSLError, "ssl_error"),
        (SpeedtestTrackerApiClientCommunicationError, "cannot_connect"),
        (ValueError, "unknown"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, side_effect: type[Exception], error_base: str
) -> None:
    with patch(
        "custom_components.speedtest_tracker.config_flow.SpeedtestTrackerApiClient.get_latest_result",
        AsyncMock(side_effect=side_effect("boom")),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )

    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": error_base}


async def test_options_flow_utc(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="https://speedtest.example.com",
        data=USER_INPUT,
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result2 = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SCAN_INTERVAL: 120,
            CONF_TIMEOUT: 15,
            CONF_VERIFY_SSL: True,
            CONF_RESULT_TIMEZONE: "utc",
        },
    )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["data"][CONF_RESULT_TIMEZONE] == RESULT_TIMEZONE_UTC
    assert result2["data"][CONF_SCAN_INTERVAL] == 120


async def test_options_flow_custom_timezone_invalid(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="https://speedtest.example.com",
        data=USER_INPUT,
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result2 = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SCAN_INTERVAL: 300,
            CONF_TIMEOUT: 20,
            CONF_VERIFY_SSL: True,
            CONF_RESULT_TIMEZONE: "custom",
        },
    )
    assert result2["step_id"] == "custom_timezone"

    result3 = await hass.config_entries.options.async_configure(
        result2["flow_id"],
        {CONF_RESULT_TIMEZONE: "Not/A_Real_Zone"},
    )

    assert result3["type"] is FlowResultType.FORM
    assert result3["errors"] == {"base": "invalid_timezone"}


async def test_options_flow_custom_timezone_valid(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="https://speedtest.example.com",
        data=USER_INPUT,
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result2 = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SCAN_INTERVAL: 300,
            CONF_TIMEOUT: 20,
            CONF_VERIFY_SSL: True,
            CONF_RESULT_TIMEZONE: "custom",
        },
    )
    result3 = await hass.config_entries.options.async_configure(
        result2["flow_id"],
        {CONF_RESULT_TIMEZONE: "Europe/Prague"},
    )

    assert result3["type"] is FlowResultType.CREATE_ENTRY
    assert result3["data"][CONF_RESULT_TIMEZONE] == "Europe/Prague"
