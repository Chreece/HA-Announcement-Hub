"""Constants for Announcement Hub."""

from __future__ import annotations

from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "announcement_hub"
NAME: Final = "Announcement Hub"
VERSION: Final = "0.10.0b46"
PLATFORMS: Final = [Platform.SENSOR, Platform.SWITCH]

SERVICE_SEND: Final = "send"
NOTIFY_SERVICE_ANNOUNCEMENT_HUB: Final = "announcement_hub"
SERVICE_CLEAR_QUEUE: Final = "clear_queue"
SERVICE_CANCEL: Final = "cancel"
SERVICE_LIST_QUEUE: Final = "list_queue"
SERVICE_QUEUE_STATUS: Final = "queue_status"
SERVICE_REORDER_QUEUE: Final = "reorder_queue"
SERVICE_LIST_PROVIDERS: Final = "list_providers"
SERVICE_LIST_PERSON_TARGETS: Final = "list_person_targets"

ATTR_TEXT: Final = "text"
ATTR_TEXT_TTS: Final = "text_tts"
ATTR_TEXT_NOTIFY: Final = "text_notify"
ATTR_OUTPUT: Final = "output"  # Hidden legacy alias; use area for new actions.
ATTR_AREA: Final = "area"
ATTR_TARGET_PERSON: Final = "target_person"
ATTR_PERSON_DESTINATION: Final = "person_destination"
ATTR_PERSON_DESTINATION_FALLBACK: Final = "person_destination_fallback"
ATTR_PERSON_INTEGRATION: Final = "person_integration"
ATTR_PERSON_DEVICE: Final = "person_device"
ATTR_PERSON_TRANSLATE: Final = "person_translate"
ATTR_PERSON_GREETING: Final = "person_greeting"
ATTR_PRE_ANNOUNCE_SOUND: Final = "pre_announce_sound"
ATTR_TTS_ENGINE: Final = "tts_engine"
ATTR_MANUAL_TARGETS: Final = "manual_targets"
ATTR_INTEGRATION: Final = "integration"
ATTR_DEVICE: Final = "device"
ATTR_ENTITY: Final = "entity"
ATTR_SERVICE: Final = "service"  # Delivery channel only.
ATTR_LEVEL: Final = "level"
ATTR_TITLE: Final = "title"
ATTR_NOTIFY_DATA: Final = "notify_data"
ATTR_CLICK_ACTION: Final = "click_action"
ATTR_LANGUAGE: Final = "language"
ATTR_TTS_OPTIONS: Final = "tts_options"
ATTR_COMPANION_TTS: Final = "companion_tts"
ATTR_OCCUPIED_ONLY: Final = "occupied_only"
ATTR_USE_AI: Final = "use_ai"
ATTR_AI_AGENT: Final = "ai_agent"
ATTR_AI_MODE: Final = "ai_mode"
ATTR_JOB_ID: Final = "job_id"
ATTR_INCLUDE_CURRENT: Final = "include_current"

LEVEL_CRITICAL: Final = "critical"
LEVEL_ERROR: Final = "error"
LEVEL_WARNING: Final = "warning"
LEVEL_INFO: Final = "info"
LEVEL_SUCCESS: Final = "success"
LEVEL_DEBUG: Final = "debug"
LEVELS: Final = (
    LEVEL_CRITICAL,
    LEVEL_ERROR,
    LEVEL_WARNING,
    LEVEL_INFO,
    LEVEL_SUCCESS,
    LEVEL_DEBUG,
)
LEVEL_PRIORITY: Final = {
    LEVEL_DEBUG: 0,
    LEVEL_INFO: 1,
    LEVEL_SUCCESS: 1,
    LEVEL_WARNING: 2,
    LEVEL_ERROR: 3,
    LEVEL_CRITICAL: 4,
}
TTS_LEVEL_NEVER: Final = "never"
TTS_MIN_LEVELS: Final = (
    LEVEL_DEBUG,
    LEVEL_INFO,
    LEVEL_WARNING,
    LEVEL_ERROR,
    LEVEL_CRITICAL,
    TTS_LEVEL_NEVER,
)

