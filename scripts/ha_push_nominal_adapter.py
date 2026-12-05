"""Isolated #258 HA adapter. No CLI, identity factory or live admission here.

An isolated caller supplies a fresh real push coordinator and an absolute
monotonic deadline. The nominal 3B3 worker uses this adapter; historical workers
do not. Its local report remains offline/unadmitted. Process/HA-stop/reaping
attestations belong to external producers, not these cooperative asyncio waits.
"""

import asyncio
import math
import time

from custom_components.hoben import client as client_module
from custom_components.hoben.client import HobenClient
from custom_components.hoben.coordinator import (
    HobenCoordinatorData,
    HobenDataUpdateCoordinator,
)
from custom_components.hoben.session_observation import SessionObservation
from custom_components.hoben.transport import AsyncTlsTransport
from custom_components.hoben.v4_lifecycle import V4Lifecycle
from custom_components.hoben.v4_session import V4Session
from scripts.ha_push_nominal_proof import FINAL_KEYS, LIMITS, finish
from scripts.ha_push_nominal_witness import PushWitnessCollector


class IsolatedPushAdapter(PushWitnessCollector):
    """One owned session, one initial refresh, passive updates, bounded close.

    The temporary factory tap is process-local like existing isolated campaign
    instrumentation. A conflicting factory is refused before execution. It
    returns exact AsyncTlsTransport instances, delegates their real operations,
    refuses second connections/reads and unsafe writes, and is always restored.
    It must never be installed in a shared/installed HA process.
    """

    def __init__(
        self,
        coordinator,
        *,
        absolute_end,
        clock=time.monotonic,
        sleep=asyncio.sleep,
        absolute_end_ms=None,
    ):
        if (
            type(coordinator) is not HobenDataUpdateCoordinator
            or type(coordinator.client) is not HobenClient
            or not coordinator.client.push_updates_enabled
            or coordinator.client.session_observation != SessionObservation()
            or coordinator.client._lifecycle is not None
            or coordinator.data is not None
            or coordinator.update_interval is not None
            or type(absolute_end) not in (int, float)
            or not math.isfinite(absolute_end)
            or not callable(clock)
            or not callable(sleep)
            or (
                absolute_end_ms is not None
                and (
                    type(absolute_end_ms) is not int
                    or absolute_end_ms / 1000 != absolute_end
                )
            )
        ):
            raise ValueError("fresh isolated push owner and absolute deadline required")
        self.coordinator = coordinator
        super().__init__(
            clock=clock,
            current_sequence=lambda: coordinator.client._push_sequence,
            application_matches=self.application_matches,
        )
        self.absolute_end, self.sleep = absolute_end, sleep
        self.absolute_end_ms = absolute_end_ms
        self.life = self.session = self.transport = self.writer = None
        self.close_completed = self.used = False
        self.close_failed = False
        self.transport_methods = None
        self.counts = dict(
            connects=0, opens=0, reads=0, forbidden=0, tls_policy_verified=False
        )
        self.observation_end = None
        self.timing = {}

    def record_time(self, field, stamp):
        # The nominal wrapper supplies a native integer-ms clock. Keep its
        # original sample, never recover an instant from a truncated duration.
        measured = getattr(self.clock, "last_ms", None)
        if self.absolute_end_ms is not None and (
            type(measured) is not int or measured / 1000 != stamp
        ):
            self.faults.add("clock")
            raise ValueError("native integer clock required")
        self.timing[field] = measured if type(measured) is int else int(stamp * 1000)

    def transport_factory(self):
        """Bind the actual first local owners before their opening operation."""
        if self.transport is not None:
            self.faults.add("witness")
            raise ValueError("second transport refused")
        client = self.coordinator.client
        life = client._lifecycle
        if type(life) is not V4Lifecycle or type(life._session) is not V4Session:
            raise ValueError("session owner refused")
        self.life, self.session = life, life._session
        transport = self.transport = AsyncTlsTransport()
        connect, write, close = transport.connect, transport.write, transport.close
        self.transport_methods = connect, write, close

        async def tracked_connect():
            self.counts["connects"] += 1
            if (
                self.counts["connects"] != 1
                or transport.host != "myhoben.fr"
                or transport.port != 465
            ):
                self.faults.add("witness")
                raise ValueError("connection refused")
            # Exact verified TLS implementation: system CA, hostname and SNI.
            await connect()
            self.writer = transport._writer
            self.counts["tls_policy_verified"] = True

        async def tracked_write(data):
            if data[:1] == b"\x03" and self.counts["opens"] == 0:
                self.counts["opens"] += 1
            elif (
                data == bytes.fromhex("0dffff00000006010404000014")
                and self.counts["reads"] == 0
            ):
                self.counts["reads"] += 1
            elif data != b"\x0b":
                self.counts["forbidden"] = 1
                self.faults.add("witness")
                raise ValueError("non-nominal transmission refused")
            await write(data)

        async def tracked_close():
            try:
                await close()
            except (Exception, asyncio.CancelledError):
                self.close_failed = True
                raise
            self.close_completed = not self.close_failed

        transport.connect, transport.write, transport.close = (
            tracked_connect,
            tracked_write,
            tracked_close,
        )
        return transport

    def application_matches(self, data, raw, state, generation):
        client = self.coordinator.client
        o = client.session_observation
        matches = (
            type(data) is HobenCoordinatorData
            and self.coordinator.data is data
            and data.raw is raw
            and data.state is state
            and client.last_snapshot is raw
            and o.generation == generation == 1
            and self.healthy()
        )
        if matches and self.absolute_end_ms is not None:
            sampled = self.stamp()
            measured = getattr(self.clock, "last_ms", None)
            if type(measured) is not int or measured / 1000 != sampled:
                self.faults.add("clock")
            elif measured >= min(
                self.timing["initial_ms"] + 300000, self.absolute_end_ms - 10000
            ):
                # Preserve the fact of application, but never credit an on-time
                # proof when its post-publication observation is already late.
                self.faults.add("application")
        return matches

    def healthy(self):
        c, client = self.coordinator, self.coordinator.client
        o = client.session_observation
        return (
            self.life is not None
            and client._lifecycle is self.life
            and self.life._session is self.session
            and self.session._transport is self.transport
            and o.attempts == 1
            and o.generation == o.read_generation == 1
            and o.read_sequence == 1
            and o.loss_generation is None
            and o.active
            and not o.stopped
            and not o.cleanup_failed
            and client.data_updated_transport_alive is True
            and c.update_interval is None
        )

    def prepare_receipt(self, generation, item):
        if (
            self.collecting
            and self.observation_end is not None
            and self.stamp() >= self.observation_end
        ):
            return None  # Never credit a receipt at either absolute/relative bound.
        receipt = super().prepare_receipt(generation, item)
        if receipt is not None and self.absolute_end_ms is not None:
            measured = getattr(self.clock, "last_ms", None)
            initial = self.timing["initial_ms"]
            if type(measured) is not int:
                raise ValueError("native integer clock required")
            if measured >= min(initial + 300000, self.absolute_end_ms - 10000):
                return None
            receipt[0]["at_ms"] = measured - initial
        return receipt

    async def collect(self):
        if self.used:
            raise ValueError("isolated adapter already used")
        self.used = True
        start = self.stamp()
        self.record_time("adapter_start_ms", start)
        collection_end = self.absolute_end - LIMITS["cleanup_ms"] / 1000
        if (
            collection_end <= start
            or client_module.AsyncTlsTransport is not AsyncTlsTransport
        ):
            return finish(self.report)  # NOT RUN; no cleanup/execution invented.
        c, client, r = self.coordinator, self.coordinator.client, self.report
        if client.session_observation != SessionObservation() or c.data is not None:
            raise ValueError("fresh isolated push owner required")
        original_receive, original_publish = (
            client._receive_data_updated,
            c.async_set_updated_data,
        )
        factory = self.transport_factory
        client_module.AsyncTlsTransport = factory
        client._receive_data_updated = lambda g, item: self.receive(
            original_receive, g, item
        )
        c.async_set_updated_data = lambda data: self.publish(original_publish, data)
        r.update(started=True, end="error")
        self.collecting = True
        try:
            # Arm once before startup. Initial completion never extends this cap.
            async with asyncio.timeout(collection_end - start):
                async with asyncio.timeout(
                    min(LIMITS["initial_ms"] / 1000, collection_end - start)
                ):
                    await c.async_refresh()
                self.anchor = self.stamp()
                r["startup_ms"] = min(
                    LIMITS["initial_ms"], max(0, int((self.anchor - start) * 1000))
                )
                self.observation_end = min(
                    self.anchor + LIMITS["observation_ms"] / 1000, collection_end
                )
                o = client.session_observation
                applied = (
                    c.last_update_success
                    and type(c.data) is HobenCoordinatorData
                    and c.data.raw is client.last_snapshot
                    and self.healthy()
                )
                if o.read_generation is not None:
                    self.record_time("initial_ms", self.anchor)
                    r["initial"] = dict(
                        generation=o.read_generation,
                        sequence=o.read_sequence,
                        applied=applied,
                    )
                if not applied or self.anchor - start >= LIMITS["initial_ms"] / 1000:
                    self.faults.add("initial")
                while not self.faults:
                    if not self.healthy():
                        self.faults.add(
                            "loss"
                            if not client.data_updated_transport_alive
                            else "witness"
                        )
                        break
                    now = self.stamp()
                    if now > collection_end:
                        self.faults.add("internal")  # Absolute collection cap.
                        break
                    if len(r["updates"]) >= 2:
                        r["end"] = "complete"
                        break
                    if now >= self.observation_end:
                        if now - self.anchor >= LIMITS["observation_ms"] / 1000:
                            r["end"] = "deadline"
                        else:
                            self.faults.add("internal")  # Shortened healthy window.
                        break
                    await self.sleep(min(1, self.observation_end - now))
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
            self.record_time("observation_end_ms", end)
            if self.anchor is None:
                r["startup_ms"] = min(
                    LIMITS["initial_ms"], max(0, int((end - start) * 1000))
                )
            else:
                r["elapsed_ms"] = min(
                    LIMITS["observation_ms"], max(0, int((end - self.anchor) * 1000))
                )
            try:
                cleanup_end = min(end + LIMITS["cleanup_ms"] / 1000, self.absolute_end)
                remaining = cleanup_end - end
                if remaining <= 0:
                    raise TimeoutError
                async with asyncio.timeout(remaining):
                    try:
                        await c.async_shutdown()
                    finally:
                        await client.async_close()
                # The measured return must satisfy the same frozen cap as the wait.
                returned = self.stamp()
                self.record_time("cleanup_end_ms", returned)
                r["cleanup"]["completed"] = returned < cleanup_end
                if not r["cleanup"]["completed"]:
                    self.faults.add("internal")
            except (Exception, asyncio.CancelledError):
                try:
                    self.record_time("cleanup_end_ms", self.stamp())
                except Exception:
                    self.faults.add("clock")
            finally:
                client._receive_data_updated, c.async_set_updated_data = (
                    original_receive,
                    original_publish,
                )
                if client_module.AsyncTlsTransport is factory:
                    client_module.AsyncTlsTransport = AsyncTlsTransport
                else:
                    self.faults.add("witness")
                if self.transport_methods is not None:
                    (
                        self.transport.connect,
                        self.transport.write,
                        self.transport.close,
                    ) = self.transport_methods
            o, s, life, t = (
                client.session_observation,
                self.session,
                self.life,
                self.transport,
            )
            try:
                r["cleanup"].update(
                    client_stopped=o.stopped,
                    session_cleaned=s is not None and s.cleanup_succeeded,
                    tasks_reaped=s is not None
                    and not any(
                        task is not None and not task.done()
                        for task in (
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
                    and t._reader is None
                    and t._writer is None,
                    stream_closed=self.close_completed
                    and self.writer is not None
                    and self.writer.is_closing() is True,
                    loss_free=o.loss_generation is None and o.attempts == 1,
                )
            except Exception:
                r["cleanup"] = dict.fromkeys(r["cleanup"], False)
                self.faults.add("witness")
            r["cleanup"]["completed"] = (
                all(r["cleanup"].values()) and not o.cleanup_failed
            )
            r["wire"], r["faults"] = dict(self.counts), sorted(self.faults)
            if self.faults:
                r["end"] = "error"
            finish(r)
        return r
