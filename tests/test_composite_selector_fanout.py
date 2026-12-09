"""Execute the real enqueue validation and composite fanout without HA I/O."""

from __future__ import annotations

import ast
import asyncio
import importlib.util
from contextlib import suppress
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

C = Path(__file__).resolve().parents[1] / "custom_components" / "announcement_hub"


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, C / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


targeting = load_module("targeting")
message_text = load_module("message_text")
manager = next(
    node for node in ast.parse((C / "manager.py").read_text(encoding="utf-8")).body
    if isinstance(node, ast.ClassDef) and node.name == "AnnouncementManager"
)
enqueue = next(node for node in manager.body
               if isinstance(node, ast.AsyncFunctionDef) and node.name == "async_enqueue")
ensure_list = next(node for node in manager.body
                   if isinstance(node, ast.FunctionDef) and node.name == "_ensure_list")
ensure_list.decorator_list = []
# Keep all real validation and recursive fanout. Substitute only the leaf
# planner / queue side effects, which require a running Home Assistant.
split = next(i for i, node in enumerate(enqueue.body)
             if isinstance(node, ast.If)
             and isinstance(node.test, ast.BoolOp)\n             and {n.id for n in ast.walk(node.test) if isinstance(n, ast.Name)}\n             == {"explicit_area_routing", "requested", "_fanout"})
enqueue.body = enqueue.body[:split + 1] + ast.parse(
    "return self._leaf(areas, integrations, devices, entities, channels, _group_token)"
).body
scope = {
    "resolve_channel_texts": message_text.resolve_channel_texts,
    "ServiceValidationError": ValueError,
    "CONF_QUEUE_MAX": "queue_max",
    "DEFAULT_QUEUE_MAX": 50,
    "channel_selection": targeting.channel_selection,
    "filter_selected_outputs": targeting.filter_selected_outputs,
    "physical_keys": targeting.physical_keys,
    "uuid4": uuid4,
    "suppress": suppress,
}
exec(
    compile("from __future__ import annotations\n" + ast.unparse(ensure_list)
            + "\n" + ast.unparse(enqueue), "manager::async_enqueue", "exec"),
    scope,
)


class Harness:
    async_enqueue = scope["async_enqueue"]
    _ensure_list = staticmethod(scope["_ensure_list"])

    def __init__(self):
        self.settings = {}
        self._queue = []
        self._active_jobs = {}

    def _resolve_area_ids(self, tokens):
        return tuple(tokens)

    def _explicit_recipient_tokens(self, integrations, devices, entities, **kwargs):
        return (*integrations, *devices, *entities)

    def _configured_outputs(self):
        return (("tts.piper",), ("entity:notify.chreece",), (),
                ("media_player.living_room_snapcast",), ())

    def _select_requested_outputs(self, requested, **kwargs):
        return self._configured_outputs()

    def _leaf(self, areas, integrations, devices, entities, channels, group_id):
        job = SimpleNamespace(
            job_id=str(len(self._queue)), related_job_ids=(),
            areas=areas, integrations=integrations, devices=devices,
            entities=entities, channels=channels, group_id=group_id,
        )
        self._queue.append(job)
        return job

    async def async_cancel(self, job_id):
        self._queue[:] = [job for job in self._queue if job.job_id != job_id]

    def _schedule_save(self):
        pass

    def _notify_update(self):
        pass


def send(h, **kwargs):
    params = dict(
        text="Print complete", text_tts=None, text_notify=None,
        outputs=None, requested_services=None, level="info", title=None,
        notify_data=None, language=None, tts_options=None,
        companion_tts=False, occupied_only=True,
    )
    params.update(kwargs)
    return asyncio.run(h.async_enqueue(**params))


EXACT = {
    "integrations": ["mobile_app"],
    "devices": ["phone-device"],
    "entities": ["notify.chreece"],
}


@pytest.mark.parametrize("mask", range(1, 8))
@pytest.mark.parametrize("channels", [None, ["notification", "snapcast"]])
def test_composite_fanout_preserves_omitted_selectors(mask, channels):
    exact = {key: value for i, (key, value) in enumerate(EXACT.items())
             if mask & (1 << i)}
    h = Harness()
    kwargs = dict(areas=["Wohnzimmer"], **exact)
    if channels is not None:
        kwargs["channels"] = channels
    room = send(h, **kwargs)
    assert len(h._queue) == 2
    assert h._queue[0] is room
    recipient = h._queue[1]
    assert room.areas == ["Wohnzimmer"]
    assert recipient.areas is None
    assert room.related_job_ids == (recipient.job_id,)
    assert room.group_id and room.group_id == recipient.group_id
    assert room.channels == recipient.channels == channels
    for field in EXACT:
        assert getattr(room, field) is None
        assert getattr(recipient, field) == exact.get(field)


@pytest.mark.parametrize("field,label", [
    ("areas", "area"), ("outputs", "area"),
    ("integrations", "integration"), ("devices", "device"),
    ("entities", "entity"), ("channels", "service"),
])
def test_explicit_empty_selectors_still_rejected(field, label):
    h = Harness()
    kwargs = dict(areas=["Wohnzimmer"], entities=["notify.chreece"])
    if field == "outputs":
        del kwargs["areas"]
    kwargs[field] = []
    with pytest.raises(ValueError, match=f"Explicit {label} selector is empty"):
        send(h, **kwargs)
    assert not h._queue


def test_service_only_still_cannot_broadcast():
    h = Harness()
    with pytest.raises(ValueError, match="service selects a channel, not recipients"):
        send(h, channels=["notification"])
    assert not h._queue