PROVIDER_TTS_ALIAS: Final = "tts"
PROVIDER_NOTIFY_ALIAS: Final = "notify"
PROVIDER_SNAPCAST_ALIAS: Final = "snapcast"
PROVIDER_COMPANION_TTS_ALIAS: Final = "companion_tts"
PROVIDER_ALL_ALIAS: Final = "all"
TARGET_INTEGRATION_PREFIX: Final = "integration:"
TARGET_ENTRY_PREFIX: Final = "entry:"
TARGET_ENTITY_PREFIX: Final = "entity:"
TARGET_SERVICE_PREFIX: Final = "service:"

# Output-centric configuration. Every selected item is an output; there is no
# allowed/default split. Integration and config-entry selectors are expanded to
# concrete entities/services when a job is queued so the room binding is frozen.
CONF_NOTIFY_OUTPUTS: Final = "notify_outputs"
CONF_SNAPCAST_OUTPUTS: Final = "snapcast_outputs"
CONF_COMPANION_TTS_OUTPUTS: Final = "companion_tts_outputs"
CONF_TTS_ENGINES: Final = "tts_engines"
CONF_TTS_MEDIA_PLAYER: Final = "tts_media_player"
CONF_TTS_ROOM_PLAYERS: Final = "tts_room_players"
CONF_TTS_AREA_PLAYERS: Final = "tts_area_players"
CONF_TTS_PLAYER_POLICIES: Final = "tts_player_policies"
CONF_TTS_CACHE: Final = "tts_cache"
CONF_TTS_LANGUAGE: Final = "tts_language"
CONF_TTS_VOICE: Final = "tts_voice"
CONF_TTS_OPTIONS: Final = "tts_options"
CONF_TTS_MIN_LEVEL: Final = "tts_min_level"
CONF_DIRECT_TTS_ANNOUNCE: Final = "direct_tts_announce"
CONF_COMPANION_TTS_MEDIA_STREAM: Final = "companion_tts_media_stream"
CONF_COMPANION_TTS_WPM: Final = "companion_tts_words_per_minute"
CONF_DEFAULT_TITLE: Final = "default_title"
CONF_DEFAULT_USE_AI: Final = "default_use_ai"
CONF_DEFAULT_AI_AGENT: Final = "default_ai_agent"
CONF_FALLBACK_AI_AGENT: Final = "fallback_ai_agent"
CONF_CRITICAL_NOTIFY_DATA: Final = "critical_notify_data"
CONF_NOTIFY_PROFILES: Final = "notify_profiles"
CONF_NOTIFY_POLICIES: Final = "notify_policies"
CONF_NOTIFY_ROOM_OUTPUTS: Final = "notify_room_outputs"
CONF_NOTIFY_INFO_OUTPUTS: Final = "notify_info_outputs"
CONF_NOTIFY_WARNING_OUTPUTS: Final = "notify_warning_outputs"
CONF_NOTIFY_ERROR_OUTPUTS: Final = "notify_error_outputs"
CONF_NOTIFY_CRITICAL_OUTPUTS: Final = "notify_critical_outputs"
CONF_OCCUPANCY_SENSOR: Final = "occupancy_sensor"
CONF_OCCUPANCY_ATTRIBUTE: Final = "occupancy_attribute"
CONF_SLEEP_ROOMS: Final = "sleep_rooms"  # Legacy fixed-area selection; read-only migration fallback.
CONF_SLEEP_ROOMS_ENTITY: Final = "sleep_rooms_entity"
CONF_SLEEP_ROOMS_ATTRIBUTE: Final = "sleep_rooms_attribute"
CONF_SLEEP_MUTE_TTS: Final = "sleep_mute_tts"
CONF_SLEEP_FALLBACK_WRITTEN: Final = "sleep_fallback_written"
CONF_SLEEP_FALLBACK_OUTPUTS: Final = "sleep_fallback_outputs"
CONF_SLEEP_ENTRY_GRACE_SECONDS: Final = "sleep_entry_grace_seconds"
CONF_FALLBACK_ROOM: Final = "fallback_room"
CONF_PERSON_PROFILES: Final = "person_profiles"
CONF_PERSON_GROUP_LANGUAGE: Final = "person_group_language"
CONF_PERSON_GROUP_VOICE: Final = "person_group_voice"
CONF_PERSON_GROUP_TRANSLATE: Final = "person_group_translate"
CONF_PERSON_GROUP_AGENT: Final = "person_group_agent"
CONF_PERSON_GROUP_TTS_ENGINE: Final = "person_group_tts_engine"
CONF_PERSON_GROUP_REWRITE: Final = "person_group_rewrite"
CONF_PERSON_GROUP_ADDRESSEE: Final = "person_group_addressee"
CONF_PERSON_GROUP_GREETING: Final = "person_group_greeting"
CONF_PERSON_ROOM_PRESENCE: Final = "person_room_presence"
CONF_PERSON_AREA_ENABLED: Final = "person_area_enabled"
CONF_PERSON_OUTPUT_CHIME: Final = "person_output_chime"
CONF_PERSON_OUTPUT_DUCKING: Final = "person_output_ducking"
CONF_PERSON_CHIME_URL: Final = "person_chime_url"
CONF_PERSON_CHIME_DELAY: Final = "person_chime_delay"
CONF_PERSON_DUCK_FACTOR: Final = "person_duck_factor"
CONF_PROMPT_TEMPLATES: Final = "ai_prompt_templates"
CONF_FALLBACK_CHECK_DOOR: Final = "fallback_check_door"
CONF_FALLBACK_DOOR_LABEL: Final = "fallback_door_label"

