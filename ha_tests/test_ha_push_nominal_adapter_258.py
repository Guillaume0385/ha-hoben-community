"""Inactive 3B1 adapter on real owners; every stream/identity is synthetic."""

import asyncio
import ssl
from unittest.mock import Mock

import pytest
from conftest import DEVICE_GUID, assert_private_values_absent

from custom_components.hoben import client as client_module
from custom_components.hoben.client import HobenClient
from custom_components.hoben.coordinator import HobenDataUpdateCoordinator
from custom_components.hoben.transport import AsyncTlsTransport
from ha_tests.ha_push_nominal_collector import OfflineWire
from ha_tests.test_data_updated_push_219 import updated
from ha_tests.test_persistent_client import RESPONSE, opening
from scripts.ha_push_nominal_adapter import IsolatedPushAdapter
from scripts.ha_push_nominal_proof import encode, parse
from tests.conftest import deadlines as deadlines  # noqa: F401
from tests.test_data_updated_silence import pump


@pytest.fixture
async def adapter(hass, entry, monkeypatch):
    owners = []

    def make(*, action=None, startup=0, budget=360, response=RESPONSE):
        now = [1000.0]
        wire = OfflineWire(opening(DEVICE_GUID), response)
        wire.writer.is_closing = lambda: wire.closed
        original_write = wire.writer.write

        def write(packet):
            if packet[:1] == b"\x0d":
                now[0] += startup
            original_write(packet)

        wire.writer.write = write
        monkeypatch.setattr(asyncio, "open_connection", wire.connect)
        monkeypatch.setattr(client_module, "AsyncTlsTransport", AsyncTlsTransport)
        client = HobenClient(
            entry.data["user_guid"], DEVICE_GUID, ha_reconnect=True, push_updates=True
        )
        coordinator = HobenDataUpdateCoordinator(hass, entry, client)
        owners.append(coordinator)

        async def sleep(delay):
            now[0] += delay
            if action is not None:
                await action(now[0] - 1000 - startup, wire, coordinator)
            await pump()

        collector = IsolatedPushAdapter(
            coordinator, absolute_end=1000 + budget, clock=lambda: now[0], sleep=sleep
        )
        return collector, wire, coordinator, now

    yield make
    # Test harness cleanup after intentionally exhausted absolute deadlines;
    # this is not credited to the adapter's report.
    for coordinator in owners:
        await coordinator.async_shutdown()
        await coordinator.client.async_close()


@pytest.mark.parametrize("identical", [False, True])
async def test_nominal_is_bound_to_actual_single_owners(adapter, identical, caplog):
    async def action(tick, wire, coordinator):
        assert collector.session is coordinator.client._lifecycle._session
        assert collector.healthy()
        if tick in {1, 2}:
            wire.queue.put_nowait(updated((17 if identical else int(tick),) * 20))

    collector, wire, coordinator, _ = adapter(action=action)
    receive, publish = (
        coordinator.client._receive_data_updated,
        coordinator.async_set_updated_data,
    )
    report = await collector.collect()
    assert report["outcome"] == "SUCCESS" and report["end"] == "complete"
    assert report["initial"] == dict(generation=1, sequence=1, applied=True)
    assert (
        report["wire"]
        == wire.counts
        == dict(connects=1, opens=1, reads=1, forbidden=0, tls_policy_verified=True)
    )
    assert [u["sequence"] for u in report["updates"]] == [1, 2]
    assert all(u["generation"] == 1 and u["applied"] for u in report["updates"])
    assert collector.life is coordinator.client._lifecycle
    assert collector.life._session is None and collector.session.cleanup_succeeded
    assert all(report["cleanup"].values()) and wire.closed and wire.reaped
    assert collector.transport._reader is collector.transport._writer is None
    assert (
        coordinator.client._receive_data_updated == receive
        and coordinator.async_set_updated_data == publish
    )
    assert client_module.AsyncTlsTransport is AsyncTlsTransport
    assert (
        parse(encode(report)) == report
        and report["execution"] == "offline"
        and report["boundary_proven"] is False
    )
    assert_private_values_absent(encode(report) + caplog.text)
    with pytest.raises(ValueError, match="isolated adapter already used"):
        await collector.collect()


@pytest.mark.parametrize("kind", ["silence", "one", "replay", "invalid"])
async def test_honest_full_window_with_insufficient_notifications(adapter, kind):
    async def action(tick, wire, coordinator):
        if tick == 1 and kind in {"one", "replay"}:
            wire.queue.put_nowait(updated((17,) * 20))
        if tick == 2 and kind == "replay":
            generation, item = coordinator.client._lifecycle.latest_data_updated
            coordinator.client._receive_data_updated(generation, item)
        if tick == 2 and kind == "invalid":
            wire.queue.put_nowait(b"\x1b")

    collector, wire, _, _ = adapter(action=action, startup=9, budget=320)
    report = await collector.collect()
    assert report["outcome"] == "INCONCLUSIVE" and report["elapsed_ms"] == 300000
    assert report["startup_ms"] == 9000 and report["end"] == "deadline"
    assert len(report["updates"]) == (1 if kind in {"one", "replay"} else 0)
    assert wire.counts["reads"] == wire.counts["connects"] == 1
    assert all(report["cleanup"].values())


