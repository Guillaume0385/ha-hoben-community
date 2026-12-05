"""Fixed private nominal HA worker; only PID 1 owns its input/output pipes."""

import asyncio
import json
import os
import signal
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class MillisecondClock:
    """CLOCK_MONOTONIC, sampled as integer milliseconds at each observation."""

    def __init__(self):
        self.last_ms = time.monotonic_ns() // 1_000_000

    def __call__(self):
        self.last_ms = time.monotonic_ns() // 1_000_000
        return self.last_ms / 1000


async def collect(identity, worker_end_ms, *, clock=None, sleep=asyncio.sleep):
    """Fresh private HA; injectable time/streams are used only by offline tests."""
    from homeassistant.config_entries import ConfigEntries, ConfigEntry
    from homeassistant.core import HomeAssistant

    from custom_components.hoben.client import HobenClient
    from custom_components.hoben.coordinator import HobenDataUpdateCoordinator
    from scripts.ha_push_nominal_adapter import IsolatedPushAdapter
    from scripts.ha_push_nominal_proof import finish

    clock = MillisecondClock() if clock is None else clock
    task = asyncio.current_task()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, task.cancel)
    with tempfile.TemporaryDirectory() as folder:
        hass = HomeAssistant(folder)
        hass.config_entries = ConfigEntries(hass, {})
        entry = ConfigEntry(
            version=1,
            minor_version=1,
            domain="hoben",
            data=identity,
            options={},
            source="user",
            title="Hoben nominal validation",
            unique_id=None,
            discovery_keys={},
            subentries_data=[],
        )
        hass.config_entries._entries[entry.entry_id] = entry
        client = HobenClient(
            identity["user_guid"],
            identity["device_guid"],
            max_attempts=1,
            ha_reconnect=True,
            push_updates=True,
        )
        coordinator = HobenDataUpdateCoordinator(hass, entry, client)
        adapter = IsolatedPushAdapter(
            coordinator,
            absolute_end=(worker_end_ms - 10000) / 1000,
            absolute_end_ms=worker_end_ms - 10000,
            clock=clock,
            sleep=sleep,
        )
        try:
            try:
                await adapter.collect()
            except asyncio.CancelledError:
                pass  # the local proof retains cancellation and cleanup facts
        finally:
            clock()
            stop_end = min(
                adapter.timing.get("cleanup_end_ms", clock.last_ms) + 10000,
                worker_end_ms,
            )
            async with asyncio.timeout(max(0, (stop_end - clock.last_ms) / 1000)):
                await client.async_close()
                await hass.async_stop(force=True)
            clock()
            if clock.last_ms >= stop_end:
                raise TimeoutError
        timing = dict(adapter.timing)
        timing.setdefault("initial_ms", None)
        timing["ha_stop_end_ms"] = clock.last_ms
        local = adapter.report
        # Derive durations from the actual integer samples, not vice versa.
        initial = timing["initial_ms"]
        local["startup_ms"] = min(
            10000,
            (initial if initial is not None else timing["observation_end_ms"])
            - timing["adapter_start_ms"],
        )
        local["elapsed_ms"] = (
            0
            if initial is None
            else min(300000, timing["observation_end_ms"] - initial)
        )
        finish(local)
        return dict(
            schema=1,
            kind="owner-observation",
            adapter_end_ms=worker_end_ms - 10000,
            timing=timing,
            local=local,
        )


def main():
    if len(sys.argv) != 1 or os.getuid() != 65534 or os.getgid() != 65534:
        return 1
    status = dict(
        line.split(":", 1)
        for line in Path("/proc/self/status").read_text().splitlines()
        if ":" in line
    )
    if int(status["CapEff"], 16) or status["NoNewPrivs"].strip() != "1":
        return 1
    if os.access("/sys/fs/cgroup/cgroup.procs", os.W_OK):
        return 1
    deadline = int(os.environ["HA_DEADLINE_NS"])
    if deadline % 1_000_000 or time.monotonic_ns() >= deadline:
        return 1
    with os.fdopen(int(os.environ.pop("HA_IDENTITY_FD")), "rb") as pipe:
        raw = pipe.read(513)
    if not 0 < len(raw) <= 512:
        return 1
    identity = json.loads(raw)
    if type(identity) is not dict or set(identity) != {"user_guid", "device_guid"}:
        return 1
    claim = asyncio.run(collect(identity, deadline // 1_000_000))
    data = json.dumps(
        claim, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    if len(data) > 8192:
        return 1
    return 0 if os.write(int(os.environ["HA_EVIDENCE_FD"]), data) == len(data) else 1


if __name__ == "__main__":
    try:
        os._exit(main())
    except BaseException:
        os._exit(1)
