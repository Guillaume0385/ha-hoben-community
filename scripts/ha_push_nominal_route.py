"""Fixed manual nominal route. Ordinary CI tests inject owners, never run main."""

import base64
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.ha_push_manual_report import (  # noqa: E402
    CONFIG,
    GUARDIAN_KEYS,
    SUPERVISOR_KEYS,
    TIMING_KEYS,
    WORKER,
    build,
    canonical,
    digest,
    encode,
    hex_value,
    integer,
    keys,
    need,
    same,
)
from scripts.ha_push_nominal_proof import validate as local  # noqa: E402

REPOSITORY = "Guillaume0385/ha-hoben-community"
WORKFLOW = REPOSITORY + "/.github/workflows/hoben-ha-manual.yml@refs/heads/experimental"
RECIPE = {
    "Dockerfile": "82d6c87f1a6a9ef687a5282c0a12797b7b432cc3122d5bdba338c152395004a6",
    "requirements.txt": (
        "4de60bcfb4e1ebf885ee3aff8d0d81f65ba7c9d0a5dfd01485743e04ae4f0b44"
    ),
}


def native(source, job):
    for name, value in {
        "GITHUB_REPOSITORY": REPOSITORY,
        "GITHUB_ACTIONS": "true",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_ACTOR": "Guillaume0385",
        "GITHUB_TRIGGERING_ACTOR": "Guillaume0385",
        "GITHUB_REF": "refs/heads/experimental",
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_WORKFLOW_REF": WORKFLOW,
        "GITHUB_JOB": job,
    }.items():
        need(source.get(name) == value)
    sha = source["GITHUB_SHA"]
    hex_value(sha, 40)
    need(source.get("GITHUB_WORKFLOW_SHA") == sha)
    need(re.fullmatch("[1-9][0-9]{0,14}", source["GITHUB_RUN_ID"]) is not None)
    event = read_json(
        Path(source["GITHUB_EVENT_PATH"]), 256 * 1024, canonical_only=False
    )
    need(event.get("inputs") == {"scenario": "ha-push-nominal"})
    return {"sha": sha, "run_id": int(source["GITHUB_RUN_ID"]), "run_attempt": 1}


def read_json(path, maximum, *, canonical_only=True):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= maximum)
    raw = path.read_bytes()
    result = json.loads(raw)
    if canonical_only:
        need(canonical(result).encode() == raw)
    return result


def owner_projection(value, binding):
    """Expurgate before Actions outputs; do not invent a final native job result."""
    keys(value, {"claim", "supervisor", "guardian"})
    c, s, g = (value[k] for k in ("claim", "supervisor", "guardian"))
    if c is None or g is None:
        need(c is g is None)
        keys(s, SUPERVISOR_KEYS)
        need(same(s["context"], binding) and s["source_sha"] == binding["sha"])
        need(same(s["config"], CONFIG))
        hex_value(s["image_sha256"], 64)
        integer(s["arm_ms"])
        integer(s["deadline_ms"], s["arm_ms"] + 40001, s["arm_ms"] + 360000)
        need(
            all(
                s[k] is False
                for k in ("started", "running", "oom_killed", "pids_limited")
            )
        )
        need(
            s["pid_zero"] is True
            and s["stopped_ms"] is s["removed_ms"] is s["guardian_sha256"] is None
        )
        return value
    keys(c, {"schema", "kind", "adapter_end_ms", "timing", "local"})
    need(
        type(c["schema"]) is int
        and c["schema"] == 1
        and c["kind"] == "owner-observation"
    )
    integer(c["adapter_end_ms"])
    keys(c["timing"], TIMING_KEYS)
    for k, v in c["timing"].items():
        if k != "initial_ms" or v is not None:
            integer(v)
    local(c["local"])
    keys(s, SUPERVISOR_KEYS)
    keys(g, GUARDIAN_KEYS)
    need(same(s["context"], binding) and same(g["context"], binding))
    need(s["source_sha"] == binding["sha"] and same(s["config"], CONFIG))
    need(same(g["worker"], WORKER))
    for record, bools, nullable, excluded in (
        (
            s,
            {"started", "running", "pid_zero", "oom_killed", "pids_limited"},
            {"stopped_ms", "removed_ms"},
            {"context", "source_sha", "image_sha256", "config", "guardian_sha256"},
        ),
        (
            g,
            {"reaped", "identity_pipe_closed", "report_pipe_closed"},
            {"exit_ms", "exit_code"},
            {"context", "worker", "claim_sha256", "cgroup"},
        ),
    ):
        for k, v in record.items():
            if k in bools:
                need(type(v) is bool)
            elif k not in excluded and not (k in nullable and v is None):
                integer(v)
    keys(g["cgroup"], {"memory_bytes", "pids", "swap", "oom_killed", "pids_limited"})
    for k, v in g["cgroup"].items():
        if k in {"oom_killed", "pids_limited"}:
            need(type(v) is bool)
        else:
            integer(v)
    for checksum in (s["image_sha256"], s["guardian_sha256"], g["claim_sha256"]):
        hex_value(checksum, 64)
    need(g["claim_sha256"] == digest(c))
    need(
        s["guardian_sha256"]
        == digest(dict(schema=1, profile="ha-push-nominal", claim=c, guardian=g))
    )
    need(len(canonical(value).encode()) <= 16384)
    return value


