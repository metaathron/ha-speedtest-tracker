"""Tests for the sensors."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.components.sensor import SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.speedtest_tracker.const import (
    CONF_RESULT_TIMEZONE,
    CONF_WEBHOOK_ID,
    DOMAIN,
)
from custom_components.speedtest_tracker.sensor import CURRENT_SENSORS, STAT_SENSORS

from .test_init import BASE_URL, ENTRY_DATA, _mock_api


async def _setup(hass: HomeAssistant, options: dict[str, str]) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA, options=options
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, "2026-01-01T12:00:00+00:00"),
        ({CONF_RESULT_TIMEZONE: "UTC"}, "2026-01-01T12:00:00+00:00"),
        ({CONF_RESULT_TIMEZONE: "Europe/Prague"}, "2026-01-01T11:00:00+00:00"),
        ({CONF_RESULT_TIMEZONE: "local"}, "2026-01-01T17:00:00+00:00"),
        ({CONF_RESULT_TIMEZONE: "Not/A_Real_Zone"}, "2026-01-01T12:00:00+00:00"),
    ],
)
async def test_last_test_time(
    hass: HomeAssistant, aioclient_mock, options: dict[str, str], expected: str
) -> None:
    """The time zone is applied without reading its file in the event loop."""
    await hass.config.async_set_time_zone("America/New_York")
    _mock_api(aioclient_mock)
    with patch(
        "homeassistant.util.dt.get_time_zone", side_effect=AssertionError("blocking")
    ):
        entry = await _setup(hass, options)
        entity_id = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_last_test_time"
        )
        assert hass.states.get(entity_id).state == expected


async def test_webhook_id_is_not_in_the_states(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Every user can read the states, so the webhook ID must not be there."""
    _mock_api(aioclient_mock)
    entry = await _setup(hass, {})
    states = hass.states.async_all()
    assert states
    assert not [s for s in states if ENTRY_DATA[CONF_WEBHOOK_ID] in str(s.as_dict())]

    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_status"
    )
    attributes = hass.states.get(entity_id).attributes
    assert attributes["service"] == "ookla"
    assert attributes["scheduled"] is False


def test_measured_values_have_statistics() -> None:
    """Home Assistant keeps the long-term history only of sensors with a state class."""
    texts = {"server", "status", "last_test_time", "result_url"}
    for description in (*CURRENT_SENSORS, *STAT_SENSORS):
        expected = None if description.key in texts else SensorStateClass.MEASUREMENT
        assert description.state_class is expected, description.key
