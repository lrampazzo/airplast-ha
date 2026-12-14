"""Switch platform for Airplast integration.

Exposes per-device boolean controls:
- Buzzer (on/off via /Device/set-buzzer, available when buzzerEnabled is reported)
- Schedule Mode (manual/scheduled via /Device/change-mode, available when schedule is supported)
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import AirplastHAClient
from .client import AirplastRequestError, ChangeModeRequest, ScheduleState
from .const import DATA_CLIENT, DATA_COORDINATOR, DOMAIN
from .coordinator import AirplastCoordinator
from .entity import AirplastEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: AirplastCoordinator = hass.data[DOMAIN][entry.entry_id][DATA_COORDINATOR]
    client: AirplastHAClient = hass.data[DOMAIN][entry.entry_id][DATA_CLIENT]

    known_serials: set[str] = set()

    def _add_new_entities() -> None:
        if not coordinator.data:
            return
        new_entities: list[SwitchEntity] = []
        for house_data in coordinator.data.values():
            for serial in house_data.get("devices", {}):
                if serial not in known_serials:
                    known_serials.add(serial)
                    new_entities.append(AirplastBuzzerSwitch(coordinator, client, serial))
                    new_entities.append(AirplastScheduleModeSwitch(coordinator, client, serial))
        if new_entities:
            async_add_entities(new_entities)

    _add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_entities))


class AirplastBuzzerSwitch(AirplastEntity, SwitchEntity):
    """Switch entity to enable or disable the device acoustic buzzer."""

    _attr_name = "Buzzer"
    _attr_translation_key = "buzzer"
    _attr_icon = "mdi:volume-high"

    def __init__(
        self,
        coordinator: AirplastCoordinator,
        client: AirplastHAClient,
        serial_number: str,
    ) -> None:
        super().__init__(coordinator, serial_number, "switch_buzzer")
        self._client = client

    @property
    def available(self) -> bool:
        if not super().available:
            return False
        status = self._status
        return status is not None and status.buzzerEnabled is not None

    @property
    def is_on(self) -> bool | None:
        status = self._status
        if status is None:
            return None
        return status.buzzerEnabled

    async def _set_buzzer(self, enabled: bool) -> None:
        try:
            success = await self._client.async_set_device_buzzer(self._serial_number, enabled)
        except AirplastRequestError as exc:
            raise HomeAssistantError(f"Failed to set buzzer: {exc}") from exc
        if not success:
            raise HomeAssistantError(
                f"set-buzzer returned a non-OK status for device {self._serial_number}"
            )
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set_buzzer(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set_buzzer(False)


class AirplastScheduleModeSwitch(AirplastEntity, SwitchEntity):
    """Switch entity to toggle weekly scheduled mode on or off."""

    _attr_name = "Schedule Mode"
    _attr_translation_key = "schedule_mode"
    _attr_icon = "mdi:calendar-clock"

    def __init__(
        self,
        coordinator: AirplastCoordinator,
        client: AirplastHAClient,
        serial_number: str,
    ) -> None:
        super().__init__(coordinator, serial_number, "switch_schedule_mode")
        self._client = client

    @property
    def available(self) -> bool:
        if not super().available:
            return False
        status = self._status
        if status is None or status.isScheduled is None:
            return False
        return status.isScheduled in (ScheduleState.ON, ScheduleState.OFF)

    @property
    def is_on(self) -> bool | None:
        status = self._status
        if status is None or status.isScheduled is None:
            return None
        if status.isScheduled == ScheduleState.NOT_AVAILABLE:
            return None
        return status.isScheduled == ScheduleState.ON

    async def _set_schedule_mode(self, enabled: bool) -> None:
        status = self._status
        if status is None:
            raise HomeAssistantError("Device status unavailable")

        request = ChangeModeRequest(
            deviceSerialNumber=self._serial_number,
            operatingMode=status.operatingMode,
            fanSpeed=status.fanSpeed,
            humidityLevel=status.humidityLevel,
            lightSensorLevel=status.lightSensorLevel,
            isScheduleMode=enabled,
        )
        try:
            success = await self._client.async_change_working_mode(request)
        except AirplastRequestError as exc:
            raise HomeAssistantError(f"Failed to set schedule mode: {exc}") from exc
        if not success:
            raise HomeAssistantError(
                f"change-mode returned a non-OK status for device {self._serial_number}"
            )
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set_schedule_mode(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set_schedule_mode(False)
