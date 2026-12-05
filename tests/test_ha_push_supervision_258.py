"""Synthetic host/guardian boundary through the actual nominal supervisor."""

import copy
import io
import json
import tarfile
from types import SimpleNamespace

import pytest

from scripts import ha_push_nominal_supervisor as parent
from scripts.ha_push_manual_report import build
from scripts.ha_session_supervisor import Unavailable
from tests.test_ha_push_manual_report_258 import api_results, owners
from tests.test_ha_push_runtime_profile_258 import inspected as inspected  # noqa: F401
from tests.test_ha_session_sandbox import forbid_network as forbid_network  # noqa: F401
from tests.test_ha_session_sandbox import sandbox_image as sandbox_image  # noqa: F401

DOMAIN = {"clock": "CLOCK_MONOTONIC", "offsets_zero": True, "boot_sha256": "d" * 64}


def tar(value, name):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        entry = tarfile.TarInfo(name)
        entry.size = len(raw)
        archive.addfile(entry, io.BytesIO(raw))
    return output.getvalue()


class Engine:
    def __init__(self, image, fault=None):
        self.image, self.fault = copy.deepcopy(image), fault
        self.calls, self.ms = [], 1000
        self.started = self.stopped = self.deleted = self.fed = False
        self.context = None

    def request(self, method, path, body=None, **kwargs):
        self.calls.append((method, path))
        if path == "/info":
            return dict(
                CgroupVersion="2", MemoryLimit=True, SwapLimit=True, PidsLimit=True
            )
        if path.startswith("/images/"):
            if self.fault == "image":
                self.image["Id"] = "sha256:" + "f" * 64
            return self.image
        if path.startswith("/containers/create"):
            self.config = copy.deepcopy(body)
            return {"Id": "c" * 64}
        if path.endswith("/json"):
            if self.deleted:
                raise Unavailable("http_404")
            c = copy.deepcopy(self.config)
            h = c.pop("HostConfig")
            h.update(IpcMode="private", UsernsMode="")
            c.update(Env=self.image["Config"]["Env"], User="")
            if self.fault == "environment":
                c["Env"] = [*c["Env"], "SYNTHETIC_PRIVATE=hidden"]
            running = self.started and not self.stopped
            return {
                "Id": "c" * 64,
                "Image": self.config["Image"],
                "Config": c,
                "HostConfig": h,
                "State": {
                    "Running": running,
                    "Pid": 123 if running else 0,
                    "OOMKilled": False,
                },
                "Mounts": [
                    {
                        "Type": m["Type"],
                        "Destination": m["Target"],
                        "Source": m.get("Source", "/SYNTHETIC_PRIVATE"),
                        "RW": not m["ReadOnly"],
                    }
                    for m in h["Mounts"]
                ],
            }
        if method == "PUT":
            with tarfile.open(fileobj=io.BytesIO(body)) as archive:
                self.context = json.load(archive.extractfile(archive.getmembers()[0]))
            return None
        if path.endswith("/start"):
            self.started = True
            return None
        if "/archive?" in path:
            if path.endswith("nominal-ready.json"):
                domain = dict(DOMAIN)
                if self.fault == "clock":
                    domain["boot_sha256"] = "e" * 64
                return tar(
                    {"context": self.context, "clock_base": domain},
                    "nominal-ready.json",
                )
            if self.fault == "missing":
                raise Unavailable("http_404")
            claim, source = owners()
            self.ms = 4401
            return tar(
                {
                    "receipt": {
                        "schema": 1,
                        "profile": "ha-push-nominal",
                        "claim": claim,
                        "guardian": source["guardian"],
                    },
                    "clock_base": DOMAIN,
                },
                "receipt.json",
            )
        if "SIGUSR2" in path:
            self.stopped = self.fault != "reaping"
            self.ms = 4500
            return None
        if "SIGUSR1" in path or "SIGKILL" in path:
            self.stopped = True
            return None
        if method == "DELETE":
            if self.fault == "delete":
                raise Unavailable()
            self.deleted = True
            self.ms = 361001 if self.fault == "late" else max(self.ms, 4600)
            return None
        raise AssertionError("Unexpected synthetic engine operation")

    def feed(self, name, payload, **kwargs):
        assert self.started and self.context is not None
        assert payload.endswith(b"\n") and len(payload) <= 512
        self.fed = True

    def sleep(self, _):
        self.ms += 1000


def kernel(folder):
    folder.mkdir()
    for name, value in {
        "memory.max": str(1024**3),
        "memory.swap.max": "0",
        "pids.max": "128",
        "memory.events": "oom_kill 0\n",
        "pids.events": "max 0\n",
    }.items():
        (folder / name).write_text(value)
    return folder


def run(engine, folder, monkeypatch, *, cancelled=lambda: False):
    monkeypatch.setattr(parent, "clock_base", lambda: dict(DOMAIN))
    monkeypatch.setattr(parent, "cgroup_owner", lambda _: folder)
    return parent.supervise(
        engine.image["Id"],
        {"sha": "a" * 40, "run_id": 123, "run_attempt": 1},
        b'{"user_guid":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","device_guid":"00000000000000000000000000000000"}\n',
        engine=engine,
        clock=lambda: engine.ms,
        sleep=engine.sleep,
        cancelled=cancelled,
    )