# Per-integration visual output profile fields. Profiles are keyed by the
# integration domain that owns the concrete notify output.
PROFILE_DEFAULT: Final = "default"
PROFILE_MAX_LENGTH: Final = "max_length"
PROFILE_READING_WPM: Final = "reading_words_per_minute"
PROFILE_MIN_DISPLAY: Final = "minimum_display_seconds"
PROFILE_MAX_DISPLAY: Final = "maximum_display_seconds"
PROFILE_DISPLAY_BUFFER: Final = "display_buffer_seconds"
PROFILE_PART_GAP: Final = "part_gap_seconds"
PROFILE_SHOW_PART_NUMBER: Final = "show_part_number"
PROFILE_INTEGRATION_DATA: Final = "integration_data"
PROFILE_REPLACE_PARTS: Final = "replace_parts"
PROFILE_NF_POSITION: Final = "position"
PROFILE_NF_FONTSIZE: Final = "fontsize"
PROFILE_NF_COLOR: Final = "color"
PROFILE_NF_TRANSPARENCY: Final = "transparency"
PROFILE_NF_INTERRUPT: Final = "interrupt"

INTEGRATION_NFANDROIDTV: Final = "nfandroidtv"
INTEGRATION_MOBILE_APP: Final = "mobile_app"

NFANDROIDTV_POSITIONS: Final = (
    "bottom-right",
    "bottom-left",
    "top-right",
    "top-left",
    "center",
)
NFANDROIDTV_FONTSIZES: Final = ("small", "medium", "large", "max")
NFANDROIDTV_COLORS: Final = (
    "grey",
    "black",
    "indigo",
    "green",
    "red",
    "cyan",
    "teal",
    "amber",
    "pink",
)
NFANDROIDTV_TRANSPARENCIES: Final = ("0%", "25%", "50%", "75%", "100%")

CONF_SNAPCAST_SOURCE: Final = "snapcast_source"
CONF_SNAPCAST_ONLY_SOURCE: Final = "snapcast_only_source"
CONF_SNAPCAST_SETTLE_DELAY: Final = "snapcast_settle_delay"
CONF_SNAPCAST_VERIFY_TIMEOUT: Final = "snapcast_verify_timeout"
CONF_SNAPCAST_RESTORE: Final = "snapcast_restore"

# Legacy start order retained for the simultaneous mode.
CONF_DISPATCH_ORDER: Final = "dispatch_order"
CONF_CHANNEL_FALLBACK_MODE: Final = "channel_fallback_mode"
CONF_QUEUE_MAX: Final = "queue_max"
CONF_OUTPUT_AVAILABILITY_TIMEOUT: Final = "output_availability_timeout"
CONF_IDLE_TIMEOUT: Final = "idle_timeout"
CONF_START_TIMEOUT: Final = "start_timeout"
CONF_PLAYBACK_TIMEOUT: Final = "playback_timeout"
CONF_POST_PLAY_DELAY: Final = "post_play_delay"
CONF_AI_PROVIDER_TIMEOUT: Final = "ai_provider_timeout"
CONF_SERVICE_CALL_TIMEOUT: Final = "service_call_timeout"
CONF_TTS_RENDER_TIMEOUT: Final = "tts_render_timeout"
CONF_DELIVERY_ATTEMPT_TIMEOUT: Final = "delivery_attempt_timeout"

