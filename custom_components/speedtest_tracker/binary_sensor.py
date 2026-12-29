"""Binary sensor platform for Speedtest Tracker."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import SpeedtestTrackerCoordinatorEntity

if TYPE_CHECKING:
    from . import SpeedtestTrackerConfigEntry


def _dig(data: dict[str, Any], *keys: str) -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


@dataclass(frozen=True, kw_only=True)
class SpeedtestTrackerBinarySensorDescription(BinarySensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], bool | None]


DESCRIPTIONS = (
    # The other entities keep the last result during a test.
    SpeedtestTrackerBinarySensorDescription(
        key="running",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda data: _dig(data, "meta", "currently_running"),
    ),
    SpeedtestTrackerBinarySensorDescription(
        key="healthy",
        icon="mdi:heart-pulse",
        value_fn=lambda data: _dig(data, "latest", "healthy"),
    ),
    SpeedtestTrackerBinarySensorDescription(
        key="scheduled",
        icon="mdi:calendar-clock",
        value_fn=lambda data: _dig(data, "latest", "scheduled"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpeedtestTrackerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [SpeedtestTrackerBinarySensor(coordinator, entry, d) for d in DESCRIPTIONS]
    )


class SpeedtestTrackerBinarySensor(
    SpeedtestTrackerCoordinatorEntity, BinarySensorEntity
):
    """Representation of a Speedtest Tracker binary sensor."""

    entity_description: SpeedtestTrackerBinarySensorDescription

    def __init__(
        self,
        coordinator,
        entry: ConfigEntry,
        description: SpeedtestTrackerBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator, entry)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_has_entity_name = True
        self._attr_translation_key = description.key

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.coordinator.data)
