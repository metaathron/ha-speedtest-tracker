"""Sensor platform for Speedtest Tracker."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, tzinfo
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfDataRate, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_BYTES_PER_SECOND,
    CONF_RESULT_TIMEZONE,
    DEFAULT_RESULT_TIMEZONE,
    RESULT_TIMEZONE_LOCAL,
)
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
class SpeedtestTrackerSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]
    attr_fn: Callable[[dict[str, Any], ConfigEntry], dict[str, Any]] | None = None
    stats_device: bool = False
    entity_category = None


CURRENT_SENSORS: tuple[SpeedtestTrackerSensorDescription, ...] = (
    SpeedtestTrackerSensorDescription(
        key="download",
        icon="mdi:download-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "latest", "download_bits") or 0) / 1_000_000, 2)
            if _dig(data, "latest", "download_bits") is not None
            else None
        ),
        attr_fn=lambda data, entry: {
            ATTR_BYTES_PER_SECOND: _dig(data, "latest", "download"),
        },
    ),
    SpeedtestTrackerSensorDescription(
        key="upload",
        icon="mdi:upload-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "latest", "upload_bits") or 0) / 1_000_000, 2)
            if _dig(data, "latest", "upload_bits") is not None
            else None
        ),
        attr_fn=lambda data, entry: {
            ATTR_BYTES_PER_SECOND: _dig(data, "latest", "upload"),
        },
    ),
    SpeedtestTrackerSensorDescription(
        key="ping",
        icon="mdi:timer-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "ping"),
    ),
    SpeedtestTrackerSensorDescription(
        key="packet_loss",
        icon="mdi:percent-outline",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "data", "packetLoss"),
    ),
    SpeedtestTrackerSensorDescription(
        key="ping_jitter",
        icon="mdi:waves-arrow-right",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "data", "ping", "jitter"),
    ),
    SpeedtestTrackerSensorDescription(
        key="download_latency_low",
        icon="mdi:download",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(
            data, "latest", "data", "download", "latency", "low"
        ),
    ),
    SpeedtestTrackerSensorDescription(
        key="download_latency_iqm",
        icon="mdi:download",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(
            data, "latest", "data", "download", "latency", "iqm"
        ),
    ),
    SpeedtestTrackerSensorDescription(
        key="download_latency_high",
        icon="mdi:download",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(
            data, "latest", "data", "download", "latency", "high"
        ),
    ),
    SpeedtestTrackerSensorDescription(
        key="download_jitter",
        icon="mdi:download",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(
            data, "latest", "data", "download", "latency", "jitter"
        ),
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_latency_low",
        icon="mdi:upload",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "data", "upload", "latency", "low"),
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_latency_iqm",
        icon="mdi:upload",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "data", "upload", "latency", "iqm"),
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_latency_high",
        icon="mdi:upload",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "data", "upload", "latency", "high"),
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_jitter",
        icon="mdi:upload",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(
            data, "latest", "data", "upload", "latency", "jitter"
        ),
    ),
    SpeedtestTrackerSensorDescription(
        key="download_elapsed",
        icon="mdi:clock-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "data", "download", "elapsed"),
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_elapsed",
        icon="mdi:clock-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "latest", "data", "upload", "elapsed"),
    ),
    SpeedtestTrackerSensorDescription(
        key="server",
        icon="mdi:server-network",
        value_fn=lambda data: _dig(data, "latest", "data", "server", "name"),
        attr_fn=lambda data, entry: {
            "server_id": _dig(data, "latest", "data", "server", "id"),
            "server_country": _dig(data, "latest", "data", "server", "country"),
            "server_location": _dig(data, "latest", "data", "server", "location"),
            "isp": _dig(data, "latest", "data", "isp"),
            "host": _dig(data, "latest", "data", "server", "host"),
            "port": _dig(data, "latest", "data", "server", "port"),
            "ip": _dig(data, "latest", "data", "server", "ip"),
        },
    ),
    SpeedtestTrackerSensorDescription(
        key="status",
        icon="mdi:list-status",
        value_fn=lambda data: _dig(data, "latest", "status"),
        attr_fn=lambda data, entry: {
            "service": _dig(data, "latest", "service"),
            "scheduled": _dig(data, "latest", "scheduled"),
        },
    ),
    SpeedtestTrackerSensorDescription(
        key="last_test_time",
        icon="mdi:clock-time-eight-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: _dig(data, "latest", "updated_at"),
    ),
    SpeedtestTrackerSensorDescription(
        key="result_url",
        icon="mdi:link-variant",
        value_fn=lambda data: _dig(data, "latest", "data", "result", "url"),
    ),
)

STAT_SENSORS: tuple[SpeedtestTrackerSensorDescription, ...] = (
    SpeedtestTrackerSensorDescription(
        key="ping_avg",
        icon="mdi:timer-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "stats", "ping", "avg"),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="ping_min",
        icon="mdi:timer-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "stats", "ping", "min"),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="ping_max",
        icon="mdi:timer-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "stats", "ping", "max"),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="download_avg",
        icon="mdi:download-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "stats", "download", "avg_bits") or 0) / 1_000_000, 2)
            if _dig(data, "stats", "download", "avg_bits") is not None
            else None
        ),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="download_min",
        icon="mdi:download-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "stats", "download", "min_bits") or 0) / 1_000_000, 2)
            if _dig(data, "stats", "download", "min_bits") is not None
            else None
        ),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="download_max",
        icon="mdi:download-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "stats", "download", "max_bits") or 0) / 1_000_000, 2)
            if _dig(data, "stats", "download", "max_bits") is not None
            else None
        ),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_avg",
        icon="mdi:upload-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "stats", "upload", "avg_bits") or 0) / 1_000_000, 2)
            if _dig(data, "stats", "upload", "avg_bits") is not None
            else None
        ),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_min",
        icon="mdi:upload-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "stats", "upload", "min_bits") or 0) / 1_000_000, 2)
            if _dig(data, "stats", "upload", "min_bits") is not None
            else None
        ),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="upload_max",
        icon="mdi:upload-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: (
            round((_dig(data, "stats", "upload", "max_bits") or 0) / 1_000_000, 2)
            if _dig(data, "stats", "upload", "max_bits") is not None
            else None
        ),
        stats_device=True,
    ),
    SpeedtestTrackerSensorDescription(
        key="total_results",
        icon="mdi:counter",
        # Not a total, because the server can delete old results.
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _dig(data, "stats", "total_results"),
        stats_device=True,
    ),
)


async def _async_get_result_timezone(entry: ConfigEntry) -> tzinfo | None:
    """Return the time zone of the server, None for the one of Home Assistant."""
    name = entry.options.get(
        CONF_RESULT_TIMEZONE,
        entry.data.get(CONF_RESULT_TIMEZONE, DEFAULT_RESULT_TIMEZONE),
    )
    if name == RESULT_TIMEZONE_LOCAL:
        return None
    return await dt_util.async_get_time_zone(name) or dt_util.UTC


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpeedtestTrackerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    result_timezone = await _async_get_result_timezone(entry)
    entities: list[SensorEntity] = [
        SpeedtestTrackerSensor(coordinator, entry, description, result_timezone)
        for description in (*CURRENT_SENSORS, *STAT_SENSORS)
    ]
    async_add_entities(entities)


class SpeedtestTrackerSensor(SpeedtestTrackerCoordinatorEntity, SensorEntity):
    """Representation of a Speedtest Tracker sensor."""

    entity_description: SpeedtestTrackerSensorDescription

    def __init__(
        self,
        coordinator,
        entry: ConfigEntry,
        description: SpeedtestTrackerSensorDescription,
        result_timezone: tzinfo | None,
    ) -> None:
        super().__init__(coordinator, entry, description.stats_device)
        self._result_timezone = result_timezone
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_has_entity_name = True
        self._attr_translation_key = description.key

    @property
    def native_value(self):
        if self.entity_description.key == "last_test_time":
            value = self.entity_description.value_fn(self.coordinator.data)
            if not value:
                return None
            try:
                naive_dt = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                return None
            return naive_dt.replace(
                tzinfo=self._result_timezone or dt_util.get_default_time_zone()
            )
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self):
        if self.entity_description.attr_fn is None:
            return None
        attrs = self.entity_description.attr_fn(self.coordinator.data, self._entry)
        return {k: v for k, v in attrs.items() if v is not None}
