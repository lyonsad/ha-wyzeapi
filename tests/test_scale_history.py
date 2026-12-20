"""Regression tests for entity identity and shared scale refresh."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntries
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.wyzeapi.const import DOMAIN
from custom_components.wyzeapi.scale import (
    SCALE_METRICS,
    ScaleCoordinator,
    WyzeScaleRefreshButton,
    WyzeScaleSensor,
    is_scale_model,
)


def test_scale_sensor_ids_and_units_are_backward_compatible():
    """The per-member ID and unit must match the deployed fork exactly."""
    legacy = {
        "weight": "kg",
        "bmi": None,
        "body_fat": "%",
        "muscle": "kg",
        "body_water": "%",
        "bone_mineral": "kg",
        "metabolic_age": "years",
        "body_vfr": None,
    }
    coordinator = SimpleNamespace(
        scale=SimpleNamespace(mac="AABBCCDDEEFF", nickname="Scale"),
        device_info={"identifiers": {(DOMAIN, "AABBCCDDEEFF")}},
        data={},
    )
    assert {m.key: m.unit for m in SCALE_METRICS if m.key in legacy} == legacy
    for member in ("primary", "member.1", "123"):
        for metric in SCALE_METRICS:
            sensor = WyzeScaleSensor(coordinator, member, metric)
            assert sensor.unique_id == f"AABBCCDDEEFF.{member}.{metric.key}"
            assert sensor.device_info is not None
            assert sensor.device_info["identifiers"] == {(DOMAIN, "AABBCCDDEEFF")}
            if metric.key in legacy:
                assert sensor.entity_registry_enabled_default
    assert not next(m for m in SCALE_METRICS if m.key == "protein").enabled


@pytest.mark.asyncio
async def test_registry_reuses_existing_entity_id(tmp_path):
    """A custom ID used by history and automations is retained by HA."""
    hass = HomeAssistant(str(tmp_path))
    try:
        hass.config_entries = ConfigEntries(hass, {})
        await hass.config_entries.async_initialize()
        dr.async_setup(hass)
        await dr.async_load(hass, load_empty=True)
        registry = er.async_get(hass)
        await registry.async_load(load_empty=True)
        old = registry.async_get_or_create(
            "sensor",
            DOMAIN,
            "AABBCCDDEEFF.primary.weight",
            suggested_object_id="existing_scale_weight",
        )
        coordinator = SimpleNamespace(
            scale=SimpleNamespace(mac="AABBCCDDEEFF", nickname="Renamed scale"),
            device_info={"identifiers": {(DOMAIN, "AABBCCDDEEFF")}},
        )
        new = WyzeScaleSensor(coordinator, "primary", SCALE_METRICS[0])
        reused = registry.async_get_or_create(
            "sensor", DOMAIN, new.unique_id, suggested_object_id="new_scale_weight"
        )
        assert reused.id == old.id
        assert reused.entity_id == "sensor.existing_scale_weight"
    finally:
        await hass.async_stop()


@pytest.mark.asyncio
async def test_refresh_button_publishes_one_snapshot_without_mixing_profiles(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    try:
        alice = SimpleNamespace(
            weight=72.4,
            measure_ts=1700000000000,
            legacy_member_key="a",
            family_member_id="a",
        )
        bob = SimpleNamespace(
            weight=81.2,
            measure_ts=1700000100000,
            legacy_member_key="b",
            family_member_id="b",
        )
        scale = SimpleNamespace(
            mac="AA",
            nickname="Scale",
            product_model="WL_SCU",
            firmware_ver="1",
            latest_record=bob,
            latest_by_member={"a": alice, "b": bob},
            family_members=[SimpleNamespace(id="a"), SimpleNamespace(id="b")],
            available=True,
        )
        service = SimpleNamespace(
            update=AsyncMock(return_value=scale), refresh_member=AsyncMock()
        )
        coordinator = ScaleCoordinator(hass, None, service, scale)
        coordinator.tracked_members = {"a", "b"}
        await WyzeScaleRefreshButton(coordinator).async_press()
        service.update.assert_awaited_once_with(scale)
        service.refresh_member.assert_awaited_once_with(scale, "a")
        assert WyzeScaleSensor(coordinator, "a", SCALE_METRICS[0]).native_value == 72.4
        assert WyzeScaleSensor(coordinator, "b", SCALE_METRICS[0]).native_value == 81.2
        assert (
            WyzeScaleSensor(coordinator, "unknown", SCALE_METRICS[0]).native_value
            is None
        )
        ts_metric = next(m for m in SCALE_METRICS if m.key == "measure_ts")
        assert WyzeScaleSensor(
            coordinator, "b", ts_metric
        ).native_value == datetime.fromtimestamp(1700000100, UTC)
        scale.available = False
        with pytest.raises(UpdateFailed):
            await coordinator._async_update_data()
    finally:
        await hass.async_stop()


@pytest.mark.parametrize("model", ["JA.SC", "JA.SC2", "WL_SCU"])
def test_legacy_scale_models_are_not_pruned_when_missing_from_device_list(model):
    assert is_scale_model(model)
