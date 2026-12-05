"""Owned /proc observations, not values copied from the worker's JSON."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import ha_push_nominal_guard as guard
from scripts.ha_push_manual_report import WORKER, InvalidReport


@pytest.fixture
def process(tmp_path, monkeypatch):
    root = tmp_path / "process"
    root.mkdir()
    environment = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HA_DEADLINE_NS": "1234560000000",
        "HA_EVIDENCE_FD": "8",
        "HA_IDENTITY_FD": "9",
    }
    status = {
        "Uid": "65534 65534 65534 65534",
        "Gid": "65534 65534 65534 65534",
        "Groups": "",
        "NoNewPrivs": "1",
        "CapEff": "0",
        "CapPrm": "0",
        "CapInh": "0",
        "CapAmb": "0",
    }
    root.joinpath("cmdline").write_bytes(
        b"\0".join(x.encode() for x in WORKER["argv"]) + b"\0"
    )
    root.joinpath("environ").write_bytes(
        b"\0".join((k + "=" + v).encode() for k, v in environment.items()) + b"\0"
    )
    offsets = tmp_path / "offsets"
    offsets.write_text("monotonic 0 0\nboottime 0 0\n")
    root.joinpath("timens_offsets").write_bytes(offsets.read_bytes())

    def path(value):
        if value == "/proc":
            return tmp_path
        if value == "/proc/self/timens_offsets":
            return offsets
        return Path(value)

    root.rename(tmp_path / "123")
    root = tmp_path / "123"
    monkeypatch.setattr(guard, "Path", path)
    transitions = []
    monkeypatch.setattr(
        guard,
        "os",
        SimpleNamespace(
            geteuid=lambda: 0,
            getegid=lambda: 0,
            seteuid=lambda uid: transitions.append(("uid", uid)),
            setegid=lambda gid: transitions.append(("gid", gid)),
        ),
    )

    def observe(changes=None):
        actual = status | dict(changes or {})
        root.joinpath("status").write_text(
            "\n".join(k + ": " + v for k, v in actual.items())
        )
        return guard.process_witness(123, environment)

    return SimpleNamespace(observe=observe, transitions=transitions)


def test_actual_process_facts_are_required_before_identity_release(process):
    assert process.observe() == WORKER
    assert process.transitions == [
        ("gid", 65534),
        ("uid", 65534),
        ("uid", 0),
        ("gid", 0),
    ]


@pytest.mark.parametrize("field", ["CapPrm", "CapInh", "CapAmb"])
def test_effective_zero_is_insufficient_if_privilege_can_be_reactivated(process, field):
    with pytest.raises(InvalidReport):
        process.observe({field: "1"})
