"""Fixture-only #258 observer. No CLI, credentials, live factory or workflow.

The actual TLS adapter/client/coordinator run over OfflineWire's in-memory
streams. Required clock/sleep are synthetic. Passive instance taps delegate
unchanged and retain no payload in the report. They are removed after cleanup.
"""

import asyncio
import math
import ssl
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from custom_components.hoben import client as client_module
from custom_components.hoben.client import HobenClient
from custom_components.hoben.coordinator import (
    HobenCoordinatorData,
    HobenDataUpdateCoordinator,
)
from custom_components.hoben.session_observation import SessionObservation
from custom_components.hoben.transport import AsyncTlsTransport
from scripts.ha_push_nominal_proof import FINAL_KEYS, LIMITS, MAX_UPDATES, empty, finish


class OfflineWire:
    """A test peer below the real verified-TLS adapter, never a socket."""

    def __init__(self, opening, response):
        self.opening, self.response = opening, response
        self.queue = asyncio.Queue()
        self.counts = dict(
            connects=0, opens=0, reads=0, forbidden=0, tls_policy_verified=False
        )
        self.closed = self.reaped = False
        self.connect_error = self.close_error = None
        self.reader = SimpleNamespace(read=self.read)
        self.writer = SimpleNamespace(
            write=self.write,
            drain=AsyncMock(),
            close=self.close,
            wait_closed=self.wait_closed,
            transport=SimpleNamespace(abort=Mock()),
        )

    async def connect(self, host, port, **options):
        self.counts["connects"] += 1
        context = options.get("ssl")
        self.counts["tls_policy_verified"] = (
            host == "myhoben.fr"
            and port == 465
            and options.get("server_hostname") == "myhoben.fr"
            and type(context) is ssl.SSLContext
            and context.check_hostname
            and context.verify_mode == ssl.CERT_REQUIRED
        )
        if not self.counts["tls_policy_verified"] or self.counts["connects"] != 1:
            raise OSError("synthetic connection refused")
        if self.connect_error is not None:
            raise self.connect_error
        return self.reader, self.writer

    def write(self, packet):
        if packet[:1] == b"\x03":
            self.counts["opens"] += 1
            if self.opening is not None:
                self.queue.put_nowait(self.opening)
        elif packet == bytes.fromhex("0dffff00000006010404000014"):
            self.counts["reads"] += 1
            if self.response is not None:
                self.queue.put_nowait(self.response)
        elif packet != b"\x0b":
            self.counts["forbidden"] += 1
            raise OSError("synthetic write refused")

    async def read(self, _size):
        item = await self.queue.get()
        if isinstance(item, Exception):
            raise item
        return item

    def close(self):
        self.closed = True

    async def wait_closed(self):
        if self.close_error is not None:
            raise self.close_error
        self.reaped = True


