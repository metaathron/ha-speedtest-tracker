"""Tests of the diagnostics."""

from __future__ import annotations

import json

from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.speedtest_tracker.const import DOMAIN, LATEST_PATH, STATS_PATH
from custom_components.speedtest_tracker.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .test_init import BASE_URL, ENTRY_DATA

PRIVATE = (
    "test-token",
    "example.com",
    "a" * 32,
    "My ISP",
    "203.0.113.7",
    "AA:BB",
    "speedtest.net",
)


async def test_diagnostics(hass: HomeAssistant, aioclient_mock) -> None:
    """Diagnostics are attached to public issues, so nothing private may leak."""
    aioclient_mock.get(
        f"{BASE_URL}{LATEST_PATH}",
        json={
            "message": "ok",
            "data": {
                "status": "completed",
                "download_bits": 500,
                "data": {
                    "isp": "My ISP",
                    "interface": {"externalIp": "203.0.113.7", "macAddr": "AA:BB"},
                    "result": {"url": "https://www.speedtest.net/result/c/1"},
                },
            },
        },
    )
    aioclient_mock.get(f"{BASE_URL}{STATS_PATH}", json={"message": "ok", "data": {}})
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BASE_URL, data=ENTRY_DATA)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    text = json.dumps(diagnostics)
    for private in PRIVATE:
        assert private not in text
    assert diagnostics["data"]["latest"]["status"] == "completed"
    assert diagnostics["data"]["latest"]["download_bits"] == 500
