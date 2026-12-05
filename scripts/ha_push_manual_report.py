"""Conditional report contract; no admission or I/O in this module.

sources MUST come independently from the native job, host supervisor and PID 1,
never from the candidate report or the child. Validation authenticates none of
those inputs. The dedicated 3B3 route supplies their actual owners separately.
Digests below bind canonical bytes only; they are not signatures or trust roots.
"""

import hashlib
import json
import re

from scripts.ha_push_nominal_proof import validate as validate_local

MAX_BYTES = 16384
MAX_CLAIM_BYTES = 8192
MAX_INTEGER = 2**53 - 1
CONFIG = {
    "network": "bridge",
    "readonly_rootfs": True,
    "privileged": False,
    "pid_mode": "",
    "cgroupns": "private",
    "memory_bytes": 1024**3,
    "memory_swap": 1024**3,
    "pids": 128,
    "cap_drop": ["ALL"],
    "cap_add": ["SETUID", "SETGID", "KILL"],
    "security": ["no-new-privileges"],
    "log_driver": "none",
    "environment": {
        "injected": False,
        "profile": "python-3.14-slim-35caba83-linux-amd64",
        "effective_matches_image": True,
    },
    "mounts": [
        {"type": "bind", "target": "/source", "readonly": True},
        {"type": "volume", "target": "/run/hoben", "readonly": False},
    ],
    "tmpfs": {"/tmp": "rw,noexec,nosuid,size=32m,mode=1777"},
    "entrypoint": ["python", "-I", "/source/scripts/ha_session_guard.py"],
    "mode": "ha-push-nominal",
    "working_dir": "/source",
    "network_disabled": False,
    "stdin": {"open": True, "once": True, "attached": True},
    "limits": {
        "memory_bytes": 1024**3,
        "pids": 128,
        "useful_ms": 300000,
        "process_ms": 360000,
    },
}
WORKER = {
    "argv": [
        "/usr/local/bin/python",
        "-I",
        "/source/scripts/ha_push_nominal_worker.py",
    ],
    "uid": 65534,
    "gid": 65534,
    "cap_eff": 0,
    "no_new_privileges": True,
    "environment_names": ["HA_DEADLINE_NS", "HA_EVIDENCE_FD", "HA_IDENTITY_FD", "PATH"],
}
NATIVE_KEYS = {
    "repository",
    "event",
    "actor",
    "triggering_actor",
    "ref",
    "sha",
    "workflow_sha",
    "run_id",
    "run_attempt",
    "environment",
    "admission_result",
    "collect_result",
}
SUPERVISOR_KEYS = {
    "context",
    "source_sha",
    "image_sha256",
    "arm_ms",
    "deadline_ms",
    "config",
    "started",
    "stopped_ms",
    "removed_ms",
    "running",
    "pid_zero",
    "oom_killed",
    "pids_limited",
    "guardian_sha256",
}
GUARDIAN_KEYS = {
    "context",
    "arm_ms",
    "deadline_ms",
    "worker_deadline_ms",
    "worker",
    "spawn_ms",
    "received_ms",
    "exit_ms",
    "exit_code",
    "reaped",
    "identity_bytes",
    "identity_pipe_closed",
    "report_pipe_closed",
    "claim_sha256",
    "cgroup",
}
TIMING_KEYS = {
    "adapter_start_ms",
    "initial_ms",
    "observation_end_ms",
    "cleanup_end_ms",
    "ha_stop_end_ms",
}
ROOT_KEYS = {
    "schema",
    "scenario",
    "execution",
    "native",
    "supervisor",
    "guardian",
    "budgets",
    "claim",
    "outcome",
}


class InvalidReport(ValueError):
    def __init__(self):
        super().__init__("invalid passive HA push report")


def need(value):
    if not value:
        raise InvalidReport()


def keys(value, names):
    need(type(value) is dict and value.keys() == set(names))


def integer(value, low=0, high=MAX_INTEGER):
    need(type(value) is int and low <= value <= high)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if type(a) is list:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def hex_value(value, count):
    need(type(value) is str and re.fullmatch("[a-f0-9]{" + str(count) + "}", value))


def budget(arm_ms, deadline_ms):
    """Derive from the already armed 360 s ceiling, never from a later now().

    20 s retains the existing guardian termination/reaping reserve. 10 s is an
    explicit passive HA-stop ceiling; another 10 s remains the 3B1 cleanup cap.
    These are design ceilings, not measurements or an armed process watchdog.
    """
    integer(arm_ms)
    integer(deadline_ms)
    need(40000 < deadline_ms - arm_ms <= 360000)
    return {
        "adapter_end_ms": deadline_ms - 30000,
        "collection_end_ms": deadline_ms - 40000,
        "ha_stop_end_ms": deadline_ms - 20000,
        "process_end_ms": deadline_ms,
        "cleanup_ms": 10000,
        "ha_stop_ms": 10000,
        "reaping_ms": 20000,
    }