DISPATCH_NOTIFY_THEN_TTS: Final = "notify_then_tts"
DISPATCH_TTS_THEN_NOTIFY: Final = "tts_then_notify"
DISPATCH_ORDERS: Final = (
    DISPATCH_NOTIFY_THEN_TTS,
    DISPATCH_TTS_THEN_NOTIFY,
)
CHANNEL_VISUAL_THEN_TTS: Final = "visual_then_tts"
CHANNEL_TTS_THEN_VISUAL: Final = "tts_then_visual"
CHANNEL_BOTH: Final = "both"
CHANNEL_FALLBACK_MODES: Final = (
    CHANNEL_VISUAL_THEN_TTS,
    CHANNEL_TTS_THEN_VISUAL,
    CHANNEL_BOTH,
)

COMPANION_STREAM_DEFAULT: Final = "default"
COMPANION_STREAM_MUSIC: Final = "music_stream"
COMPANION_STREAM_ALARM: Final = "alarm_stream"
COMPANION_STREAM_ALARM_MAX: Final = "alarm_stream_max"
COMPANION_STREAMS: Final = (
    COMPANION_STREAM_DEFAULT,
    COMPANION_STREAM_MUSIC,
    COMPANION_STREAM_ALARM,
    COMPANION_STREAM_ALARM_MAX,
)

DEFAULT_TTS_CACHE: Final = True
DEFAULT_TTS_LANGUAGE: Final = ""
DEFAULT_TTS_OPTIONS: Final = {}
DEFAULT_TTS_MIN_LEVEL: Final = LEVEL_DEBUG
# Existing direct-player behavior preserved unless user opts out of a chime.
DEFAULT_DIRECT_TTS_ANNOUNCE: Final = True
DEFAULT_COMPANION_TTS_MEDIA_STREAM: Final = COMPANION_STREAM_DEFAULT
DEFAULT_COMPANION_TTS_WPM: Final = 150
DEFAULT_TITLE: Final = "Notification"
DEFAULT_USE_AI: Final = False
DEFAULT_AI_AGENT: Final = "default"  # Uses HA current default conversation agent.
DEFAULT_FALLBACK_AI_AGENT: Final = "original"  # Never block a notification.
DEFAULT_CRITICAL_NOTIFY_DATA: Final = {}
DEFAULT_OCCUPIED_ONLY: Final = True
# Existing v0.10.0b23 behavior remains active on upgrade.
DEFAULT_SLEEP_MUTE_TTS: Final = True
DEFAULT_SLEEP_FALLBACK_WRITTEN: Final = True
DEFAULT_SLEEP_ENTRY_GRACE_SECONDS: Final = 60.0
DEFAULT_FALLBACK_CHECK_DOOR: Final = True
DEFAULT_NOTIFY_MAX_LENGTH: Final = 0
DEFAULT_NFANDROIDTV_MAX_LENGTH: Final = 193
DEFAULT_MOBILE_APP_MAX_LENGTH: Final = 500
DEFAULT_NOTIFY_READING_WPM: Final = 200
DEFAULT_NOTIFY_MIN_DISPLAY: Final = 3.0
DEFAULT_NOTIFY_MAX_DISPLAY: Final = 30.0
DEFAULT_NOTIFY_DISPLAY_BUFFER: Final = 1.0
DEFAULT_NOTIFY_PART_GAP: Final = 0.15
DEFAULT_NOTIFY_SHOW_PART_NUMBER: Final = True
DEFAULT_NOTIFY_REPLACE_PARTS: Final = True
NOTIFY_POLICY_SCOPE: Final = "scope"
NOTIFY_POLICY_MIN_LEVEL: Final = "min_level"
NOTIFY_SCOPE_ROOM: Final = "room"
NOTIFY_SCOPE_GENERAL: Final = "general"
NOTIFY_SCOPES: Final = (NOTIFY_SCOPE_ROOM, NOTIFY_SCOPE_GENERAL)
NOTIFY_MIN_LEVELS: Final = (
    LEVEL_DEBUG,
    LEVEL_INFO,
    LEVEL_WARNING,
    LEVEL_ERROR,
    LEVEL_CRITICAL,
)
DEFAULT_NOTIFY_MIN_LEVEL: Final = LEVEL_DEBUG
DEFAULT_NFANDROIDTV_POSITION: Final = "bottom-right"
DEFAULT_NFANDROIDTV_FONTSIZE: Final = "medium"
DEFAULT_NFANDROIDTV_COLOR: Final = "grey"
DEFAULT_NFANDROIDTV_TRANSPARENCY: Final = "25%"
DEFAULT_NFANDROIDTV_INTERRUPT: Final = False
DEFAULT_SNAPCAST_SOURCE: Final = "TTS"
DEFAULT_SNAPCAST_ONLY_SOURCE: Final = True
DEFAULT_SNAPCAST_SETTLE_DELAY: Final = 0.25
DEFAULT_SNAPCAST_VERIFY_TIMEOUT: Final = 5.0
DEFAULT_SNAPCAST_RESTORE: Final = True
DEFAULT_DISPATCH_ORDER: Final = DISPATCH_NOTIFY_THEN_TTS
# Keep existing simultaneous dispatch unless user chooses a direction.
DEFAULT_CHANNEL_FALLBACK_MODE: Final = CHANNEL_BOTH
DEFAULT_QUEUE_MAX: Final = 100
DEFAULT_OUTPUT_AVAILABILITY_TIMEOUT: Final = 5.0
DEFAULT_IDLE_TIMEOUT: Final = 180.0
DEFAULT_START_TIMEOUT: Final = 10.0
DEFAULT_PLAYBACK_TIMEOUT: Final = 300.0
DEFAULT_POST_PLAY_DELAY: Final = 0.15
DEFAULT_AI_PROVIDER_TIMEOUT: Final = 60.0
DEFAULT_SERVICE_CALL_TIMEOUT: Final = 30.0
DEFAULT_TTS_RENDER_TIMEOUT: Final = 120.0
DEFAULT_DELIVERY_ATTEMPT_TIMEOUT: Final = 420.0

