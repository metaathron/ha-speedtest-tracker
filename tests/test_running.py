"""Tests for the time when Speedtest Tracker measures."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.speedtest_tracker.const import (
    DOMAIN,
    LATEST_PATH,
    RUN_PATH,
    STATS_PATH,
)

from .test_init import BASE_URL, ENTRY_DATA, _mock_api

IN_PROGRESS = ["waiting", "started", "checking", "benchmarking", "running"]


def _mock_in_progress(aioclient_mock, status: str) -> None:
    """Answer as the server does for a result without values yet."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        f"{BASE_URL}{LATEST_PATH}",
        json={"message": "ok", "data": {"status": status, "data": None}},
    )
    aioclient_mock.get(
        f"{BASE_URL}{STATS_PATH}",
        json={"message": "ok", "data": {"total_results": 1}},
    )
    aioclient_mock.post(
        f"{BASE_URL}{RUN_PATH}", json={"message": "ok", "data": {"status": status}}
    )


def _download(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_download"
    )
    return hass.states.get(entity_id).state


def _running(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{entry.entry_id}_running"
    )
    return hass.states.get(entity_id).state


async def _wait(hass: HomeAssistant, seconds: int) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


@pytest.mark.parametrize("status", IN_PROGRESS)
async def test_values_stay_during_a_test(
    hass: HomeAssistant, aioclient_mock, status: str
) -> None:
    """The button starts a test; the values stay until it is finished."""
    _mock_api(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert _download(hass, entry) == "500.0"
    assert _running(hass, entry) == "off"

    _mock_in_progress(aioclient_mock, status)
    button = er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{entry.entry_id}_run_test"
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": button}, blocking=True
    )
    await hass.async_block_till_done()
    assert _download(hass, entry) == "500.0"
    assert _running(hass, entry) == "on"

    aioclient_mock.clear_requests()
    _mock_api(aioclient_mock)
    await _wait(hass, 25)
    assert _download(hass, entry) == "500.0"
    assert _running(hass, entry) == "off"
    assert entry.runtime_data.data["meta"] == {"currently_running": False}
    assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("status", IN_PROGRESS)
async def test_start_during_a_test(
    hass: HomeAssistant, aioclient_mock, status: str
) -> None:
    """Without older values the result is read soon, not at the next poll."""
    _mock_in_progress(aioclient_mock, status)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert _download(hass, entry) == "unknown"
    assert _running(hass, entry) == "on"

    aioclient_mock.clear_requests()
    _mock_api(aioclient_mock)
    await _wait(hass, 11)
    assert _download(hass, entry) == "500.0"
    assert _running(hass, entry) == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)
