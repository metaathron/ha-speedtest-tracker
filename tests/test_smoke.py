"""Smoke test: confirm the integration is discoverable and importable in the harness."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration


async def test_integration_discoverable(hass: HomeAssistant) -> None:
    integration = await async_get_integration(hass, "speedtest_tracker")
    assert integration.domain == "speedtest_tracker"