@pytest.mark.parametrize(
    "fault", ["no_application", "loss", "extra_read", "close", "clock"]
)
async def test_defects_are_failure_not_healthy_silence(adapter, fault, caplog):
    async def action(tick, wire, coordinator):
        if tick != 1:
            return
        if fault == "no_application":
            coordinator._unsub_data()
            wire.queue.put_nowait(updated((17,) * 20))
        elif fault == "loss":
            wire.queue.put_nowait(b"")
        elif fault == "extra_read":
            await coordinator.client._lifecycle.request_v4_data()
        elif fault == "clock":
            collector.clock = lambda: -1
        else:
            wire.close_error = OSError("PRIVATE_PAYLOAD")
            wire.queue.put_nowait(updated((17,) * 20))

    collector, wire, _, _ = adapter(action=action)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and wire.counts["connects"] == 1
    if fault == "no_application":
        assert len(report["updates"]) == 1 and report["updates"][0]["applied"] is False
    if fault == "extra_read":
        assert wire.counts["reads"] == 1 and report["wire"]["forbidden"] == 1
    if fault == "loss":
        assert report["final"]["loss_generation"] == 1
    if fault == "close":
        assert report["cleanup"]["completed"] is False
        assert report["cleanup"]["stream_closed"] is False
    assert client_module.AsyncTlsTransport is AsyncTlsTransport
    assert_private_values_absent(encode(report) + caplog.text)


async def test_absolute_deadline_is_not_restarted_at_initial_completion(adapter):
    collector, wire, _, now = adapter(startup=9, budget=310)
    report = await collector.collect()
    assert now[0] == 1300 and collector.absolute_end == 1310
    assert report["startup_ms"] == 9000 and report["elapsed_ms"] == 291000
    assert report["outcome"] == "FAILURE" and report["end"] == "error"
    assert "internal" in report["faults"] and all(report["cleanup"].values())
    assert wire.counts["reads"] == 1


async def test_receipt_at_short_absolute_bound_cannot_complete(adapter):
    async def action(tick, wire, _coordinator):
        if tick in {1, 2}:
            wire.queue.put_nowait(updated((17,) * 20))

    collector, _, _, _ = adapter(action=action, startup=1, budget=13)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and len(report["updates"]) == 1
    assert report["elapsed_ms"] == 2000 and all(report["cleanup"].values())


@pytest.mark.parametrize("budget", [-1, 0, 10])
async def test_expired_or_unusable_deadline_is_not_run(adapter, budget):
    collector, wire, _, _ = adapter(budget=budget)
    report = await collector.collect()
    assert report["outcome"] == "NOT RUN" and report["started"] is False
    assert wire.counts["connects"] == 0 and not any(report["cleanup"].values())


async def test_conflicting_transport_factory_refuses_before_execution(
    adapter, monkeypatch
):
    collector, wire, _, _ = adapter()
    conflicting = Mock()
    monkeypatch.setattr(client_module, "AsyncTlsTransport", conflicting)
    assert (await collector.collect())["outcome"] == "NOT RUN"
    conflicting.assert_not_called()
    assert (
        wire.counts["connects"] == 0 and client_module.AsyncTlsTransport is conflicting
    )


async def test_initial_timeout_and_certificate_refusal_cleanup(adapter, deadlines):
    collector, wire, _, _ = adapter(response=None)
    task = asyncio.create_task(collector.collect())
    while wire.counts["reads"] != 1:
        await asyncio.sleep(0)
    deadline = next(context for delay, context in deadlines.contexts if delay == 10)
    deadline.reschedule(asyncio.get_running_loop().time())
    report = await task
    assert report["outcome"] == "FAILURE" and report["initial"] is None
    assert (
        wire.closed
        and wire.reaped
        and client_module.AsyncTlsTransport is AsyncTlsTransport
    )
    collector, wire, _, _ = adapter()
    wire.connect_error = ssl.SSLCertVerificationError("PRIVATE_PAYLOAD")
    report = await collector.collect()
    assert (
        report["outcome"] == "FAILURE"
        and report["wire"]["tls_policy_verified"] is False
    )
    assert report["wire"]["opens"] == report["wire"]["reads"] == 0
    assert "PRIVATE_PAYLOAD" not in encode(report)


async def test_cancellation_closes_owners_and_restores_instrumentation(adapter):
    async def action(*_):
        raise asyncio.CancelledError

    collector, wire, coordinator, _ = adapter(action=action)
    receive = coordinator.client._receive_data_updated
    with pytest.raises(asyncio.CancelledError):
        await collector.collect()
    assert (
        collector.report["outcome"] == "FAILURE"
        and "cancelled" in collector.report["faults"]
    )
    assert all(collector.report["cleanup"].values()) and wire.reaped
    assert coordinator.client._receive_data_updated == receive
    assert client_module.AsyncTlsTransport is AsyncTlsTransport