def test_effective_supervisor_facts_to_both_public_validators(
    inspected, tmp_path, monkeypatch
):
    engine = Engine(inspected[0])
    value = run(engine, kernel(tmp_path / "kernel"), monkeypatch)
    assert engine.started and engine.fed and engine.deleted
    _, sources = owners()
    sources.update(supervisor=value["supervisor"], guardian=value["guardian"])
    report = build(value["claim"], sources)
    assert report["outcome"] == "SUCCESS" and all(api_results(report, sources).values())
    starts = [i for i, (_, p) in enumerate(engine.calls) if p.endswith("/start")]
    assert len(starts) == 1
    assert any(p.endswith("/json") for _, p in engine.calls[: starts[0]])
    assert engine.calls[-1] == ("GET", "/containers/" + "c" * 64 + "/json")


@pytest.mark.parametrize(
    "fault", ["image", "environment", "clock", "missing", "reaping", "delete", "late"]
)
def test_missing_or_unsafe_facts_never_fabricate_success_or_nonexecution(
    inspected, fault, tmp_path, monkeypatch
):
    engine = Engine(inspected[0], fault)
    with pytest.raises((ValueError, Unavailable)):
        run(engine, kernel(tmp_path / "kernel"), monkeypatch)
    assert engine.deleted or fault == "delete"
    if fault in {"image", "environment"}:
        assert not engine.started and not engine.fed
    elif fault == "clock":
        assert engine.started and not engine.fed
    else:
        assert engine.started and engine.fed


def test_independently_proved_prestart_cancellation_preserves_not_run(
    inspected, tmp_path, monkeypatch
):
    engine = Engine(inspected[0])
    value = run(
        engine, kernel(tmp_path / "kernel"), monkeypatch, cancelled=lambda: True
    )
    assert not engine.started and not engine.fed and engine.deleted
    _, sources = owners()
    sources.update(supervisor=value["supervisor"], guardian=None)
    report = build(None, sources)
    assert report["outcome"] == "NOT RUN" and all(api_results(report, sources).values())


def test_manual_entry_to_fresh_runner_uses_separate_owned_sources(
    inspected, tmp_path, monkeypatch
):
    import yaml

    import tests.test_campaign_minimal_admission as admission
    import tests.test_ha_push_nominal_route_258 as publication
    from scripts import ha_push_nominal_route as route
    from tests.test_campaign_consolidation import command

    source, target = tmp_path / "collect", tmp_path / "result"
    source.mkdir()
    target.mkdir()
    workflow = yaml.safe_load(
        publication.ROOT.joinpath(".github/workflows/hoben-ha-manual.yml").read_text()
    )
    monkeypatch.setattr(admission, "workflow", lambda _: workflow)
    gate = tmp_path / "gate"
    gate.mkdir()
    result, outputs, _ = admission.controller(
        "hoben-ha-manual.yml", "admission", admission.context("ha-push-nominal"), gate
    )
    assert result.returncode == 0 and outputs["admitted"] == "true"
    env = publication.native(source, "collect")
    env["HOBEN_USER_GUID"] = "a" * 32
    source.joinpath("hoben-ha-runtime.id").write_text(inspected[2])

    def git_output(argv, **kwargs):
        assert set(kwargs["env"]) == {
            "PATH",
            "GIT_CONFIG_NOSYSTEM",
            "GIT_CONFIG_GLOBAL",
        }
        assert kwargs["timeout"] == 5
        return "a" * 40 + "\n" if argv[1:] == ["rev-parse", "HEAD"] else b""

    def git_run(argv, **kwargs):
        assert argv[0] == "git" and "--no-ext-diff" in argv and "--no-textconv" in argv
        assert "HOBEN_USER_GUID" not in kwargs["env"]
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(
        route,
        "subprocess",
        SimpleNamespace(check_output=git_output, run=git_run, DEVNULL=-3),
    )
    monkeypatch.setattr(
        route, "signal", SimpleNamespace(SIGTERM=15, SIGINT=2, signal=lambda *_: None)
    )
    engine = Engine(inspected[0])
    actual = parent.supervise
    folder = kernel(tmp_path / "kernel")
    monkeypatch.setattr(parent, "clock_base", lambda: dict(DOMAIN))
    monkeypatch.setattr(parent, "cgroup_owner", lambda _: folder)

    def supervise(image, binding, identity, **kwargs):
        assert image == inspected[2] and binding == {
            "sha": "a" * 40,
            "run_id": 123,
            "run_attempt": 1,
        }
        return actual(
            image,
            binding,
            identity,
            engine=engine,
            clock=lambda: engine.ms,
            sleep=engine.sleep,
            **kwargs,
        )

    monkeypatch.setattr(parent, "supervise", supervise)
    capture = next(
        s for s in workflow["jobs"]["collect"]["steps"] if s.get("id") == "capture-push"
    )
    assert capture["run"] == "python -I scripts/ha_push_nominal_route.py collect"
    route.collect(env)
    assert "HOBEN_USER_GUID" not in env and engine.fed and engine.deleted
    route.prepare(env)
    encoded = source.joinpath("output").read_text().strip().split("=", 1)[1]
    result_env = publication.native(target)
    result_env["OWNERS_B64"] = encoded
    step = next(
        s for s in workflow["jobs"]["result"]["steps"] if s.get("id") == "public-push"
    )
    completed = command(step, result_env)
    assert completed.returncode == 0, "synthetic nominal publication refused"
    report = json.loads(target.joinpath("hoben-push-published/report.json").read_text())
    assert report["outcome"] == "SUCCESS" and report["execution"] == "passive"
    assert report["claim"]["local"]["execution"] == "offline"
    assert report["native"]["collect_result"] == "success"
