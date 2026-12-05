"""Actual verified-TLS adapter and HA push owners; every stream is synthetic."""

import asyncio
import ssl
from unittest.mock import AsyncMock

import pytest
from conftest import DEVICE_GUID, assert_private_values_absent

from custom_components.hoben.client import HobenClient
from custom_components.hoben.coordinator import HobenDataUpdateCoordinator
from custom_components.hoben.transport import AsyncTlsTransport
from ha_tests.ha_push_nominal_collector import OfflinePushCollector, OfflineWire
from ha_tests.test_data_updated_push_219 import updated
from ha_tests.test_persistent_client import RESPONSE, opening
from scripts.ha_push_nominal_proof import encode, parse
from tests.conftest import deadlines as deadlines  # noqa: F401
from tests.test_data_updated_silence import pump


@pytest.fixture
def fixture(hass, entry, monkeypatch):
    def make(*, response=RESPONSE, action=None):
        wire = OfflineWire(opening(DEVICE_GUID), response)
        monkeypatch.setattr(asyncio, "open_connection", wire.connect)
        # Override only the harness's fail-closed factory, not adapter behavior.
        monkeypatch.setattr(
            "custom_components.hoben.client.AsyncTlsTransport", AsyncTlsTransport
        )
        client = HobenClient(
            entry.data["user_guid"], DEVICE_GUID, ha_reconnect=True, push_updates=True
        )
        coordinator = HobenDataUpdateCoordinator(hass, entry, client)
        now = [0.0]

        async def sleep(delay):
            now[0] += delay
            if action is not None:
                await action(now[0], wire, coordinator)
            await pump()

        collector = OfflinePushCollector(
            coordinator, wire, clock=lambda: now[0], sleep=sleep
        )
        return collector, wire, coordinator

    return make


@pytest.mark.parametrize("identical", [False, True])
async def test_initial_then_two_received_and_applied_notifications(
    fixture, identical, caplog
):
    async def action(tick, wire, _coordinator):
        if tick in {120, 240}:
            wire.queue.put_nowait(updated((17 if identical else int(tick),) * 20))

    collector, wire, coordinator = fixture(action=action)
    report = await collector.collect()
    assert report["outcome"] == "SUCCESS" and report["execution"] == "offline"
    assert report["initial"] == dict(generation=1, sequence=1, applied=True)
    assert report["updates"] == [
        dict(generation=1, sequence=1, at_ms=120000, applied=True),
        dict(generation=1, sequence=2, at_ms=240000, applied=True),
    ]
    assert report["wire"] == dict(
        connects=1, opens=1, reads=1, forbidden=0, tls_policy_verified=True
    )
    assert all(report["cleanup"].values())
    assert coordinator.client.session_observation.stopped
    assert wire.closed and wire.reaped and not coordinator.client._data_listeners
    assert parse(encode(report)) == report
    assert_private_values_absent(encode(report) + caplog.text)
    assert "TEST" not in encode(report) + caplog.text


@pytest.mark.parametrize("kind", ["silence", "one", "invalid", "replay"])
async def test_only_distinct_valid_receipts_count_and_silence_is_inconclusive(
    fixture, kind
):
    async def action(tick, wire, coordinator):
        if tick == 1 and kind in {"one", "replay"}:
            wire.queue.put_nowait(updated((17,) * 20))
        if tick == 2 and kind == "invalid":
            wire.queue.put_nowait(b"\x1b")
        if tick == 2 and kind == "replay":
            life = coordinator.client._lifecycle
            generation, item = life.latest_data_updated
            coordinator.client._receive_data_updated(generation, item)

    collector, _, _ = fixture(action=action)
    report = await collector.collect()
    assert report["outcome"] == "INCONCLUSIVE" and report["end"] == "deadline"
    assert report["elapsed_ms"] == 300000
    assert len(report["updates"]) == (1 if kind in {"one", "replay"} else 0)
    assert report["wire"]["reads"] == 1 and all(report["cleanup"].values())


@pytest.mark.parametrize(
    "fault", ["not_applied", "extra_read", "eof", "close", "clock"]
)
async def test_established_fault_never_becomes_inconclusive_or_success(
    fixture, fault, caplog
):
    async def action(tick, wire, coordinator):
        if tick != 1:
            return
        if fault == "not_applied":
            coordinator._unsub_data()
            wire.queue.put_nowait(updated((17,) * 20))
        elif fault == "extra_read":
            await coordinator.client._lifecycle.request_v4_data()
        elif fault == "eof":
            wire.queue.put_nowait(b"")
        elif fault == "clock":
            collector.clock = lambda: -1.0
        else:
            wire.close_error = OSError("PRIVATE_PAYLOAD")
            wire.queue.put_nowait(updated((17,) * 20))

    collector, wire, _ = fixture(action=action)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE"
    assert wire.counts["connects"] == 1  # No retry can manufacture a success.
    if fault == "not_applied":
        assert report["updates"] == [
            dict(generation=1, sequence=1, at_ms=1000, applied=False)
        ]
    if fault == "extra_read":
        assert report["wire"]["reads"] == 2
    if fault == "close":
        assert (
            not report["cleanup"]["completed"]
            and not report["cleanup"]["session_cleaned"]
        )
    assert_private_values_absent(encode(report) + caplog.text)