async def test_cleanup_overrun_does_not_renew_the_absolute_budget(adapter, monkeypatch):
    async def action(tick, wire, _coordinator):
        if tick in {1, 2}:
            wire.queue.put_nowait(updated((17,) * 20))

    collector, wire, coordinator, now = adapter(action=action, budget=13)
    shutdown = coordinator.async_shutdown

    async def slow_shutdown():
        await shutdown()
        now[0] += 12

    monkeypatch.setattr(coordinator, "async_shutdown", slow_shutdown)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and report["cleanup"]["completed"] is False
    assert now[0] > collector.absolute_end and wire.reaped
    assert client_module.AsyncTlsTransport is AsyncTlsTransport


async def test_coordinator_cache_is_not_another_read_or_notification(adapter):
    async def action(tick, _wire, coordinator):
        if tick == 1:
            await coordinator.async_refresh()

    collector, wire, _, _ = adapter(action=action)
    report = await collector.collect()
    assert report["outcome"] == "INCONCLUSIVE" and not report["updates"]
    assert report["initial"] == dict(generation=1, sequence=1, applied=True)
    assert report["final"]["read_sequence"] == wire.counts["reads"] == 1


async def test_second_transport_is_refused_without_creating_a_connection(adapter):
    async def action(tick, _wire, _coordinator):
        if tick == 1:
            with pytest.raises(ValueError, match="second transport refused"):
                collector.transport_factory()

    collector, wire, _, _ = adapter(action=action)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and report["faults"] == ["witness"]
    assert wire.counts["connects"] == 1 and all(report["cleanup"].values())


@pytest.mark.parametrize("startup", [10, 11])
async def test_late_initial_application_never_proves_success(adapter, startup):
    collector, wire, _, _ = adapter(startup=startup)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and "initial" in report["faults"]
    assert report["startup_ms"] == 10000 and wire.reaped


async def test_missing_close_witness_fails_closed_and_restores_taps(adapter):
    collector, wire, _, _ = adapter()

    def unavailable():
        raise ValueError("PRIVATE_PAYLOAD")

    wire.writer.is_closing = unavailable
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and not report["cleanup"]["completed"]
    assert "witness" in report["faults"] and "PRIVATE_PAYLOAD" not in encode(report)
    assert wire.reaped and client_module.AsyncTlsTransport is AsyncTlsTransport


async def test_loss_with_second_application_cannot_be_success(adapter):
    async def action(tick, wire, _coordinator):
        if tick in {1, 2}:
            wire.queue.put_nowait(updated((17,) * 20))
        if tick == 2:
            wire.queue.put_nowait(b"")

    collector, wire, _, _ = adapter(action=action)
    report = await collector.collect()
    assert len(report["updates"]) == 2 and report["outcome"] == "FAILURE"
    assert wire.counts["connects"] == 1 and "loss" in report["faults"]


async def test_late_cooperative_wakeup_preserves_a_full_healthy_window(adapter):
    async def action(tick, _wire, _coordinator):
        if tick == 300:
            now[0] += 0.25

    collector, wire, _, now = adapter(action=action)
    report = await collector.collect()
    assert report["outcome"] == "INCONCLUSIVE" and report["elapsed_ms"] == 300000
    assert now[0] == 1300.25 and all(report["cleanup"].values()) and wire.reaped


@pytest.mark.parametrize("cleanup_seconds,outcome", [(9, "SUCCESS"), (12, "FAILURE")])
async def test_cleanup_budget_is_independent_of_absolute_deadline(
    adapter, monkeypatch, cleanup_seconds, outcome
):
    async def action(tick, wire, _coordinator):
        if tick in {1, 2}:
            wire.queue.put_nowait(updated((17,) * 20))

    collector, wire, coordinator, now = adapter(action=action, budget=360)
    shutdown = coordinator.async_shutdown
    cleanup_started = []

    async def slow_shutdown():
        cleanup_started.append(now[0])
        await shutdown()
        now[0] += cleanup_seconds

    monkeypatch.setattr(coordinator, "async_shutdown", slow_shutdown)
    report = await collector.collect()
    assert report["initial"]["applied"] and len(report["updates"]) == 2
    assert all(row["applied"] for row in report["updates"])
    assert now[0] - cleanup_started[0] == cleanup_seconds
    assert now[0] < collector.absolute_end  # Only the separate cleanup cap expires.
    assert report["outcome"] == outcome
    assert report["cleanup"]["completed"] is (outcome == "SUCCESS")
    if outcome == "FAILURE":
        assert "internal" in report["faults"]
    else:
        assert all(report["cleanup"].values())
    assert wire.reaped and client_module.AsyncTlsTransport is AsyncTlsTransport
