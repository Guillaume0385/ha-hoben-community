"""Actual nominal wrapper/HA owners over synthetic streams, never a socket."""

import asyncio
from unittest.mock import Mock

import pytest
from conftest import DEVICE_GUID, assert_private_values_absent

from custom_components.hoben import client as client_module
from custom_components.hoben.transport import AsyncTlsTransport
from ha_tests.ha_push_nominal_collector import OfflineWire
from ha_tests.test_data_updated_push_219 import updated
from ha_tests.test_persistent_client import RESPONSE, opening
from scripts.ha_push_manual_report import build
from scripts.ha_push_nominal_adapter import IsolatedPushAdapter
from scripts.ha_push_nominal_worker import collect
from tests.test_data_updated_silence import pump
from tests.test_ha_push_manual_report_258 import owners, rehash


class Clock:
    last_ms = 1000000

    def __call__(self):
        return self.last_ms / 1000


@pytest.mark.parametrize(
    "mode,expected",
    [
        ("nominal", "SUCCESS"),
        ("identical", "SUCCESS"),
        ("silence", "INCONCLUSIVE"),
        ("loss", "FAILURE"),
        ("short", "FAILURE"),
        ("at-deadline", "INCONCLUSIVE"),
        ("connect-error", "FAILURE"),
        ("late-apply", "FAILURE"),
    ],
)
async def test_nominal_wrapper_has_real_fresh_ha_and_explicit_times(
    mode, expected, monkeypatch, caplog
):
    clock = Clock()
    if mode == "at-deadline":
        clock.last_ms = 1000001
    origin = clock.last_ms
    if mode == "late-apply":
        original = IsolatedPushAdapter.application_matches

        def delayed_application(adapter, *args):
            if adapter.pending is not None and adapter.pending[0]["sequence"] == 2:
                clock.last_ms = origin + 300000
            return original(adapter, *args)

        monkeypatch.setattr(
            IsolatedPushAdapter, "application_matches", delayed_application
        )
    wire = OfflineWire(opening(DEVICE_GUID), RESPONSE)
    wire.writer.is_closing = lambda: wire.closed
    if mode == "connect-error":
        wire.connect_error = OSError("PRIVATE_PAYLOAD")
    monkeypatch.setattr(asyncio, "open_connection", wire.connect)
    monkeypatch.setattr(client_module, "AsyncTlsTransport", AsyncTlsTransport)
    monkeypatch.setattr(asyncio.get_running_loop(), "add_signal_handler", Mock())

    async def sleep(delay):
        clock.last_ms += int(delay * 1000)
        tick = clock.last_ms - origin
        if mode in {"nominal", "identical", "late-apply"} and tick in {1000, 2000}:
            wire.queue.put_nowait(
                updated((17 if mode == "identical" else tick // 1000,) * 20)
            )
        elif mode == "loss" and tick == 1000:
            wire.queue.put_nowait(b"")
        elif mode == "at-deadline" and tick in {1000, 300000}:
            wire.queue.put_nowait(updated((17,) * 20))
        await pump()

    worker_end = origin + (340000 if mode != "short" else 40000)
    claim = await collect(
        {"user_guid": "12345678123456781234567812345678", "device_guid": DEVICE_GUID},
        worker_end,
        clock=clock,
        sleep=sleep,
    )
    assert claim["local"]["outcome"] == expected
    assert wire.counts == dict(
        connects=1,
        opens=0 if mode == "connect-error" else 1,
        reads=0 if mode == "connect-error" else 1,
        forbidden=0,
        tls_policy_verified=True,
    )
    if mode != "connect-error":
        assert wire.closed and wire.reaped
    timing = claim["timing"]
    assert timing["adapter_start_ms"] == origin
    assert (
        timing["ha_stop_end_ms"]
        >= timing["cleanup_end_ms"]
        >= timing["observation_end_ms"]
    )
    if mode == "connect-error":
        assert timing["initial_ms"] is None and claim["local"]["initial"] is None
        assert claim["local"]["elapsed_ms"] == 0
    else:
        assert timing["initial_ms"] == origin
        assert claim["local"]["elapsed_ms"] == min(
            300000, timing["observation_end_ms"] - origin
        )
    # Bind the real wrapper's claim to independently synthesized external owners.
    # These owner fixtures do not claim actual Docker/native execution.
    _, sources = owners()
    s, g = sources["supervisor"], sources["guardian"]
    s.update(arm_ms=origin, deadline_ms=worker_end + 20000)
    g.update(
        arm_ms=origin,
        deadline_ms=worker_end + 20000,
        worker_deadline_ms=worker_end,
        spawn_ms=origin,
        received_ms=timing["ha_stop_end_ms"] + 1,
        exit_ms=timing["ha_stop_end_ms"] + 2,
    )
    s.update(stopped_ms=g["exit_ms"] + 1, removed_ms=g["exit_ms"] + 2)
    if mode != "short":
        rehash(claim, sources)
        assert build(claim, sources)["outcome"] == expected
    if mode == "at-deadline":
        assert len(claim["local"]["updates"]) == 1
    if mode == "late-apply":
        assert len(claim["local"]["updates"]) == 2
        assert all(update["applied"] for update in claim["local"]["updates"])
        assert claim["local"]["faults"] == ["application"]
        assert claim["local"]["end"] == "error"
    assert_private_values_absent(str(claim) + caplog.text)
