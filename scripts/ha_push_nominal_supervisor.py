"""Nominal host producer. No alternate image, worker or host-HA fallback."""

import io
import json
import tarfile
import time
import uuid
from pathlib import Path

from scripts.ha_push_manual_report import (
    CONFIG,
    canonical,
    digest,
    hex_value,
    integer,
    keys,
    need,
    same,
)
from scripts.ha_push_nominal_guard import clock_base
from scripts.ha_push_runtime_profile import verify as verify_environment
from scripts.ha_session_supervisor import (
    ROOT,
    DeadlineEngine,
    Engine,
    Limits,
    SourceBundle,
    Unavailable,
    verified_config,
)

EXTRA = (
    "ha_push_nominal_guard.py",
    "ha_push_nominal_worker.py",
    "ha_push_nominal_adapter.py",
    "ha_push_nominal_witness.py",
    "ha_push_nominal_proof.py",
    "ha_push_manual_report.py",
)


def now():
    return time.monotonic_ns() // 1_000_000


class NominalBundle(SourceBundle):
    def __init__(self):
        super().__init__(live=True)
        try:
            folder = self.folder / "scripts"
            folder.chmod(0o755)
            for name in EXTRA:
                source = ROOT / "scripts" / name
                need(source.is_file() and not source.is_symlink())
                target = folder / name
                target.write_bytes(source.read_bytes())
                target.chmod(0o444)
            folder.chmod(0o555)
        except BaseException:
            self.close()
            raise


def archive_read(engine, name, filename, maximum):
    try:
        raw = engine.request(
            "GET",
            "/containers/" + name + "/archive?path=/run/hoben/" + filename,
            binary=True,
        )
    except Unavailable as error:
        if str(error) == "http_404":
            return None
        raise
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
        entries = archive.getmembers()
        need(len(entries) == 1 and entries[0].name == filename and entries[0].isfile())
        need(entries[0].size <= maximum)
        data = archive.extractfile(entries[0]).read(maximum + 1)
    value = json.loads(data)
    need(len(data) <= maximum and canonical(value).encode() == data)
    return value


def cgroup_owner(container):
    """Observed membership, bound to the engine's actual PID and container ID."""
    pid, identifier = container["State"]["Pid"], container["Id"]
    need(type(pid) is int and pid > 0)
    hex_value(identifier, 64)
    rows = (Path("/proc") / str(pid) / "cgroup").read_text().splitlines()
    need(len(rows) == 1 and rows[0].startswith("0::/"))
    relative = rows[0][4:]
    components = Path(relative).parts
    need(".." not in components)
    need(identifier in components or "docker-" + identifier + ".scope" in components)
    folder = Path("/sys/fs/cgroup") / relative.lstrip("/")
    need(pid in {int(p) for p in (folder / "cgroup.procs").read_text().split()})
    return folder


def cgroup_facts(folder):
    def events(name):
        return dict(row.split() for row in (folder / name).read_text().splitlines())

    need((folder / "memory.max").read_text().strip() == str(1024**3))
    need((folder / "memory.swap.max").read_text().strip() == "0")
    need((folder / "pids.max").read_text().strip() == "128")
    return {
        "oom_killed": int(events("memory.events")["oom_kill"]) > 0,
        "pids_limited": int(events("pids.events")["max"]) > 0,
    }


def configuration(current, requested, image, image_id, bundle):
    """Project only after checking effective engine/config/mount observations."""
    need(verified_config(current, Limits(), image_id, True, requested))
    environment = verify_environment(image, current, built_image_id=image_id)
    c, h = current["Config"], current["HostConfig"]
    need(c["WorkingDir"] == "/source" and c["AttachStdin"] is True)
    need(c.get("User", "") == "" and c["Cmd"] == ["ha-push-nominal"])
    need(not h.get("Binds") and not h.get("VolumesFrom") and not h.get("Devices"))
    need(not h.get("DeviceRequests") and not h.get("PortBindings"))
    need(h.get("UsernsMode", "") == "" and h.get("IpcMode") == "private")
    mounts = current["Mounts"]
    need(len(mounts) == 2)
    source, private = sorted(mounts, key=lambda m: m["Destination"], reverse=True)
    need(source["Destination"] == "/source" and source["Type"] == "bind")
    need(source["Source"] == str(bundle.folder) and source["RW"] is False)
    need(private["Destination"] == "/run/hoben" and private["Type"] == "volume")
    need(private["RW"] is True)
    return {
        "network": h["NetworkMode"],
        "readonly_rootfs": h["ReadonlyRootfs"],
        "privileged": h["Privileged"],
        "pid_mode": h["PidMode"],
        "cgroupns": h["CgroupnsMode"],
        "memory_bytes": h["Memory"],
        "memory_swap": h["MemorySwap"],
        "pids": h["PidsLimit"],
        "cap_drop": h["CapDrop"],
        "cap_add": sorted(h["CapAdd"], key=lambda v: CONFIG["cap_add"].index(v)),
        "security": h["SecurityOpt"],
        "log_driver": h["LogConfig"]["Type"],
        "environment": environment,
        "mounts": [
            {"type": m["Type"], "target": m["Destination"], "readonly": not m["RW"]}
            for m in (source, private)
        ],
        "tmpfs": h["Tmpfs"],
        "entrypoint": c["Entrypoint"],
        "mode": c["Cmd"][0],
        "working_dir": c["WorkingDir"],
        "network_disabled": c.get("NetworkDisabled", False),
        "stdin": {
            "open": c["OpenStdin"],
            "once": c["StdinOnce"],
            "attached": c["AttachStdin"],
        },
        "limits": dict(CONFIG["limits"]),
    }


