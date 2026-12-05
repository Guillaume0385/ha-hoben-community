"""Nominal PID-1 producer, independent of the unprivileged HA claim."""

import hashlib
import json
import os
import selectors
import signal
import subprocess
import time
from pathlib import Path

from scripts.ha_push_manual_report import WORKER, canonical, digest, need
from scripts.ha_push_nominal_proof import validate as validate_local
from scripts.ha_session_guard import metrics


def now():
    return time.monotonic_ns() // 1_000_000


def clock_base():
    """Private kernel facts; never exported in the public report."""
    need(
        time.get_clock_info("monotonic").implementation
        == "clock_gettime(CLOCK_MONOTONIC)"
    )
    offsets = Path("/proc/self/timens_offsets").read_text().splitlines()
    need(
        [row.split() for row in offsets]
        == [["monotonic", "0", "0"], ["boottime", "0", "0"]]
    )
    boot = Path("/proc/sys/kernel/random/boot_id").read_bytes()
    need(len(boot) == 37)
    return {
        "clock": "CLOCK_MONOTONIC",
        "offsets_zero": True,
        "boot_sha256": hashlib.sha256(boot).hexdigest(),
    }


def process_witness(pid, expected_environment):
    """Read the process actually owned by Popen before releasing its identity."""
    root = Path("/proc") / str(pid)
    status = dict(
        line.split(":", 1)
        for line in (root / "status").read_text().splitlines()
        if ":" in line
    )
    uid, gid = (
        [int(v) for v in status["Uid"].split()],
        [int(v) for v in status["Gid"].split()],
    )
    need(uid == gid == [65534] * 4)
    need(status["Groups"].split() == [])
    need(int(status["CapEff"], 16) == 0 and status["NoNewPrivs"].strip() == "1")
    need(all(int(status[field], 16) == 0 for field in ("CapPrm", "CapInh", "CapAmb")))
    argv = (root / "cmdline").read_bytes().split(b"\0")
    need(argv[-1] == b"")
    argv = [v.decode("ascii") for v in argv[:-1]]
    need(argv == WORKER["argv"])
    # Existing SETUID/SETGID capabilities suffice for an owned child's /proc.
    # Real/saved UID remain 0; no capability or permission is added. The child
    # cannot signal/ptrace PID 1 during this synchronous effective-UID switch.
    old_uid, old_gid = os.geteuid(), os.getegid()
    try:
        os.setegid(65534)
        os.seteuid(65534)
        raw = (root / "environ").read_bytes().split(b"\0")
        offsets = (root / "timens_offsets").read_bytes()
    finally:
        os.seteuid(old_uid)
        os.setegid(old_gid)
    need(offsets == Path("/proc/self/timens_offsets").read_bytes())
    need(raw[-1] == b"" and len(raw) == 5)
    env = {}
    for item in raw[:-1]:
        name, value = item.decode("ascii").split("=", 1)
        need(name not in env)
        env[name] = value
    need(env == expected_environment)
    return dict(
        argv=argv,
        uid=uid[0],
        gid=gid[0],
        cap_eff=0,
        no_new_privileges=True,
        environment_names=sorted(env),
    )


