"""Tests for the Speedtest Tracker coordinator."""
from __future__ import annotations

import inspect
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.speedtest_tracker.const import RUNNING_RETRY_SECONDS
from custom_components.speedtest_tracker.coordinator import SpeedtestTrackerCoordinator


async def test_scheduled_retry_callback_is_a_coroutine(hass: HomeAssistant) -> None:
    """Regression test for GH issues #2/#3.

    The delayed-refresh callback passed to async_call_later must be a
    coroutine function so Home Assistant runs it on the event loop. A plain
    function gets dispatched to an executor thread, where calling
    hass.async_create_task() raises a thread-safety error and the refresh is
    silently dropped (sensors stay "unknown" after a test run).
    """
    entry = MagicMock()
    entry.options = {}
    entry.data = {
        "base_url": "https://speedtest.example.com",
        "bearer_token": "token",
        "timeout": 10,
        "verify_ssl": True,
        "scan_interval": 300,
    }

    with patch(
        "custom_components.speedtest_tracker.coordinator.async_call_later"
    ) as mock_call_later:
        coordinator = SpeedtestTrackerCoordinator(hass, entry)
        coordinator.schedule_post_run_refresh()

    assert mock_call_later.call_count == 1
    _hass, seconds, callback = mock_call_later.call_args[0]
    assert seconds == RUNNING_RETRY_SECONDS
    assert inspect.iscoroutinefunction(callback)


async def test_running_status_preserves_previous_data_and_retries(
    hass: HomeAssistant,
) -> None:
    """While a test is 'running', previously known values are kept."""
    entry = MagicMock()
    entry.options = {}
    entry.data = {
        "base_url": "https://speedtest.example.com",
        "bearer_token": "token",
        "timeout": 10,
        "verify_ssl": True,
        "scan_interval": 300,
    }

    coordinator = SpeedtestTrackerCoordinator(hass, entry)
    coordinator.data = {"latest": {"download_bits": 123}, "stats": {}, "meta": {}}

    with patch.object(coordinator, "_schedule_running_retry") as mock_retry:
        merged = coordinator._merge_keep_previous_when_running(
            {"data": {"status": "running"}}, {"data": {}}
        )

    mock_retry.assert_called_once()
    assert merged["latest"]["download_bits"] == 123
    assert merged["meta"]["currently_running"] is True