class OfflinePushCollector:
    """One initial refresh, passive notifications and fixed absolute deadlines.

    A receipt's (generation, sequence) is the existing local owner witness,
    never a server identifier or a hash of household values. Application is
    observed synchronously even when HA suppresses equal-value listeners.
    """

    def __init__(self, coordinator, wire, *, clock, sleep):
        if (
            type(wire) is not OfflineWire
            or asyncio.open_connection != wire.connect
            or client_module.AsyncTlsTransport is not AsyncTlsTransport
            or type(coordinator) is not HobenDataUpdateCoordinator
            or type(coordinator.client) is not HobenClient
            or coordinator.client.push_updates_enabled is not True
            or coordinator.client.session_observation != SessionObservation()
            or coordinator.data is not None
            or wire.counts["connects"]
            or not callable(clock)
            or not callable(sleep)
        ):
            raise ValueError("fresh socket-blocked HA push fixture required")
        self.coordinator, self.wire = coordinator, wire
        self.clock, self.sleep = clock, sleep
        self.report, self.faults = empty(), set()
        self.anchor = self.last = self.pending = self.session = None
        self.transport = None
        self.collecting = False

    def stamp(self):
        value = self.clock()
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or (self.last is not None and value < self.last)
        ):
            self.faults.add("clock")
            raise ValueError("invalid synthetic clock")
        self.last = value
        return value

    def prepare_receipt(self, generation, item):
        """Prepare metadata only; a broken tap must still delegate delivery."""
        if not self.collecting:
            return None
        if self.anchor is None:
            self.faults.add("initial")
            return None
        sequence, raw, state, _tick, _instant = item
        updates = self.report["updates"]
        if type(sequence) is int and sequence <= len(updates):
            return None  # A replay is not another receipt.
        if (
            type(sequence) is not int
            or sequence != len(updates) + 1
            or sequence > MAX_UPDATES
        ):
            self.faults.add("witness")
            return None
        elapsed = int((self.stamp() - self.anchor) * 1000)
        if elapsed >= LIMITS["observation_ms"]:
            return None
        row = dict(
            generation=generation, sequence=sequence, at_ms=elapsed, applied=False
        )
        return row, raw, state

    def receive(self, original, generation, item):
        """Observe a valid owner callback; never replace parsing or delivery."""
        try:
            pending = self.prepare_receipt(generation, item)
        except Exception:
            self.faults.add("witness")
            pending = None
        if pending is None:
            return original(generation, item)
        self.pending = pending
        try:
            result = original(generation, item)
            try:
                row, _raw, _state = pending
                if self.coordinator.client._push_sequence != row["sequence"]:
                    self.faults.add("witness")
                self.report["updates"].append(row)
                if not row["applied"]:
                    self.faults.add("application")
            except Exception:
                self.faults.add("witness")
            return result
        finally:
            self.pending = None

    def publish(self, original, data):
        result = original(data)
        try:
            if self.pending is not None:
                row, raw, state = self.pending
                obs = self.coordinator.client.session_observation
                row["applied"] = (
                    type(data) is HobenCoordinatorData
                    and self.coordinator.data is data
                    and data.raw is raw
                    and data.state is state
                    and self.coordinator.client.last_snapshot is raw
                    and obs.generation == row["generation"] == 1
                    and obs.active
                    and not obs.stopped
                    and not obs.cleanup_failed
                )
        except Exception:
            self.faults.add("witness")
        return result

    def healthy(self):
        client = self.coordinator.client
        o = client.session_observation
        return (
            o.attempts == 1
            and o.generation == o.read_generation == 1
            and o.read_sequence == 1
            and o.loss_generation is None
            and o.active
            and not o.stopped
            and not o.cleanup_failed
            and client.data_updated_transport_alive is True
            and self.coordinator.update_interval is None
        )

    async def collect(self):
        if self.report["started"]:
            raise ValueError("offline collector already used")
        if (
            asyncio.open_connection != self.wire.connect
            or client_module.AsyncTlsTransport is not AsyncTlsTransport
        ):
            raise ValueError("socket-blocked TLS fixture required")
        start = self.stamp()
        c, client, r = self.coordinator, self.coordinator.client, self.report
        original_receive, original_publish = (
            client._receive_data_updated,
            c.async_set_updated_data,
        )
        client._receive_data_updated = lambda g, item: self.receive(
            original_receive, g, item
        )
        c.async_set_updated_data = lambda data: self.publish(original_publish, data)
        r.update(started=True, end="error")
        self.collecting = True
        try:
            async with asyncio.timeout(
                (LIMITS["initial_ms"] + LIMITS["observation_ms"]) / 1000
            ):
                async with asyncio.timeout(LIMITS["initial_ms"] / 1000):
                    await c.async_refresh()
                r["startup_ms"] = min(
                    LIMITS["initial_ms"], int((self.stamp() - start) * 1000)
                )
                self.anchor = self.stamp()
                self.session = (
                    client._lifecycle._session
                    if client._lifecycle is not None
                    else None
                )
                self.transport = (
                    self.session._transport if self.session is not None else None
                )
                o = client.session_observation
                applied = (
                    c.last_update_success
                    and type(c.data) is HobenCoordinatorData
                    and c.data.raw is client.last_snapshot
                    and self.healthy()
                )
                if o.read_generation is not None:
                    r["initial"] = dict(
                        generation=o.read_generation,
                        sequence=o.read_sequence,
                        applied=applied,
                    )
                if not applied:
                    self.faults.add("initial")
                while not self.faults:
                    if not self.healthy():
                        self.faults.add(
                            "loss"
                            if not client.data_updated_transport_alive
                            else "witness"
                        )
                        break
                    if len(r["updates"]) >= 2:
                        r["end"] = "complete"
                        break
                    elapsed = self.stamp() - self.anchor
                    if elapsed >= LIMITS["observation_ms"] / 1000:
                        r["end"] = "deadline"
                        break
                    # Only local evidence is sampled. No refresh/read/probe or
                    # retry is made during this observation window.
                    await self.sleep(min(1, LIMITS["observation_ms"] / 1000 - elapsed))
        except asyncio.CancelledError:
            self.faults.add("cancelled")
            raise
        except TimeoutError:
            self.faults.add("initial" if self.anchor is None else "internal")
        except Exception:
            self.faults.add("internal")
        finally:
            self.collecting = False
            final = client.session_observation
            r["final"] = {key: getattr(final, key) for key in FINAL_KEYS}
            try:
                end = self.stamp()
            except Exception:
                end = self.last if self.last is not None else start
            if self.anchor is None:
                r["startup_ms"] = min(
                    LIMITS["initial_ms"], max(0, int((end - start) * 1000))
                )
            else:
                r["elapsed_ms"] = min(
                    LIMITS["observation_ms"], max(0, int((end - self.anchor) * 1000))
                )
                # Last sleep may have delivered a callback at this exact tick.
                if r["updates"]:
                    r["elapsed_ms"] = max(r["elapsed_ms"], r["updates"][-1]["at_ms"])
            try:
                async with asyncio.timeout(LIMITS["cleanup_ms"] / 1000):
                    try:
                        await c.async_shutdown()
                    finally:
                        await client.async_close()
                r["cleanup"]["completed"] = True
            except (Exception, asyncio.CancelledError):
                pass
            finally:
                client._receive_data_updated, c.async_set_updated_data = (
                    original_receive,
                    original_publish,
                )
            o, s = client.session_observation, self.session
            life = client._lifecycle
            r["cleanup"].update(
                client_stopped=o.stopped,
                session_cleaned=s is not None and s.cleanup_succeeded,
                tasks_reaped=s is not None
                and not any(
                    t is not None and not t.done()
                    for t in (
                        s._rx_task,
                        s._opening_task,
                        s._data_updated.task,
                        life._task,
                        life._read_retry_task,
                    )
                )
                and not s._operations
                and not s._tx_operations
                and s._pending_read is None
                and client._active_operation is None
                and c._recovery_read_task is None,
                transport_detached=s is not None
                and s._transport is None
                and self.transport._reader is None
                and self.transport._writer is None,
                stream_closed=self.wire.closed and self.wire.reaped,
                loss_free=o.loss_generation is None and o.attempts == 1,
            )
            r["cleanup"]["completed"] = (
                all(r["cleanup"].values()) and not o.cleanup_failed
            )
            r["wire"] = dict(self.wire.counts)
            r["faults"] = sorted(self.faults)
            if self.faults:
                r["end"] = "error"
            finish(r)
        return r