# Legacy 0.1 keys retained only for config-entry migration.
LEGACY_CONF_ALLOWED_TTS: Final = "allowed_tts_entities"
LEGACY_CONF_DEFAULT_TTS: Final = "default_tts_entities"
LEGACY_CONF_ALLOWED_NOTIFY_ENTITIES: Final = "allowed_notify_entities"
LEGACY_CONF_DEFAULT_NOTIFY_ENTITIES: Final = "default_notify_entities"
LEGACY_CONF_ALLOWED_NOTIFY_SERVICES: Final = "allowed_notify_services"
LEGACY_CONF_DEFAULT_NOTIFY_SERVICES: Final = "default_notify_services"
LEGACY_CONF_SNAPCAST_ENABLED: Final = "snapcast_enabled"
LEGACY_CONF_SNAPCAST_CLIENTS: Final = "snapcast_clients"

STORAGE_VERSION: Final = 1
STORAGE_KEY_PREFIX: Final = f"{DOMAIN}.queue"

EVENT_QUEUED: Final = f"{DOMAIN}_queued"
EVENT_STARTED: Final = f"{DOMAIN}_started"
EVENT_CHANNEL_STARTED: Final = f"{DOMAIN}_channel_started"
EVENT_CHANNEL_FINISHED: Final = f"{DOMAIN}_channel_finished"
EVENT_CHANNEL_FAILED: Final = f"{DOMAIN}_channel_failed"
EVENT_FINISHED: Final = f"{DOMAIN}_finished"
EVENT_FAILED: Final = f"{DOMAIN}_failed"
EVENT_CANCELLED: Final = f"{DOMAIN}_cancelled"
EVENT_QUEUE_CLEARED: Final = f"{DOMAIN}_queue_cleared"

SIGNAL_UPDATE: Final = f"{DOMAIN}_update"
