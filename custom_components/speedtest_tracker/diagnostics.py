"""Diagnostics support for Speedtest Tracker."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant

from . import SpeedtestTrackerConfigEntry

# People attach diagnostics to public issues. Every text is hidden, except for
# these keys, so that a new field of the server cannot leak anything.
SAFE_TEXTS = {
    "created_at",
    "last_running_status",
    "result_timezone",
    "service",
    "status",
    "updated_at",
}


def _hide_texts(value: Any, key: str | None = None) -> Any:
    """Replace the texts that are not known to be harmless."""
    if isinstance(value, dict):
        return {name: _hide_texts(item, name) for name, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_hide_texts(item, key) for item in value]
    if isinstance(value, str) and value and key not in SAFE_TEXTS:
        return REDACTED
    return value


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SpeedtestTrackerConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    return _hide_texts(
        {
            "entry": {"data": dict(entry.data), "options": dict(entry.options)},
            "last_update_success": coordinator.last_update_success,
            "data": coordinator.data,
        }
    )