def container_config(image_id, bundle):
    return {
        "Image": image_id,
        "Entrypoint": CONFIG["entrypoint"],
        "Cmd": ["ha-push-nominal"],
        "Env": [],
        "WorkingDir": "/source",
        "NetworkDisabled": False,
        "OpenStdin": True,
        "StdinOnce": True,
        "AttachStdin": True,
        "HostConfig": {
            "NetworkMode": "bridge",
            "ReadonlyRootfs": True,
            "Privileged": False,
            "PidMode": "",
            "CgroupnsMode": "private",
            "Memory": 1024**3,
            "MemorySwap": 1024**3,
            "PidsLimit": 128,
            "CapDrop": ["ALL"],
            "CapAdd": ["SETUID", "SETGID", "KILL"],
            "SecurityOpt": ["no-new-privileges"],
            "LogConfig": {"Type": "none"},
            "Tmpfs": CONFIG["tmpfs"],
            "Mounts": [
                {
                    "Type": "bind",
                    "Source": str(bundle.folder),
                    "Target": "/source",
                    "ReadOnly": True,
                },
                {
                    "Type": "volume",
                    "Target": "/run/hoben",
                    "ReadOnly": False,
                    "VolumeOptions": {"NoCopy": True},
                },
            ],
        },
    }


def phase_engine(engine, until, clock):
    """Narrow the original deadline; a blocking call cannot spend the next phase."""
    return DeadlineEngine(engine, until / 1000, lambda: clock() / 1000)


def wait_stopped(engine, identifier, until, clock, sleep):
    bounded = phase_engine(engine, until, clock)
    while clock() < until:
        current = bounded.request("GET", "/containers/" + identifier + "/json")
        state = current["State"]
        need(current["Id"] == identifier)
        need(type(state["Running"]) is bool and type(state["Pid"]) is int)
        if state["Running"] is False and state["Pid"] == 0:
            need(clock() < until)
            return current
        sleep(min(0.02, max(0, (until - clock()) / 1000)))
    raise Unavailable()


def force_stop(engine, identifier, end, clock, sleep):
    """Use only the existing reserve, leaving time for kill, delete and proof."""
    path = "/containers/" + identifier
    try:
        phase_engine(engine, end - 10000, clock).request(
            "POST", path + "/kill?signal=SIGUSR1"
        )
        return wait_stopped(
            engine, identifier, min(end - 10000, clock() + 2000), clock, sleep
        )
    except Exception:
        # Even a lost cooperative response must not suppress the forced attempt.
        try:
            phase_engine(engine, end - 8000, clock).request(
                "POST", path + "/kill?signal=SIGKILL"
            )
        except Exception:
            pass  # Independently inspect even if the signal response was lost.
        return wait_stopped(engine, identifier, end - 6000, clock, sleep)


def remove_container(engine, identifier, end, clock):
    path = "/containers/" + identifier
    try:
        phase_engine(engine, end - 3000, clock).request(
            "DELETE", path + "?force=true&v=true"
        )
    finally:
        # Independent lookup by the observed immutable ID, also on exceptions.
        try:
            engine.request("GET", path + "/json")
        except Unavailable as error:
            need(str(error) == "http_404" and clock() < end)
        else:
            raise Unavailable()