def native_context(n):
    keys(n, NATIVE_KEYS)
    for name, value in {
        "repository": "Guillaume0385/ha-hoben-community",
        "event": "workflow_dispatch",
        "actor": "Guillaume0385",
        "triggering_actor": "Guillaume0385",
        "ref": "refs/heads/experimental",
        "environment": "hoben-live",
    }.items():
        need(same(n[name], value))
    hex_value(n["sha"], 40)
    need(n["workflow_sha"] == n["sha"])
    integer(n["run_id"], 1)
    need(type(n["run_attempt"]) is int and n["run_attempt"] == 1)
    for name in ("admission_result", "collect_result"):
        need(
            type(n[name]) is str
            and n[name] in {"success", "failure", "cancelled", "skipped"}
        )


def not_run():
    """No admissible execution; no fabricated cleanup or admission facts."""
    return dict(
        schema=1,
        scenario="ha-push-manual-contract",
        execution="passive",
        native=None,
        supervisor=None,
        guardian=None,
        budgets=None,
        claim=None,
        outcome="NOT RUN",
    )


def build(claim, sources):
    """Project only independently supplied facts, conditionally on their origin.

    A missing post-start source is refused. A pre-execution refusal is NOT RUN.
    It does not acquire/verify authority; the native route owns that boundary.
    """
    try:
        return _build(claim, sources)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        raise InvalidReport() from None


