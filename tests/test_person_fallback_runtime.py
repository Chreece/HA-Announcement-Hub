"""Exercise production fallback scheduler against deterministic fake devices."""
from __future__ import annotations
import ast
import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace, MethodType

C = Path(__file__).resolve().parents[1] / "custom_components" / "announcement_hub"
spec = importlib.util.spec_from_file_location("person_fallback_test_helpers", C / "person_targeting.py")
assert spec and spec.loader
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
klass = next(n for n in ast.parse((C / "manager.py").read_text()).body
             if isinstance(n, ast.ClassDef) and n.name == "AnnouncementManager")
names = {"_advance_person_fallback", "_person_fallback_ready", "_routing_stage_age"}
nodes = [n for n in klass.body if isinstance(n, ast.FunctionDef) and n.name in names]
env = {"datetime": datetime, "UTC": UTC, "timedelta": timedelta,
       "utcnow_iso": lambda: datetime.now(UTC).isoformat(),
       "apply_person_fallback_route": helpers.apply_person_fallback_route}
exec(compile(ast.fix_missing_locations(ast.Module(body=[
    ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0),
    *nodes], type_ignores=[])), "manager fallback", "exec"), env)


def harness():
    available, revoked = set(), set()
    m = SimpleNamespace(
        _availability_timeout=5,
        _person_authorized_now=lambda job: job.routing_stage not in revoked,
        _job_runnable_now=lambda job: job.routing_stage in available,
        _schedule_prefetch=lambda job: None, _schedule_save=lambda: None,
        _notify_update=lambda: None,
    )
    for name in names:
        setattr(m, name, MethodType(env[name], m))
    routes = [dict(slot=slot, entities=["notify." + slot],
                   notify_outputs=["entity:notify." + slot],
                   room_tts_players=[], snapcast_clients=[], companion_tts_entries=[])
              for slot in ("mobile", "watch")]
    j = SimpleNamespace(
        created_at=datetime.now(UTC).isoformat(), routing_stage_started_at=datetime.now(UTC).isoformat(),
        routing_retry_after=None, routing_history=[], person_fallback_index=0,
        person_fallback_routes=routes, tts_engines=(), tts_media_player=None,
    )
    helpers.apply_person_fallback_route(j)
    return m, j, available, revoked


def test_preferred_route_waits_and_then_advances_to_allowed_watch():
    m, j, available, _ = harness()
    available.add("person:watch")
    assert not m._person_fallback_ready(j)
    assert j.routing_stage == "person:mobile"
    j.routing_stage_started_at = (datetime.now(UTC) - timedelta(seconds=6)).isoformat()
    assert m._person_fallback_ready(j)
    assert j.routing_stage == "person:watch"
    assert j.notify_outputs == ("entity:notify.watch",)


def test_provider_failure_and_all_failed_cooldown():
    m, j, available, _ = harness()
    available.update(("person:mobile", "person:watch"))
    assert m._person_fallback_ready(j)
    m._advance_person_fallback(j, "provider failure")
    assert m._person_fallback_ready(j)
    assert j.routing_stage == "person:watch"
    m._advance_person_fallback(j, "provider failure")
    assert not m._person_fallback_ready(j)
    assert j.routing_stage == "person:mobile"
    assert j.routing_retry_after
    j.routing_retry_after = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    assert m._person_fallback_ready(j)


def test_revoked_preferred_route_does_not_send_even_when_available():
    m, j, available, revoked = harness()
    available.update(("person:mobile", "person:watch"))
    revoked.add("person:mobile")
    assert m._person_fallback_ready(j)
    assert j.routing_stage == "person:watch"
    assert "no longer authorized" in j.routing_history[-1]