def collect(source):
    from scripts.ha_push_nominal_supervisor import supervise
    from scripts.run_campaign import identity

    binding = native(source, "collect")
    # The fixed secret-free workflow builds this IID file from this exact checkout.
    # No input, child receipt or arbitrary ID can choose another runtime.
    git_env = {
        "PATH": "/usr/bin:/bin",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
    }
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
        env=git_env,
        timeout=5,
    ).strip()
    need(head == binding["sha"])
    need(
        subprocess.run(
            [
                "git",
                "-c",
                "core.fsmonitor=false",
                "diff",
                "--no-ext-diff",
                "--no-textconv",
                "--quiet",
                "HEAD",
                "--",
            ],
            cwd=ROOT,
            env=git_env,
            timeout=5,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode
        == 0
    )
    need(
        subprocess.check_output(
            [
                "git",
                "-c",
                "core.fsmonitor=false",
                "status",
                "--porcelain",
                "--untracked-files=all",
            ],
            cwd=ROOT,
            env=git_env,
            timeout=5,
        )
        == b""
    )
    for name, expected in RECIPE.items():
        path = ROOT / "scripts/ha_session_runtime" / name
        need(path.is_file() and not path.is_symlink())
        need(hashlib.sha256(path.read_bytes()).hexdigest() == expected)
    image_file = Path(source["RUNNER_TEMP"]) / "hoben-ha-runtime.id"
    need(
        image_file.is_file()
        and not image_file.is_symlink()
        and image_file.stat().st_size <= 72
    )
    image = image_file.read_text().strip()
    need(re.fullmatch("sha256:[a-f0-9]{64}", image) is not None)
    folder = Path(source["RUNNER_TEMP"]) / "hoben-push-owners"
    folder.mkdir(mode=0o700)
    private = identity(source)
    payload = json.dumps(private, separators=(",", ":")).encode() + b"\n"
    stopped = [False]
    signal.signal(signal.SIGTERM, lambda *_: stopped.__setitem__(0, True))
    signal.signal(signal.SIGINT, lambda *_: stopped.__setitem__(0, True))
    owners = supervise(image, binding, payload, cancelled=lambda: stopped[0])
    owner_projection(owners, binding)
    with (folder / "owners.json").open("x") as output:
        os.chmod(output.fileno(), 0o600)
        output.write(canonical(owners))


def prepare(source):
    binding = native(source, "collect")
    owners = read_json(
        Path(source["RUNNER_TEMP"]) / "hoben-push-owners/owners.json", 16384
    )
    owner_projection(owners, binding)
    raw = base64.b64encode(canonical(owners).encode()).decode("ascii")
    with open(source["GITHUB_OUTPUT"], "a") as output:
        output.write("owners_b64=" + raw + "\n")


def publish(source):
    binding = native(source, "result")
    n = dict(
        repository=REPOSITORY,
        event="workflow_dispatch",
        actor="Guillaume0385",
        triggering_actor="Guillaume0385",
        ref="refs/heads/experimental",
        **binding,
        workflow_sha=binding["sha"],
        environment="hoben-live",
        admission_result=source["ADMISSION_RESULT"],
        collect_result=source["COLLECT_RESULT"],
    )
    raw = source.get("OWNERS_B64", "")
    need(len(raw) <= 22000)
    owners = None
    if raw:
        data = base64.b64decode(raw, validate=True)
        need(base64.b64encode(data).decode() == raw and len(data) <= 16384)
        owners = json.loads(data)
        need(canonical(owners).encode() == data)
        owner_projection(owners, binding)
    sources = {
        "native": n,
        "supervisor": None if owners is None else owners["supervisor"],
        "guardian": None if owners is None else owners["guardian"],
    }
    report = build(None if owners is None else owners["claim"], sources)
    folder = Path(source["RUNNER_TEMP"]) / "hoben-push-published"
    folder.mkdir(mode=0o700)
    for name, text in (
        ("report.json", encode(report, sources)),
        ("sources.json", canonical(sources)),
    ):
        with (folder / name).open("x") as output:
            os.chmod(output.fileno(), 0o600)
            output.write(text)


def main():
    try:
        need(len(sys.argv) == 2 and sys.argv[1] in {"collect", "prepare", "publish"})
        {"collect": collect, "prepare": prepare, "publish": publish}[sys.argv[1]](
            os.environ
        )
        return 0
    except BaseException:
        os.write(2, b"::error::nominal_report_refused\n")
        return 1


if __name__ == "__main__":
    os._exit(main())