async def test_missing_initial_response_times_out_and_is_cleaned(fixture, deadlines):
    collector, wire, _ = fixture(response=None)
    task = asyncio.create_task(collector.collect())
    while wire.counts["reads"] != 1:
        await asyncio.sleep(0)
    initial_deadline = next(
        context for delay, context in deadlines.contexts if delay == 10
    )
    initial_deadline.reschedule(asyncio.get_running_loop().time())
    report = await task
    assert report["outcome"] == "FAILURE" and report["initial"] is None
    assert report["faults"] == ["initial"] and wire.closed and wire.reaped


async def test_certificate_refusal_uses_real_adapter_without_network(fixture):
    collector, wire, _ = fixture()
    wire.connect_error = ssl.SSLCertVerificationError("PRIVATE_PAYLOAD")
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and report["initial"] is None
    assert report["wire"]["opens"] == report["wire"]["reads"] == 0
    assert "PRIVATE_PAYLOAD" not in encode(report)


async def test_cancellation_preserves_failure_report_and_cleanup(fixture):
    async def action(_tick, _wire, _coordinator):
        raise asyncio.CancelledError

    collector, wire, _ = fixture(action=action)
    with pytest.raises(asyncio.CancelledError):
        await collector.collect()
    assert collector.report["outcome"] == "FAILURE"
    assert collector.report["faults"] == ["cancelled"] and wire.closed and wire.reaped


async def test_collector_rejects_an_unpatched_or_used_transport(fixture, monkeypatch):
    collector, wire, coordinator = fixture()
    monkeypatch.setattr(asyncio, "open_connection", AsyncMock())
    with pytest.raises(
        ValueError, match="fresh socket-blocked HA push fixture required"
    ):
        OfflinePushCollector(coordinator, wire, clock=lambda: 0, sleep=asyncio.sleep)
    with pytest.raises(ValueError, match="socket-blocked TLS fixture required"):
        await collector.collect()
    assert collector.report["outcome"] == "NOT RUN" and wire.counts["connects"] == 0
    await coordinator.async_shutdown()
    await coordinator.client.async_close()


async def test_identical_deliveries_in_one_turn_are_two_applications(fixture):
    async def action(tick, wire, _coordinator):
        if tick == 1:
            for _ in range(2):
                wire.queue.put_nowait(updated((17,) * 20))

    collector, _, _ = fixture(action=action)
    report = await collector.collect()
    assert report["outcome"] == "SUCCESS"
    assert [(r["sequence"], r["at_ms"], r["applied"]) for r in report["updates"]] == [
        (1, 1000, True),
        (2, 1000, True),
    ]


async def test_second_receipt_at_exact_deadline_is_not_credited(fixture):
    async def action(tick, wire, _coordinator):
        if tick in {1, 300}:
            wire.queue.put_nowait(updated((17,) * 20))

    collector, _, _ = fixture(action=action)
    report = await collector.collect()
    assert report["outcome"] == "INCONCLUSIVE" and len(report["updates"]) == 1


async def test_loss_in_same_turn_as_second_application_is_still_failure(fixture):
    async def action(tick, wire, _coordinator):
        if tick in {1, 2}:
            wire.queue.put_nowait(updated((17,) * 20))
        if tick == 2:
            wire.queue.put_nowait(b"")

    collector, wire, _ = fixture(action=action)
    report = await collector.collect()
    assert len(report["updates"]) == 2
    assert report["outcome"] == "FAILURE" and wire.counts["connects"] == 1


async def test_notification_before_initial_application_cannot_prove_the_sequence(
    fixture,
):
    collector, wire, _ = fixture()
    original_write = wire.writer.write

    def write(packet):
        original_write(packet)
        if packet[:1] == b"\x0d":
            wire.queue.put_nowait(updated((17,) * 20))

    wire.writer.write = write
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and "initial" in report["faults"]


async def test_instance_taps_are_restored_and_the_collector_cannot_restart(fixture):
    collector, _, coordinator = fixture()
    receive, publish = (
        coordinator.client._receive_data_updated,
        coordinator.async_set_updated_data,
    )
    await collector.collect()
    assert coordinator.client._receive_data_updated == receive
    assert coordinator.async_set_updated_data == publish
    with pytest.raises(ValueError, match="offline collector already used"):
        await collector.collect()


async def test_a_broken_observation_clock_does_not_discard_the_real_application(
    fixture,
):
    async def action(tick, wire, _coordinator):
        if tick == 1:
            collector.clock = lambda: -1.0
            wire.queue.put_nowait(updated((222,) * 20))

    collector, _, coordinator = fixture(action=action)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and "clock" in report["faults"]
    assert coordinator.data.raw.registers == (222,) * 20


async def test_shutdown_error_still_closes_the_client(fixture, monkeypatch):
    collector, wire, coordinator = fixture()
    original = coordinator.async_shutdown

    async def shutdown():
        await original()
        raise OSError("PRIVATE_PAYLOAD")

    monkeypatch.setattr(coordinator, "async_shutdown", shutdown)
    report = await collector.collect()
    assert report["outcome"] == "FAILURE" and not report["cleanup"]["completed"]
    assert wire.closed and wire.reaped and report["cleanup"]["tasks_reaped"]
