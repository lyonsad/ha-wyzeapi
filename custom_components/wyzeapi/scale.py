"""Shared Wyze scale polling and measurements.

Based on the scale measurements and refresh button in armedad's
SecKatie/ha-wyzeapi#895. This fork retains the deployed per-member IDs.
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import ATTR_ATTRIBUTION, EntityCategory, PERCENTAGE
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util.dt import utc_from_timestamp
import logging

from .const import DOMAIN

if TYPE_CHECKING:
    from wyzeapy.services.scale_service import Scale, ScaleService

_LOGGER = logging.getLogger(__name__)
SCALE_COORDINATORS = "scale_coordinators"


def is_scale_model(model: str | None) -> bool:
    """Recognize legacy scale models even if absent from a cloud device list."""
    return bool(model and (model in ("JA.SC", "JA.SC2") or model.startswith("WL_SC")))


@dataclass(frozen=True)
class Metric:
    """Describe one scale sensor; legacy units and metric keys must not change."""

    key: str
    name: str
    unit: str | None = None
    device_class: SensorDeviceClass | None = None
    enabled: bool = True


WEIGHT = SensorDeviceClass.WEIGHT
SCALE_METRICS = (
    Metric("weight", "Weight", "kg", WEIGHT),
    Metric("bmi", "BMI"),
    Metric("body_fat", "Body Fat", PERCENTAGE),
    Metric("muscle", "Muscle Mass", "kg", WEIGHT),
    Metric("body_water", "Body Water", PERCENTAGE),
    Metric("bone_mineral", "Bone Mineral", "kg", WEIGHT),
    Metric("metabolic_age", "Metabolic Age", "years"),
    Metric("body_vfr", "Visceral Fat"),
    Metric("measure_ts", "Last Measured", device_class=SensorDeviceClass.TIMESTAMP),
    Metric("protein", "Protein", PERCENTAGE, enabled=False),
    Metric("bmr", "Basal Metabolic Rate", "kcal/day", enabled=False),
    Metric("heart_rate", "Heart Rate", "bpm", enabled=False),
)


class ScaleCoordinator(DataUpdateCoordinator):
    """Make one cloud refresh available to all sensors on the same scale."""

    def __init__(self, hass, entry, service: "ScaleService", scale: "Scale"):
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"Wyze scale {scale.nickname}",
            update_interval=timedelta(minutes=5),
        )
        self.service = service
        self.scale = scale
        self.tracked_members: set[str] = set()

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.scale.mac)},
            name=self.scale.nickname,
            manufacturer="WyzeLabs",
            model=self.scale.product_model,
            sw_version=self.scale.firmware_ver,
        )

    async def _async_update_data(self):
        self.scale = await self.service.update(self.scale)
        if not self.scale.available:
            raise UpdateFailed("Unable to refresh Wyze scale measurements")
        latest = self.scale.latest_record
        # Only ask for profiles we can map to the scale's cloud roster or cache.
        known = {member.id for member in self.scale.family_members}
        known.update(
            key
            for key, record in self.scale.latest_by_member.items()
            if record.family_member_id
        )
        for member in sorted(self.tracked_members & known):
            if latest is None or member != latest.legacy_member_key:
                await self.service.refresh_member(self.scale, member)
        return dict(self.scale.latest_by_member)


class WyzeScaleSensor(CoordinatorEntity[ScaleCoordinator], SensorEntity):
    """A measurement tied to its existing scale/member/metric identity."""

    def __init__(self, coordinator: ScaleCoordinator, member_id: str, metric: Metric):
        super().__init__(coordinator)
        self.member_id = member_id
        self.metric = metric
        self._attr_unique_id = f"{coordinator.scale.mac}.{member_id}.{metric.key}"
        self._attr_name = f"{coordinator.scale.nickname} {metric.name}"
        self._attr_native_unit_of_measurement = metric.unit
        self._attr_device_class = metric.device_class
        self._attr_entity_registry_enabled_default = metric.enabled
        self._attr_device_info = coordinator.device_info
        self._attr_extra_state_attributes = {ATTR_ATTRIBUTION: "Data provided by Wyze"}
        if metric.device_class != SensorDeviceClass.TIMESTAMP:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        """Return the selected family member's latest value, never another's."""
        record = (self.coordinator.data or {}).get(self.member_id)
        value = getattr(record, self.metric.key, None)
        if self.metric.key == "measure_ts" and value is not None:
            return utc_from_timestamp(value / 1000)
        return value


class WyzeScaleRefreshButton(CoordinatorEntity[ScaleCoordinator], ButtonEntity):
    """Refresh scale data immediately for all measurement entities."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_name = "Refresh"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator: ScaleCoordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.scale.mac}-refresh"
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        await self.coordinator.async_refresh()
        if not self.coordinator.last_update_success:
            raise HomeAssistantError("Unable to refresh Wyze scale measurements.")