def _build(claim, sources):
    keys(sources, {"native", "supervisor", "guardian"})
    n, s, g = (sources[k] for k in ("native", "supervisor", "guardian"))
    if n is None:
        need(s is g is claim is None)
        return not_run()
    native_context(n)
    # Immutable metadata exists before spawn; final job results do not.
    binding = {key: n[key] for key in ("sha", "run_id", "run_attempt")}
    if s is None:
        need(n["collect_result"] == "skipped" and g is claim is None)
        return not_run()
    keys(s, SUPERVISOR_KEYS)
    need(same(s["context"], binding) and s["source_sha"] == n["sha"])
    hex_value(s["image_sha256"], 64)
    need(same(s["config"], CONFIG))
    b = budget(s["arm_ms"], s["deadline_ms"])
    for field in ("started", "running", "pid_zero", "oom_killed", "pids_limited"):
        need(type(s[field]) is bool)
    for field in ("stopped_ms", "removed_ms"):
        if s[field] is not None:
            integer(s[field], s["arm_ms"])
    if not s["started"]:
        need(g is claim is None and s["guardian_sha256"] is None)
        need(
            s["stopped_ms"] is s["removed_ms"] is None
            and not s["running"]
            and s["pid_zero"]
        )
        return not_run()
    need(n["admission_result"] == "success" and n["collect_result"] != "skipped")
    keys(g, GUARDIAN_KEYS)
    need(
        same(g["context"], binding)
        and g["arm_ms"] == s["arm_ms"]
        and g["deadline_ms"] == s["deadline_ms"]
    )
    need(type(g["arm_ms"]) is int and type(g["deadline_ms"]) is int)
    need(same(g["worker"], WORKER))
    integer(g["worker_deadline_ms"])
    need(g["worker_deadline_ms"] == b["ha_stop_end_ms"])
    for field in ("spawn_ms", "received_ms"):
        integer(g[field], s["arm_ms"])
    need(g["spawn_ms"] <= g["received_ms"])
    if g["exit_ms"] is not None:
        integer(g["exit_ms"], g["received_ms"])
    if g["exit_code"] is not None:
        integer(g["exit_code"], 0, 255)
    for field in ("reaped", "identity_pipe_closed", "report_pipe_closed"):
        need(type(g[field]) is bool)
    need(not g["reaped"] or g["exit_ms"] is not None and g["exit_code"] is not None)
    integer(g["identity_bytes"], 1, 512)
    metrics = g["cgroup"]
    keys(metrics, {"memory_bytes", "pids", "swap", "oom_killed", "pids_limited"})
    need(type(metrics["memory_bytes"]) is int and metrics["memory_bytes"] == 1024**3)
    need(type(metrics["pids"]) is int and metrics["pids"] == 128)
    need(type(metrics["swap"]) is int and metrics["swap"] == 0)
    need(type(metrics["oom_killed"]) is type(metrics["pids_limited"]) is bool)
    keys(claim, {"schema", "kind", "adapter_end_ms", "timing", "local"})
    need(
        type(claim["schema"]) is int
        and claim["schema"] == 1
        and claim["kind"] == "owner-observation"
    )
    integer(claim["adapter_end_ms"])
    need(claim["adapter_end_ms"] == b["adapter_end_ms"])
    t, local = claim["timing"], claim["local"]
    keys(t, TIMING_KEYS)
    for field in TIMING_KEYS - {"initial_ms"}:
        integer(t[field], g["spawn_ms"])
    if t["initial_ms"] is not None:
        integer(t["initial_ms"], t["adapter_start_ms"])
        need(t["initial_ms"] <= t["observation_end_ms"])
    need(
        t["adapter_start_ms"]
        <= t["observation_end_ms"]
        <= t["cleanup_end_ms"]
        <= t["ha_stop_end_ms"]
        <= g["received_ms"]
    )
    validate_local(local)
    need(local["started"] is True)
    initial_at = t["initial_ms"]
    need((initial_at is None) == (local["initial"] is None))
    need(
        local["startup_ms"]
        == min(
            10000,
            (initial_at if initial_at is not None else t["observation_end_ms"])
            - t["adapter_start_ms"],
        )
    )
    need(
        local["elapsed_ms"]
        == (
            0
            if initial_at is None
            else min(300000, t["observation_end_ms"] - initial_at)
        )
    )
    need(len(canonical(claim).encode()) <= MAX_CLAIM_BYTES)
    hex_value(g["claim_sha256"], 64)
    need(g["claim_sha256"] == digest(claim))
    hex_value(s["guardian_sha256"], 64)
    receipt = {"schema": 1, "profile": "ha-push-nominal", "claim": claim, "guardian": g}
    need(len(canonical(receipt).encode()) <= 8192)
    need(s["guardian_sha256"] == digest(receipt))
    if g["exit_ms"] is not None and s["stopped_ms"] is not None:
        need(g["exit_ms"] <= s["stopped_ms"])
    if s["stopped_ms"] is not None and s["removed_ms"] is not None:
        need(s["stopped_ms"] <= s["removed_ms"])
    failed = (
        n["collect_result"] != "success"
        or local["outcome"] == "FAILURE"
        or metrics["oom_killed"]
        or metrics["pids_limited"]
        or s["running"]
        or not s["pid_zero"]
        or s["oom_killed"]
        or s["pids_limited"]
        or s["stopped_ms"] is None
        or s["removed_ms"] is None
        or s["removed_ms"] >= b["process_end_ms"]
        or not g["reaped"]
        or g["exit_code"] != 0
        or g["exit_ms"] is None
        or g["exit_ms"] >= b["ha_stop_end_ms"]
        or not g["identity_pipe_closed"]
        or not g["report_pipe_closed"]
        or t["observation_end_ms"] > b["collection_end_ms"]
        or t["cleanup_end_ms"]
        >= min(t["observation_end_ms"] + 10000, b["adapter_end_ms"])
        or t["ha_stop_end_ms"] >= min(t["cleanup_end_ms"] + 10000, b["ha_stop_end_ms"])
    )
    if initial_at is not None:
        failed |= initial_at - t["adapter_start_ms"] >= 10000
        failed |= any(
            initial_at + row["at_ms"]
            >= min(initial_at + 300000, b["collection_end_ms"])
            for row in local["updates"]
        )
    report = dict(
        schema=1,
        scenario="ha-push-manual-contract",
        execution="passive",
        native=n,
        supervisor=s,
        guardian=g,
        budgets=b,
        claim=claim,
        outcome="FAILURE" if failed else local["outcome"],
    )
    need(len(canonical(report).encode()) <= MAX_BYTES)
    return json.loads(canonical(report))


def validate(report, sources):
    keys(report, ROOT_KEYS)
    need(same(report, build(report["claim"], sources)))
    return report


def encode(report, sources):
    return canonical(validate(report, sources))


def parse(text, sources_text):
    """Both inputs canonical/bounded; sources must use a separate trusted channel."""
    try:
        need(type(text) is type(sources_text) is str)
        need(
            len(text.encode()) <= MAX_BYTES and len(sources_text.encode()) <= MAX_BYTES
        )
        report, sources = json.loads(text), json.loads(sources_text)
        need(canonical(report) == text and canonical(sources) == sources_text)
        return validate(report, sources)
    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        UnicodeError,
    ):
        raise InvalidReport() from None
