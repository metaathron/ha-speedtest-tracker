"""Tests for setting up and unloading a Speedtest Tracker config entry."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.speedtest_tracker.const import (
    CONF_BASE_URL,
    CONF_BEARER_TOKEN,
    CONF_LOCAL_ONLY,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_VERIFY_SSL,
    CONF_WEBHOOK_ID,
    DOMAIN,
    LATEST_PATH,
    STATS_PATH,
)
from custom_components.speedtest_tracker.coordinator import SpeedtestTrackerCoordinator

BASE_URL = "https://speedtest.example.com"

ENTRY_DATA = {
    CONF_BASE_URL: BASE_URL,
    CONF_BEARER_TOKEN: "test-token",
    CONF_SCAN_INTERVAL: 300,
    CONF_TIMEOUT: 20,
    CONF_VERIFY_SSL: True,
    CONF_WEBHOOK_ID: "a" * 32,
}


def _mock_api(aioclient_mock) -> None:
    aioclient_mock.get(
        f"{BASE_URL}{LATEST_PATH}",
        json={
            "message": "ok",
            "data": {
                "status": "completed",
                "healthy": True,
                "scheduled": False,
                "service": "ookla",
                "download_bits": 500_000_000,
                "upload_bits": 50_000_000,
                "updated_at": "2026-01-01 12:00:00",
                "data": {},
            },
        },
    )
    aioclient_mock.get(
        f"{BASE_URL}{STATS_PATH}",
        json={"message": "ok", "data": {"total_results": 1}},
    )


async def test_setup_and_unload_entry(hass: HomeAssistant, aioclient_mock) -> None:
    _mock_api(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert isinstance(entry.runtime_data, SpeedtestTrackerCoordinator)
    assert entry.runtime_data.data["latest"]["status"] == "completed"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_webhook_triggers_refresh(
    hass: HomeAssistant, hass_client_no_auth, aioclient_mock
) -> None:
    _mock_api(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    client = await hass_client_no_auth()
    resp = await client.post(f"/api/webhook/{ENTRY_DATA[CONF_WEBHOOK_ID]}")
    assert resp.status == 200
    await hass.async_block_till_done()

    # The webhook handler requests a coordinator refresh; confirm the
    # coordinator is still healthy and holds fresh data (no exception raised).
    assert entry.runtime_data.last_update_success


@pytest.mark.parametrize(
    ("extra", "refreshed"),
    [({}, True), ({CONF_LOCAL_ONLY: False}, True), ({CONF_LOCAL_ONLY: True}, False)],
)
async def test_webhook_from_the_internet(
    hass: HomeAssistant,
    hass_client_no_auth,
    aioclient_mock,
    extra: dict[str, bool],
    refreshed: bool,
) -> None:
    """Outside calls are ignored if limited; older entries are not limited."""
    _mock_api(aioclient_mock)
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=BASE_URL, data={**ENTRY_DATA, **extra}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    client = await hass_client_no_auth()
    with (
        patch("homeassistant.util.network.is_local", return_value=False),
        patch.object(entry.runtime_data, "async_request_refresh") as refresh,
    ):
        resp = await client.post(f"/api/webhook/{ENTRY_DATA[CONF_WEBHOOK_ID]}")
    assert resp.status == 200
    assert refresh.called is refreshed


@pytest.mark.parametrize(
    ("language", "name"),
    [("en", "Run test"), ("cs", "Spustit test"), ("de", "Test starten")],
)
async def test_button_name_is_translated(
    hass: HomeAssistant, aioclient_mock, language: str, name: str
) -> None:
    hass.config.language = language
    _mock_api(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    (button,) = hass.states.async_all("button")
    assert button.name.endswith(name)