def supervise(
    image_id,
    binding,
    identity,
    *,
    engine=None,
    clock=now,
    sleep=time.sleep,
    cancelled=lambda: False,
):
    """Build ID and binding come from the native parent, never the child."""
    need(
        type(identity) is bytes
        and 0 < len(identity) <= 512
        and identity.endswith(b"\n")
    )
    arm = clock()
    integer(arm)
    keys(binding, {"sha", "run_id", "run_attempt"})
    hex_value(binding["sha"], 40)
    integer(binding["run_id"], 1)
    need(type(binding["run_attempt"]) is int and binding["run_attempt"] == 1)
    end = arm + 360000
    context = {"binding": binding, "arm_ms": arm, "deadline_ms": end}
    engine = DeadlineEngine(
        Engine() if engine is None else engine, end / 1000, lambda: clock() / 1000
    )
    info = engine.request("GET", "/info")
    need(
        info.get("CgroupVersion") == "2"
        and all(info.get(k) is True for k in ("MemoryLimit", "SwapLimit", "PidsLimit"))
    )
    image = engine.request("GET", "/images/" + image_id + "/json")
    name = "hoben-push-" + uuid.uuid4().hex
    bundle = NominalBundle()
    created = attempted = False
    identifier = stopped = None
    result = None
    try:
        config = container_config(image_id, bundle)
        created = True  # clean up even if create's response is lost
        engine.request("POST", "/containers/create?name=" + name, config)
        current = engine.request("GET", "/containers/" + name + "/json")
        hex_value(current["Id"], 64)
        identifier = current["Id"]
        observed_config = configuration(current, config, image, image_id, bundle)
        need(same(observed_config, CONFIG))
        if cancelled():
            return {
                "claim": None,
                "guardian": None,
                "supervisor": dict(
                    context=binding,
                    source_sha=binding["sha"],
                    image_sha256=image_id[7:],
                    arm_ms=arm,
                    deadline_ms=end,
                    config=observed_config,
                    started=False,
                    stopped_ms=None,
                    removed_ms=None,
                    running=False,
                    pid_zero=True,
                    oom_killed=False,
                    pids_limited=False,
                    guardian_sha256=None,
                ),
            }
        archive = io.BytesIO()
        raw = canonical(context).encode()
        with tarfile.open(fileobj=archive, mode="w") as stream:
            item = tarfile.TarInfo("nominal-context.json")
            item.mode, item.size = 0o600, len(raw)
            stream.addfile(item, io.BytesIO(raw))
        engine.request(
            "PUT",
            "/containers/" + name + "/archive?path=/run/hoben",
            archive.getvalue(),
        )
        attempted = True
        engine.request("POST", "/containers/" + name + "/start")
        current = engine.request("GET", "/containers/" + name + "/json")
        need(current["Id"] == identifier and current["State"]["Running"] is True)
        owner = cgroup_owner(current)
        cgroup_facts(owner)
        ready = None
        while clock() < arm + 10000 and not cancelled():
            ready = archive_read(engine, name, "nominal-ready.json", 2048)
            if ready is not None:
                break
            sleep(0.02)
        need(
            same(ready, {"context": context, "clock_base": clock_base()})
            and not cancelled()
        )
        engine.feed(name, identity)
        carrier = None
        receipt_engine = phase_engine(engine, end - 15000, clock)
        while clock() < end - 15000 and not cancelled():
            carrier = archive_read(receipt_engine, name, "receipt.json", 8192)
            if carrier is not None:
                break
            sleep(0.02)
        need(carrier is not None and set(carrier) == {"receipt", "clock_base"})
        need(clock() < end - 15000)
        need(same(carrier["clock_base"], ready["clock_base"]))
        receipt = carrier["receipt"]
        need(set(receipt) == {"schema", "profile", "claim", "guardian"})
        kernel = cgroup_facts(owner)  # guardian holds the owned cgroup until ACK
        phase_engine(engine, end - 12000, clock).request(
            "POST", "/containers/" + identifier + "/kill?signal=SIGUSR2"
        )
        current = wait_stopped(engine, identifier, end - 12000, clock, sleep)
        need(type(current["State"]["OOMKilled"]) is bool)
        stopped = clock()
        supervisor = dict(
            context=binding,
            source_sha=binding["sha"],
            image_sha256=image_id[7:],
            arm_ms=arm,
            deadline_ms=end,
            config=observed_config,
            started=True,
            stopped_ms=stopped,
            removed_ms=None,
            running=current["State"]["Running"],
            pid_zero=current["State"]["Pid"] == 0,
            oom_killed=kernel["oom_killed"] or current["State"]["OOMKilled"],
            pids_limited=kernel["pids_limited"],
            guardian_sha256=digest(receipt),
        )
        result = {
            "claim": receipt["claim"],
            "supervisor": supervisor,
            "guardian": receipt["guardian"],
        }
    finally:
        try:
            if created:
                try:
                    if attempted and stopped is None:
                        force_stop(engine, identifier, end, clock, sleep)
                finally:
                    if identifier is None:
                        # A create response may be lost before an ID was read.
                        # No start was attempted; resolve the owned name if possible.
                        try:
                            current = phase_engine(engine, end - 6000, clock).request(
                                "GET", "/containers/" + name + "/json"
                            )
                            hex_value(current["Id"], 64)
                            identifier = current["Id"]
                        finally:
                            if identifier is None:
                                remove_container(engine, name, end, clock)
                    if identifier is not None:
                        remove_container(engine, identifier, end, clock)
                    if result is not None:
                        result["supervisor"]["removed_ms"] = clock()
        finally:
            bundle.close()
    need(result is not None and clock() < end)
    return result
