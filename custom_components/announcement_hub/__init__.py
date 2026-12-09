"""Announcement Hub integration."""

from __future__ import annotations

import json
import logging
import re
from uuid import uuid4
from pathlib import Path
from typing import Any

import probatio

from homeassistant.components.conversation.agent_manager import get_agent_manager
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.notify.const import DOMAIN as NOTIFY_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import (
    HassJob,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.service import async_set_service_schema
from homeassistant.helpers.start import async_at_started
from homeassistant.util.yaml import load_yaml_dict

from .const import (
    ATTR_COMPANION_TTS,
    ATTR_CLICK_ACTION,
    ATTR_INCLUDE_CURRENT,
    ATTR_JOB_ID,
    ATTR_LANGUAGE,
    ATTR_LEVEL,
    ATTR_NOTIFY_DATA,
    ATTR_OCCUPIED_ONLY,
    ATTR_USE_AI,
    ATTR_AI_AGENT,
    ATTR_AI_MODE,
    ATTR_OUTPUT,
    ATTR_AREA,
    ATTR_TARGET_PERSON,
    ATTR_PERSON_DESTINATION,
    ATTR_PERSON_DESTINATION_FALLBACK,
    ATTR_PERSON_INTEGRATION,
    ATTR_PERSON_DEVICE,
    ATTR_PERSON_TRANSLATE,
    ATTR_PERSON_GREETING,
    ATTR_PRE_ANNOUNCE_SOUND,
    ATTR_TTS_ENGINE,
    ATTR_MANUAL_TARGETS,
    ATTR_INTEGRATION,
    ATTR_DEVICE,
    ATTR_ENTITY,
    ATTR_SERVICE,
    ATTR_TEXT_NOTIFY,
    ATTR_TEXT,
    ATTR_TEXT_TTS,
    ATTR_TITLE,
    ATTR_TTS_OPTIONS,
    COMPANION_STREAM_DEFAULT,
    CONF_COMPANION_TTS_MEDIA_STREAM,
    CONF_COMPANION_TTS_OUTPUTS,
    CONF_COMPANION_TTS_WPM,
    CONF_NOTIFY_OUTPUTS,
    CONF_NOTIFY_POLICIES,
    CONF_NOTIFY_PROFILES,
    CONF_TTS_PLAYER_POLICIES,
    CONF_OUTPUT_AVAILABILITY_TIMEOUT,
    CONF_SNAPCAST_OUTPUTS,
    CONF_TTS_ENGINES,
    CONF_TTS_MIN_LEVEL,
    CONF_TTS_ROOM_PLAYERS,
    CONF_PERSON_PROFILES,
    CONF_PERSON_GROUP_LANGUAGE,
    CONF_PERSON_GROUP_VOICE,
    CONF_PERSON_GROUP_TRANSLATE,
    CONF_PERSON_GROUP_AGENT,
    CONF_PERSON_GROUP_TTS_ENGINE,
    CONF_PERSON_GROUP_REWRITE,
    CONF_PERSON_GROUP_ADDRESSEE,
    CONF_PERSON_GROUP_GREETING,
    DEFAULT_COMPANION_TTS_WPM,
    DEFAULT_OCCUPIED_ONLY,
    DEFAULT_OUTPUT_AVAILABILITY_TIMEOUT,
    DEFAULT_TTS_MIN_LEVEL,
    DOMAIN,
    LEGACY_CONF_ALLOWED_NOTIFY_ENTITIES,
    LEGACY_CONF_ALLOWED_NOTIFY_SERVICES,
    LEGACY_CONF_ALLOWED_TTS,
    LEGACY_CONF_DEFAULT_NOTIFY_ENTITIES,
    LEGACY_CONF_DEFAULT_NOTIFY_SERVICES,
    LEGACY_CONF_DEFAULT_TTS,
    LEGACY_CONF_SNAPCAST_CLIENTS,
    LEGACY_CONF_SNAPCAST_ENABLED,
    LEVEL_INFO,
    LEVELS,
    NOTIFY_SERVICE_ANNOUNCEMENT_HUB,
    PLATFORMS,
    SERVICE_CANCEL,
    SERVICE_CLEAR_QUEUE,
    SERVICE_LIST_QUEUE,
    SERVICE_QUEUE_STATUS,
    SERVICE_REORDER_QUEUE,
    SERVICE_LIST_PROVIDERS,
    SERVICE_LIST_PERSON_TARGETS,
    SERVICE_SEND,
    VERSION,
    TARGET_ENTITY_PREFIX,
    TARGET_SERVICE_PREFIX,
)
from .dashboard_resource import async_ensure_card_resource
from .manager import AnnouncementManager
from .message_text import resolve_channel_texts
from .outputs import area_name, tts_engine_options, entity_integration
from .provider_catalog import build_provider_catalog
from .person_catalog import owned_person_catalog, resolve_owned_person_outputs, without_room_when_owned
from .person_delivery import personalized_text, person_is_enabled, allowed_person_ai
from .person_targeting import (
    PersonTargetError, resolve_person_rooms, resolve_person_ids,
    selected_person_destinations, PERSON_DESTINATIONS,
)


_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _person_owned_metadata(hass: HomeAssistant, profiles: dict[str, Any]) -> dict[str, dict[str, dict[str, str]]]:
    """Read enabled HA registry objects for outputs assigned to each Hub person.

    The profile mappings, never HA-wide integration membership, define ownership.
    """
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    records: dict[str, dict[str, dict[str, str]]] = {}
    for person_id, profile in profiles.items():
        if not isinstance(profile, dict) or not profile.get("enabled", True):
            continue
        slots = profile.get("destinations") or {}
        if not isinstance(slots, dict):
            continue
        owned: dict[str, dict[str, str]] = {}
        for slot, references in slots.items():
            if slot not in ("mobile", "watch", "tablet", "other") or not isinstance(references, (list, tuple)):
                continue
            for entity_id in references:
                if not isinstance(entity_id, str) or not entity_id.startswith(("notify.", "media_player.")):
                    continue
                entry = entities.async_get(entity_id)
                if entry is None or entry.disabled_by is not None:
                    continue
                device_id = str(getattr(entry, "device_id", "") or "")
                device = devices.async_get(device_id) if device_id else None
                integration = entity_integration(hass, entity_id) or getattr(entry, "platform", None) or ""
                owned[entity_id] = {
                    "integration": str(integration),
                    "device": device_id,
                    "device_label": str(
                        (getattr(device, "name_by_user", None) or getattr(device, "name", None))
                        or getattr(hass.states.get(entity_id), "name", None)
                        or device_id
                    ),
                }
        records[person_id] = owned
    return records


def _notify_action_description() -> dict[str, Any]:
    """Build the notify.announcement_hub action description."""
    root = Path(__file__).parent
    services = load_yaml_dict(str(root / "services.yaml"))
    strings = json.loads((root / "strings.json").read_text(encoding="utf-8"))

    send_schema = dict(services.get(SERVICE_SEND, {}) or {})
    send_strings = dict(strings.get("services", {}).get(SERVICE_SEND, {}) or {})
    translated_fields = dict(send_strings.get("fields", {}) or {})

    flat_fields: dict[str, Any] = {}
    for value in dict(send_schema.get("fields", {}) or {}).values():
        if not isinstance(value, dict):
            continue
        nested = value.get("fields")
        if isinstance(nested, dict):
            for field_name, field_schema in nested.items():
                merged = dict(translated_fields.get(field_name, {}) or {})
                if isinstance(field_schema, dict):
                    merged.update(field_schema)
                flat_fields[field_name] = merged

    return {
        "name": "Announcement Hub",
        "description": (
            "Queues a spoken and/or visual Announcement Hub message with "
            "optional room and output selection."
        ),
        "fields": flat_fields,
    }


def _validate_send_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Require primary text or a backwards-compatible non-empty channel text."""
    text_tts, text_notify = resolve_channel_texts(
        data.get(ATTR_TEXT),
        data.get(ATTR_TEXT_TTS),
        data.get(ATTR_TEXT_NOTIFY),
    )
    if not text_tts and not text_notify:
        raise probatio.Invalid(
            "text is required unless an existing text_tts or text_notify "
            "channel value is provided"
        )
    return data


SEND_SCHEMA = probatio.All(
    probatio.Schema(
        {
            # The action editor marks text as required for new calls. Keep
            # the API schema optional so existing channel-only automations
            # do not break when upgrading the integration.
            probatio.Optional(ATTR_TEXT): cv.string,
            probatio.Optional(ATTR_TEXT_TTS): cv.string,
            probatio.Optional(ATTR_TEXT_NOTIFY): cv.string,
            # Hidden compatibility for existing output-target automations.
            probatio.Optional(ATTR_OUTPUT): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_AREA): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_MANUAL_TARGETS, default=False): bool,
            probatio.Optional(ATTR_TARGET_PERSON): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_PERSON_DESTINATION, default=["room"]): probatio.All(
                probatio.EnsureList(), [probatio.In(PERSON_DESTINATIONS)]
            ),
            # Strictly profile-owned targets; never interpreted as global integration/device routes.
            probatio.Optional(ATTR_PERSON_INTEGRATION): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_PERSON_DEVICE): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_PERSON_DESTINATION_FALLBACK, default=False): bool,
            probatio.Optional(ATTR_PERSON_TRANSLATE): bool,
            probatio.Optional(ATTR_PERSON_GREETING): bool,
            probatio.Optional(ATTR_PRE_ANNOUNCE_SOUND): bool,
            probatio.Optional(ATTR_TTS_ENGINE): cv.string,
            probatio.Optional(ATTR_INTEGRATION): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_DEVICE): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_ENTITY): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_SERVICE): probatio.All(
                probatio.EnsureList(), [cv.string]
            ),
            probatio.Optional(ATTR_LEVEL, default=LEVEL_INFO): probatio.In(
                LEVELS
            ),
            probatio.Optional(ATTR_TITLE): cv.string,
            probatio.Optional(ATTR_NOTIFY_DATA): dict,
            probatio.Optional(ATTR_CLICK_ACTION): cv.string,
            probatio.Optional(ATTR_LANGUAGE): cv.string,
            probatio.Optional(ATTR_TTS_OPTIONS): dict,
            probatio.Optional(ATTR_COMPANION_TTS, default=False): bool,
            probatio.Optional(ATTR_OCCUPIED_ONLY, default=DEFAULT_OCCUPIED_ONLY): bool,
            probatio.Optional(ATTR_USE_AI): bool,
            probatio.Optional(ATTR_AI_AGENT): cv.string,
            probatio.Optional(ATTR_AI_MODE, default="rewrite"): probatio.In(
                ("rewrite", "generate")
            ),
        }
    ),
    _validate_send_payload,
)

CLEAR_QUEUE_SCHEMA = probatio.Schema(
    {probatio.Optional(ATTR_INCLUDE_CURRENT, default=False): bool}
)
CANCEL_SCHEMA = probatio.Schema({probatio.Required(ATTR_JOB_ID): cv.string})
REORDER_QUEUE_SCHEMA = probatio.Schema({
    probatio.Required(ATTR_JOB_ID): cv.string,
    probatio.Required("direction"): probatio.In(("up", "down")),
    probatio.Optional("neighbor_job_id"): cv.string,
})


def _get_manager(hass: HomeAssistant) -> AnnouncementManager:
    manager = hass.data.get(DOMAIN, {}).get("manager")
    if not isinstance(manager, AnnouncementManager) or not manager.running:
        raise ServiceValidationError(
            "Announcement Hub is not configured or is not loaded"
        )
    return manager


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def _strings(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if not isinstance(value, (list, tuple, set)):
        return []
    return [str(item) for item in value if str(item).strip()]


def _entity_refs(values: Any) -> list[str]:
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple, set)):
        return []
    result: list[str] = []
    for value in values:
        entity_id = str(value).strip()
        if not entity_id:
            continue
        result.append(
            entity_id
            if entity_id.startswith(TARGET_ENTITY_PREFIX)
            else f"{TARGET_ENTITY_PREFIX}{entity_id}"
        )
    return _unique(result)


def _service_refs(values: Any) -> list[str]:
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple, set)):
        return []
    result: list[str] = []
    for value in values:
        service = str(value).strip()
        if not service:
            continue
        result.append(
            service
            if service.startswith(TARGET_SERVICE_PREFIX)
            else f"{TARGET_SERVICE_PREFIX}{service}"
        )
    return _unique(result)


def _migrate_v1_settings(settings: dict[str, Any]) -> dict[str, Any]:
    """Convert the former allowed/default layout to output selections."""
    migrated = dict(settings)

    # All previously permitted outputs remain selected. The new model deliberately
    # has no second default subset: an omitted output uses every selected output.
    tts_entities = _unique(
        [
            *_strings(settings.get(LEGACY_CONF_ALLOWED_TTS)),
            *_strings(settings.get(LEGACY_CONF_DEFAULT_TTS)),
        ]
    )
    notify_entities = _unique(
        [
            *_strings(settings.get(LEGACY_CONF_ALLOWED_NOTIFY_ENTITIES)),
            *_strings(settings.get(LEGACY_CONF_DEFAULT_NOTIFY_ENTITIES)),
        ]
    )
    notify_services = _unique(
        [
            *_strings(settings.get(LEGACY_CONF_ALLOWED_NOTIFY_SERVICES)),
            *_strings(settings.get(LEGACY_CONF_DEFAULT_NOTIFY_SERVICES)),
        ]
    )
    snapcast_entities: list[str] = []
    if settings.get(LEGACY_CONF_SNAPCAST_ENABLED, False):
        snapcast_entities = _strings(
            settings.get(LEGACY_CONF_SNAPCAST_CLIENTS)
        )

    migrated[CONF_TTS_ENGINES] = _entity_refs(tts_entities)[:1]
    migrated[CONF_NOTIFY_OUTPUTS] = [
        *_entity_refs(notify_entities),
        *_service_refs(notify_services),
    ]
    migrated[CONF_SNAPCAST_OUTPUTS] = _entity_refs(snapcast_entities)
    migrated.setdefault(CONF_COMPANION_TTS_OUTPUTS, [])
    migrated.setdefault(CONF_TTS_ROOM_PLAYERS, [])
    migrated.setdefault(CONF_NOTIFY_POLICIES, {})
    migrated.setdefault(CONF_NOTIFY_PROFILES, {})
    migrated.setdefault(CONF_TTS_PLAYER_POLICIES, {})
    migrated.setdefault(CONF_TTS_MIN_LEVEL, DEFAULT_TTS_MIN_LEVEL)
    migrated.setdefault(
        CONF_OUTPUT_AVAILABILITY_TIMEOUT,
        DEFAULT_OUTPUT_AVAILABILITY_TIMEOUT,
    )
    migrated.setdefault(
        CONF_COMPANION_TTS_MEDIA_STREAM, COMPANION_STREAM_DEFAULT
    )
    migrated.setdefault(CONF_COMPANION_TTS_WPM, DEFAULT_COMPANION_TTS_WPM)

    for key in (
        LEGACY_CONF_ALLOWED_TTS,
        LEGACY_CONF_DEFAULT_TTS,
        LEGACY_CONF_ALLOWED_NOTIFY_ENTITIES,
        LEGACY_CONF_DEFAULT_NOTIFY_ENTITIES,
        LEGACY_CONF_ALLOWED_NOTIFY_SERVICES,
        LEGACY_CONF_DEFAULT_NOTIFY_SERVICES,
        LEGACY_CONF_SNAPCAST_ENABLED,
        LEGACY_CONF_SNAPCAST_CLIENTS,
    ):
        migrated.pop(key, None)

    return migrated


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Register integration-level actions."""
    hass.data.setdefault(DOMAIN, {})

    # Serve the packaged Lovelace card without external CDNs, Node/npm, or
    # copying JS to /config/www. Dashboard owners register one module URL.
    # Home Assistant's async static-path API performs file checks off-loop.
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/announcement_hub",
                str(Path(__file__).parent / "frontend"),
                False,
            )
        ]
    )

    async def async_send(call: ServiceCall) -> ServiceResponse:
        manager = _get_manager(hass)
        params = dict(
            text=call.data.get(ATTR_TEXT),
            text_tts=call.data.get(ATTR_TEXT_TTS),
            text_notify=call.data.get(ATTR_TEXT_NOTIFY),
            outputs=call.data.get(ATTR_OUTPUT),
            requested_services=None,
            areas=call.data.get(ATTR_AREA),
            integrations=call.data.get(ATTR_INTEGRATION),
            devices=call.data.get(ATTR_DEVICE),
            entities=call.data.get(ATTR_ENTITY),
            channels=call.data.get(ATTR_SERVICE),
            level=call.data[ATTR_LEVEL],
            title=call.data.get(ATTR_TITLE),
            notify_data=call.data.get(ATTR_NOTIFY_DATA),
            click_action=call.data.get(ATTR_CLICK_ACTION),
            language=call.data.get(ATTR_LANGUAGE),
            tts_options=call.data.get(ATTR_TTS_OPTIONS),
            companion_tts=call.data[ATTR_COMPANION_TTS],
            occupied_only=call.data[ATTR_OCCUPIED_ONLY],
            use_ai=call.data.get(ATTR_USE_AI),
            ai_agent=call.data.get(ATTR_AI_AGENT),
            ai_mode=call.data[ATTR_AI_MODE],
            tts_engine=call.data.get(ATTR_TTS_ENGINE),
            pre_announce_sound=call.data.get(ATTR_PRE_ANNOUNCE_SOUND),
            manual_targets=call.data[ATTR_MANUAL_TARGETS],
        )

        people = call.data.get(ATTR_TARGET_PERSON)
        destinations = tuple(dict.fromkeys(call.data[ATTR_PERSON_DESTINATION]))
        person_fallback = call.data.get(ATTR_PERSON_DESTINATION_FALLBACK, False)
        wanted_person_integrations = tuple(dict.fromkeys(
            value.strip() for value in call.data.get(ATTR_PERSON_INTEGRATION, ())
            if value.strip()
        ))
        wanted_person_devices = tuple(dict.fromkeys(
            value.strip() for value in call.data.get(ATTR_PERSON_DEVICE, ())
            if value.strip()
        ))
        # Explicitly owned targets replace Room even when the schema supplies
        # its default ["room"]. This avoids requiring current location and
        # prevents nearby room outputs from receiving an exact person send.
        destinations = without_room_when_owned(
            destinations, integrations=wanted_person_integrations,
            devices=wanted_person_devices,
        )
        if people is None:
            if (destinations != ("room",) or person_fallback or ATTR_PERSON_TRANSLATE in call.data
                    or wanted_person_integrations or wanted_person_devices):
                raise ServiceValidationError(
                    "person_destination and person_translate require target_person"
                )
            job = await manager.async_enqueue(**params)
        else:
            if (call.data.get(ATTR_MANUAL_TARGETS) or any(
                call.data.get(key) is not None for key in (
                    ATTR_AREA, ATTR_OUTPUT, ATTR_INTEGRATION, ATTR_DEVICE, ATTR_ENTITY,
                )
            )):
                raise ServiceValidationError(
                    "target_person cannot be combined with area, output, "
                    "integration, device or entity"
                )
            if person_fallback and ("room" in destinations or wanted_person_integrations
                                    or wanted_person_devices or len(destinations) < 2):
                raise ServiceValidationError(
                    "Personal fallback requires at least two named device types (mobile, watch, tablet, other), not room or exact selectors"
                )
            profiles = manager.settings.get(CONF_PERSON_PROFILES, {})
            if not isinstance(profiles, dict):
                profiles = {}
            try:
                people_ids = resolve_person_ids(hass, people)
                if not destinations and not wanted_person_integrations and not wanted_person_devices:
                    raise PersonTargetError("Choose at least one person destination")
                owned_metadata = _person_owned_metadata(hass, profiles)
                matched_owned: set[str] = set()
                # Validate *all* requested named destinations before queueing
                # any job. Never infer a watch from its name or broadcast to an
                # entire mobile_app integration when a slot is missing.
                assigned: dict[str, dict[str, tuple[str, ...]]] = {}
                registry = er.async_get(hass)
                for person_id in people_ids:
                    profile = profiles.get(person_id, {})
                    profile = profile if isinstance(profile, dict) else {}
                    if not person_is_enabled(profile):
                        raise PersonTargetError(f"Announcements disabled for {person_id}")
                    slots = selected_person_destinations(profile, destinations) if destinations else {}
                    owned_slots = resolve_owned_person_outputs(
                        profile, owned_metadata.get(person_id, {}),
                        integrations=wanted_person_integrations,
                        devices=wanted_person_devices,
                    )
                    matched_owned.update(
                        slot for slot, entity_ids in owned_slots.items() if entity_ids
                    )
                    slots.update(owned_slots)
                    for slot, entity_ids in slots.items():
                        if slot == "room":
                            continue
                        for entity_id in entity_ids:
                            entry = registry.async_get(entity_id)
                            if entry is None or entry.disabled_by is not None:
                                raise PersonTargetError(
                                    f"Assigned {slot} output {entity_id} for "
                                    f"{person_id} is missing or disabled"
                                )
                    assigned[person_id] = slots
                requested_owned = {
                    *(f"integration:{value}" for value in wanted_person_integrations),
                    *(f"device:{value}" for value in wanted_person_devices),
                }
                if requested_owned - matched_owned:
                    raise PersonTargetError(
                        "Requested integration/device is not assigned to the selected person profiles: "
                        + ", ".join(sorted(requested_owned - matched_owned))
                    )
                rooms: dict[str, list[str]] = {}
                if "room" in destinations:
                    locations = resolve_person_rooms(hass, people_ids, profiles)
                    for person_id, raw_room in locations:
                        area_id = manager._resolve_area_ids((raw_room,))[0]
                        rooms.setdefault(area_id, []).append(person_id)
            except PersonTargetError as error:
                raise ServiceValidationError(str(error)) from error

            # Every distinct room gets one group/individual speech job.
            # Mapped personal endpoints get one *separate* exact-target job
            # per person, regardless of current room or home/away state.
            group_token = uuid4().hex
            requested_translate = call.data.get(ATTR_PERSON_TRANSLATE)
            created = []

            def personal_options(recipients: list[str], group: bool = False) -> dict[str, Any]:
                local = dict(params)
                local["outputs"] = None
                local["areas"] = None
                local["integrations"] = None
                local["devices"] = None
                local["entities"] = None
                local["_person_targeted"] = True
                local["_group_token"] = group_token
                local["manual_targets"] = True
                if group:
                    lang = manager.settings.get(CONF_PERSON_GROUP_LANGUAGE)
                    voice = manager.settings.get(CONF_PERSON_GROUP_VOICE)
                    do_translate = manager.settings.get(CONF_PERSON_GROUP_TRANSLATE, False)
                    agent = manager.settings.get(CONF_PERSON_GROUP_AGENT)
                    engine = manager.settings.get(CONF_PERSON_GROUP_TTS_ENGINE)
                    rewrite = manager.settings.get(CONF_PERSON_GROUP_REWRITE, False)
                    greeting = manager.settings.get(CONF_PERSON_GROUP_GREETING, False)
                    address = manager.settings.get(CONF_PERSON_GROUP_ADDRESSEE) or "Everyone"
                else:
                    profile = profiles.get(recipients[0], {}) or {}
                    lang = profile.get("language")
                    voice = profile.get("voice")
                    do_translate = profile.get("translate", False)
                    agent = profile.get("ai_agent")
                    engine = profile.get("tts_engine")
                    rewrite = profile.get("rewrite", False)
                    greeting = profile.get("greeting", False)
                    address = profile.get("address") or (
                        getattr(hass.states.get(recipients[0]), "name", None)
                        or recipients[0].split(".", 1)[-1]
                    )
                local["_person_ids"] = tuple(recipients)
                local["_presence_sensors"] = ()
                if not call.data.get(ATTR_AI_AGENT) and agent:
                    local["ai_agent"] = str(agent)
                if not call.data.get(ATTR_TTS_ENGINE) and engine:
                    local["tts_engine"] = str(engine)
                if not call.data.get(ATTR_LANGUAGE) and lang:
                    local["language"] = str(lang)
                options = dict(call.data.get(ATTR_TTS_OPTIONS) or {})
                if voice:
                    options.setdefault("voice", str(voice))
                local["tts_options"] = options
                if requested_translate is not None:
                    do_translate = requested_translate
                enabled, ai_preference = allowed_person_ai(
                    requested_enabled=call.data.get(ATTR_USE_AI),
                    configured_rewrite=bool(rewrite),
                    should_translate=bool(do_translate),
                )
                if call.data.get(ATTR_USE_AI) is None:
                    if enabled is not None:
                        local["use_ai"] = enabled
                    if ai_preference == "translate" and call.data[ATTR_AI_MODE] == "rewrite":
                        local["ai_mode"] = "translate"
                if bool(call.data.get(ATTR_PERSON_GREETING, greeting)):
                    for key in ("text", "text_tts", "text_notify"):
                        if local.get(key):
                            local[key] = personalized_text(local[key], str(address), prepend=True)
                    if local.get("title"):
                        local["title"] = personalized_text(local["title"], str(address))
                else:
                    for key in ("text", "text_tts", "text_notify", "title"):
                        if local.get(key):
                            local[key] = personalized_text(local[key], str(address))
                if do_translate:
                    chosen_language = local.get("language") or manager.settings.get("tts_language")
                    if not chosen_language:
                        raise ServiceValidationError(
                            "Person translation requires a person/group or global TTS language"
                        )
                    if not re.fullmatch(
                        r"[A-Za-z]{2,24}(?:[-_][A-Za-z0-9]{2,12}){0,3}",
                        str(chosen_language),
                    ):
                        raise ServiceValidationError(
                            "Person translation language must be a language name "
                            "or code such as el, de-DE, or Greek"
                        )
                    local["translate_to"] = str(chosen_language)
                return local

            try:
                for area_id, recipients in rooms.items():
                    local = personal_options(recipients, group=len(recipients) > 1)
                    local["areas"] = (area_id,)
                    local["_presence_sensors"] = tuple(
                        str(profiles.get(person_id, {}).get("presence_sensor") or "")
                        for person_id in recipients
                        if profiles.get(person_id, {}).get("verify_presence")
                    )
                    if any(not sensor for sensor in local["_presence_sensors"]):
                        raise ServiceValidationError(
                            "Presence verification requires a configured binary sensor"
                        )
                    created.append(await manager.async_enqueue(**local))
                for person_id in people_ids:
                    refs = tuple(dict.fromkeys(
                        entity_id
                        for slot, values in assigned[person_id].items()
                        if slot != "room"
                        for entity_id in values
                    ))
                    if not refs:
                        continue
                    local = personal_options([person_id])
                    local["entities"] = refs
                    local["_person_destination_bindings"] = {
                        slot: values for slot, values in assigned[person_id].items()
                        if slot != "room" and values
                    }
                    local["_person_destination_fallback"] = person_fallback
                    created.append(await manager.async_enqueue(**local))
            except BaseException:
                for pending_job in created:
                    await manager.async_cancel(pending_job.job_id)
                raise
            if not created:
                raise ServiceValidationError(
                    "No person destinations are available for the announcement"
                )
            job = created[0]
            job.related_job_ids = tuple(item.job_id for item in created[1:])
            manager._schedule_save()
            manager._notify_update()

        pending = manager.pending_jobs()
        position = next(
            (
                index
                for index, queued in enumerate(pending, start=1)
                if queued.job_id == job.job_id
            ),
            0,
        )
        response: ServiceResponse = {
            "accepted": True,
            "job_id": job.job_id,
            "status": job.status,
            "queue_position": position,
            "queue_size": manager.queue_size,
            "outputs": [area_name(hass, area_id) for area_id in job.outputs],
            "tts_engines": list(job.tts_engines),
            "notify_outputs": list(job.notify_outputs),
            "room_tts_players": list(job.room_tts_players),
            "snapcast_clients": list(job.snapcast_clients),
            "companion_tts_entries": list(job.companion_tts_entries),
            "tts_suppressed_by_level": job.tts_suppressed_by_level,
            "strict_targets": job.strict_targets,
            "related_job_ids": list(job.related_job_ids),
            "channel_services": list(job.channel_services),
            "routing_mode": job.routing_mode,
            "routing_stage": job.routing_stage,
            "preferred_areas": [area_name(hass, a) for a in job.preferred_areas],
            "ai": job.public_dict()["ai"],
        }
        return response if call.return_response else None

    async def async_clear_queue(call: ServiceCall) -> ServiceResponse:
        manager = _get_manager(hass)
        # Capture active state before cancellation; it may finish during
        # media_stop, but the response must still report what was requested.
        active_before = len(manager.status_dict()["active"])
        include_current = call.data[ATTR_INCLUDE_CURRENT]
        removed = await manager.async_clear_queue(include_current=include_current)
        response: ServiceResponse = {
            "cleared": removed,
            "active_cancel_requested": active_before if include_current else 0,
            "current_cancel_requested": bool(include_current and active_before),
            "queue_size": manager.queue_size,
        }
        return response if call.return_response else None

    async def async_cancel(call: ServiceCall) -> ServiceResponse:
        manager = _get_manager(hass)
        status = await manager.async_cancel(call.data[ATTR_JOB_ID])
        response: ServiceResponse = {
            "job_id": call.data[ATTR_JOB_ID],
            "status": status,
            "queue_size": manager.queue_size,
        }
        return response if call.return_response else None

    async def async_list_queue(call: ServiceCall) -> ServiceResponse:
        # Full messages are available only on this authenticated action,
        # NEVER in queue sensor attributes, logs or the public event bus.
        response: ServiceResponse = _get_manager(hass).queue_view()
        return response if call.return_response else None

    async def async_queue_status(call: ServiceCall) -> ServiceResponse:
        """Small, message-free source of truth for a renamed/disabled sensor."""
        manager = _get_manager(hass)
        registry = er.async_get(hass)
        queue_entity_id = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{manager.entry.entry_id}_queue"
        )
        response: ServiceResponse = {
            "queue_size": manager.queue_size,
            "active_count": len(manager._active_jobs),
            "queue_entity_id": queue_entity_id,
        }
        return response if call.return_response else None

    async def async_reorder_queue(call: ServiceCall) -> ServiceResponse:
        manager = _get_manager(hass)
        response: ServiceResponse = await manager.async_reorder_queue(
            call.data[ATTR_JOB_ID],
            call.data["direction"],
            neighbor_job_id=call.data.get("neighbor_job_id"),
        )
        return response if call.return_response else None

    async def async_list_person_targets(call: ServiceCall) -> ServiceResponse:
        """Discover only devices/integrations assigned in configured person profiles."""
        manager = _get_manager(hass)
        profiles = manager.settings.get(CONF_PERSON_PROFILES, {}) or {}
        profiles = profiles if isinstance(profiles, dict) else {}
        response: ServiceResponse = {
            "people": owned_person_catalog(profiles, _person_owned_metadata(hass, profiles)),
        }
        return response if call.return_response else None

    async def async_list_providers(call: ServiceCall) -> ServiceResponse:
        """List installed provider identities without exposing any credentials."""
        _get_manager(hass)
        try:
            registered_agents = get_agent_manager(hass).async_get_agent_info()
        except (AttributeError, KeyError, RuntimeError) as err:
            _LOGGER.debug("Conversation agent inventory temporarily unavailable: %s", err)
            registered_agents = ()
        try:
            tts_options = tts_engine_options(hass)
        except (AttributeError, KeyError, RuntimeError) as err:
            _LOGGER.debug("TTS provider inventory temporarily unavailable: %s", err)
            tts_options = ()
        response: ServiceResponse = build_provider_catalog(
            hass.states.async_all("conversation"),
            hass.states.async_all("ai_task"),
            registered_agents,
            tts_options,
        )
        return response if call.return_response else None

    if hass.services.has_service(
        NOTIFY_DOMAIN, NOTIFY_SERVICE_ANNOUNCEMENT_HUB
    ):
        _LOGGER.error(
            "Cannot register notify.%s because that action already exists",
            NOTIFY_SERVICE_ANNOUNCEMENT_HUB,
        )
        return False

    hass.services.async_register(
        NOTIFY_DOMAIN,
        NOTIFY_SERVICE_ANNOUNCEMENT_HUB,
        async_send,
        schema=SEND_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    description = await hass.async_add_executor_job(
        _notify_action_description
    )
    async_set_service_schema(
        hass,
        NOTIFY_DOMAIN,
        NOTIFY_SERVICE_ANNOUNCEMENT_HUB,
        description,
    )

    # Backward-compatible alias for automations created before v0.9.11.
    if not hass.services.has_service(DOMAIN, SERVICE_SEND):
        hass.services.async_register(
            DOMAIN,
            SERVICE_SEND,
            async_send,
            schema=SEND_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_CLEAR_QUEUE):
        hass.services.async_register(
            DOMAIN,
            SERVICE_CLEAR_QUEUE,
            async_clear_queue,
            schema=CLEAR_QUEUE_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_CANCEL):
        hass.services.async_register(
            DOMAIN,
            SERVICE_CANCEL,
            async_cancel,
            schema=CANCEL_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_LIST_QUEUE):
        hass.services.async_register(
            DOMAIN,
            SERVICE_LIST_QUEUE,
            async_list_queue,
            schema=probatio.Schema({}),
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_QUEUE_STATUS):
        hass.services.async_register(
            DOMAIN,
            SERVICE_QUEUE_STATUS,
            async_queue_status,
            schema=probatio.Schema({}),
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_REORDER_QUEUE):
        hass.services.async_register(
            DOMAIN,
            SERVICE_REORDER_QUEUE,
            async_reorder_queue,
            schema=REORDER_QUEUE_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_LIST_PERSON_TARGETS):
        hass.services.async_register(
            DOMAIN,
            SERVICE_LIST_PERSON_TARGETS,
            async_list_person_targets,
            schema=probatio.Schema({}),
            supports_response=SupportsResponse.OPTIONAL,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_LIST_PROVIDERS):
        hass.services.async_register(
            DOMAIN,
            SERVICE_LIST_PROVIDERS,
            async_list_providers,
            schema=probatio.Schema({}),
            supports_response=SupportsResponse.OPTIONAL,
        )

    return True


async def async_migrate_entry(
    hass: HomeAssistant, entry: ConfigEntry
) -> bool:
    """Migrate legacy provider settings and add v0.3 visual profiles."""
    if entry.version > 3:
        return False
    if entry.version < 3:
        effective = {**entry.data, **entry.options}
        migrated = (
            _migrate_v1_settings(effective)
            if entry.version < 2
            else dict(effective)
        )
        migrated.setdefault(CONF_NOTIFY_POLICIES, {})
        migrated.setdefault(CONF_NOTIFY_PROFILES, {})
        migrated.setdefault(CONF_TTS_PLAYER_POLICIES, {})
        hass.config_entries.async_update_entry(
            entry,
            data=migrated,
            options={},
            version=3,
        )
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry
) -> bool:
    """Set up Announcement Hub from a config entry."""
    manager = AnnouncementManager(hass, entry)
    entry.runtime_data = manager
    hass.data.setdefault(DOMAIN, {})["manager"] = manager

    try:
        await manager.async_start()

        # Run graceful queue shutdown before Home Assistant cancels background
        # tasks. The returned remover is tied to config-entry unload so a normal
        # reload does not leave a stale global shutdown job behind.
        entry.async_on_unload(
            hass.async_add_shutdown_job(
                HassJob(manager.async_stop, f"{DOMAIN} shutdown")
            )
        )

        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

        async def _register_dashboard_card(started_hass: HomeAssistant) -> None:
            await async_ensure_card_resource(started_hass, VERSION)

        # Lovelace may not be loaded during integration setup. Schedule once
        # after startup; also works for integrations installed while HA runs.
        entry.async_on_unload(async_at_started(hass, _register_dashboard_card))
    except BaseException:
        await manager.async_stop()
        if hass.data.get(DOMAIN, {}).get("manager") is manager:
            hass.data[DOMAIN].pop("manager", None)
        raise

    async def async_options_updated(
        hass: HomeAssistant, updated_entry: ConfigEntry
    ) -> None:
        await manager.async_update_config()

    entry.async_on_unload(entry.add_update_listener(async_options_updated))
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: ConfigEntry
) -> bool:
    """Unload Announcement Hub."""
    manager: AnnouncementManager = entry.runtime_data
    unload_ok = await hass.config_entries.async_unload_platforms(
        entry, PLATFORMS
    )
    if not unload_ok:
        return False
    await manager.async_stop()
    if hass.data.get(DOMAIN, {}).get("manager") is manager:
        hass.data[DOMAIN].pop("manager", None)
    return True
