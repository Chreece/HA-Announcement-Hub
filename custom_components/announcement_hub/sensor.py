"""Queue status sensor for Announcement Hub."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import SIGNAL_UPDATE
from .manager import AnnouncementManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the queue sensor."""
    async_add_entities([AnnouncementQueueSensor(entry.runtime_data, entry.entry_id)])


class AnnouncementQueueSensor(SensorEntity):
    """Expose queue length and current/last job diagnostics."""

    _attr_has_entity_name = True
    _attr_translation_key = "queue"
    # Home Assistant can generate a localized entity ID from "Queue"; give
    # fresh installations a predictable ID while preserving existing IDs.
    _attr_suggested_object_id = "announcement_hub_queue"
    _attr_icon = "mdi:message-processing-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_unit_of_measurement = "announcements"

    # Queue and routing details are a live dashboard snapshot, not historical
    # sensor measurements. Keep them available to existing consumers without
    # copying every job and its routing history into Recorder on each update.
    _unrecorded_attributes = frozenset({
        "current", "active", "pending", "last", "prefetching",
        "ai_processing", "recent_ai", "person_destinations",
    })

    def __init__(self, manager: AnnouncementManager, entry_id: str) -> None:
        self._manager = manager
        self._attr_unique_id = f"{entry_id}_queue"

    @property
    def available(self) -> bool:
        return self._manager.running

    @property
    def native_value(self) -> int:
        return self._manager.queue_size

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = self._manager.status_dict()
        last = status.get("last") or {}
        return {
            **status,
            # Keep useful, compact delivery history without the nested job.
            "active_count": len(status.get("active") or ()),
            "prefetching_count": len(status.get("prefetching") or ()),
            "ai_processing_count": len(status.get("ai_processing") or ()),
            "last_status": last.get("status"),
            "last_level": last.get("level"),
            "last_finished_at": last.get("finished_at"),
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_UPDATE, self._async_handle_update
            )
        )

    @callback
    def _async_handle_update(self) -> None:
        self.async_write_ha_state()