def main():
    need(os.getpid() == 1 and os.getuid() == 0)
    folder = Path("/run/hoben")
    folder.chmod(0o700)
    raw = (folder / "nominal-context.json").read_bytes()
    need(len(raw) <= 1024)
    context = json.loads(raw)
    need(set(context) == {"binding", "arm_ms", "deadline_ms"})
    need(canonical(context).encode() == raw)
    arm, end = context["arm_ms"], context["deadline_ms"]
    need(type(arm) is type(end) is int and 40000 < end - arm <= 360000)
    need(arm <= now() < end - 40000)
    domain = clock_base()
    worker_end = end - 20000
    stopping, released = [False], [False]
    signal.signal(signal.SIGUSR1, lambda *_: stopping.__setitem__(0, True))
    signal.signal(signal.SIGTERM, lambda *_: stopping.__setitem__(0, True))
    signal.signal(signal.SIGUSR2, lambda *_: released.__setitem__(0, True))
    observed = metrics()
    need(
        observed["memory_bytes"] == 1024**3
        and observed["pids"] == 128
        and observed["swap"] == 0
    )
    ready = canonical({"context": context, "clock_base": domain}).encode()
    with (folder / "nominal-ready.json").open("xb") as stream:
        os.chmod(stream.fileno(), 0o600)
        stream.write(ready)
    private = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(0, selectors.EVENT_READ)
        while now() < min(end - 40000, arm + 10000) and not stopping[0]:
            if selector.select(0.02):
                chunk = os.read(0, 513 - len(private))
                private.extend(chunk)
                if private.endswith(b"\n") or not chunk:
                    break
                need(len(private) <= 512)
    need(0 < len(private) <= 512 and private.endswith(b"\n") and not stopping[0])
    identity_bytes = len(private)
    value = json.loads(private)
    need(type(value) is dict and set(value) == {"user_guid", "device_guid"})
    need(json.dumps(value, separators=(",", ":")).encode() + b"\n" == private)
    identity_r, identity_w = os.pipe()
    report_r, report_w = os.pipe()
    process = None
    claim = receipt = None
    try:
        environment = {
            "PATH": "/usr/local/bin:/usr/bin:/bin",
            "HA_DEADLINE_NS": str(worker_end * 1_000_000),
            "HA_EVIDENCE_FD": str(report_w),
            "HA_IDENTITY_FD": str(identity_r),
        }
        spawn = now()
        process = subprocess.Popen(
            WORKER["argv"],
            env=environment,
            pass_fds=(identity_r, report_w),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            user=65534,
            group=65534,
            extra_groups=[],
            start_new_session=True,
        )
        worker = process_witness(process.pid, environment)
        need(now() < worker_end and not stopping[0])
        # The worker cannot read an identity until its effective /proc facts match.
        need(os.write(identity_w, private) == len(private))
        os.close(identity_w)
        identity_w = None
        private.clear()
        os.close(identity_r)
        identity_r = None
        os.close(report_w)
        report_w = None
        os.set_blocking(report_r, False)
        data, eof = bytearray(), False
        with selectors.DefaultSelector() as selector:
            selector.register(report_r, selectors.EVENT_READ)
            while now() < worker_end and not stopping[0]:
                if not eof and selector.select(0.02):
                    chunk = os.read(report_r, 8193 - len(data))
                    data.extend(chunk)
                    need(len(data) <= 8192)
                    if not chunk:
                        eof = True
                        selector.unregister(report_r)
                if eof and process.poll() is not None:
                    break
            need(eof and data and process.poll() is not None)
        received = now()
        claim = json.loads(data)
        need(canonical(claim).encode() == data)
        need(set(claim) == {"schema", "kind", "adapter_end_ms", "timing", "local"})
        validate_local(claim["local"])
        exit_code = process.wait(timeout=max(0.001, (worker_end - now()) / 1000))
        exited = now()
        observed = metrics()
        guardian = dict(
            context=context["binding"],
            arm_ms=arm,
            deadline_ms=end,
            worker_deadline_ms=worker_end,
            worker=worker,
            spawn_ms=spawn,
            received_ms=received,
            exit_ms=exited,
            exit_code=exit_code,
            reaped=True,
            identity_bytes=identity_bytes,
            identity_pipe_closed=identity_w is None,
            report_pipe_closed=eof,
            claim_sha256=digest(claim),
            cgroup=observed,
        )
        receipt = dict(
            schema=1, profile="ha-push-nominal", claim=claim, guardian=guardian
        )
    finally:
        if process is not None:
            if process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    process.wait(
                        timeout=max(0.001, min(10, (end - 1500 - now()) / 1000))
                    )
                except subprocess.TimeoutExpired:
                    pass
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=max(0.001, (end - 1500 - now()) / 1000))
        for fd in (identity_r, identity_w, report_r, report_w):
            if fd is not None:
                os.close(fd)
        private.clear()
    need(receipt is not None and now() < end - 1500)
    data = canonical({"receipt": receipt, "clock_base": domain}).encode()
    need(len(data) <= 8192)
    temporary = folder / "receipt.pending"
    with temporary.open("xb") as stream:
        os.chmod(stream.fileno(), 0o600)
        stream.write(data)
    os.replace(temporary, folder / "receipt.json")
    # Keep the owned cgroup present for the host's independent final inspection.
    while not released[0] and now() < end - 1000:
        time.sleep(0.02)
    return 0
