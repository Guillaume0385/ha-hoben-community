"""Independent synthetic records exercise the closed #258 proof, without HA."""

import copy
import json
from pathlib import Path

import pytest

from scripts.ha_push_nominal_proof import (
    InvalidProof,
    empty,
    encode,
    finish,
    parse,
    validate,
    verdict,
)


def success():
    report = empty()
    report.update(started=True, end="complete", startup_ms=5, elapsed_ms=2000)
    report["wire"].update(connects=1, opens=1, reads=1, tls_policy_verified=True)
    report["initial"] = dict(generation=1, sequence=1, applied=True)
    report["updates"] = [
        dict(generation=1, sequence=i, at_ms=i * 1000, applied=True) for i in (1, 2)
    ]
    report["final"].update(
        attempts=1, generation=1, read_generation=1, read_sequence=1, active=True
    )
    report["cleanup"] = dict.fromkeys(report["cleanup"], True)
    return finish(report)


def test_all_four_verdicts_have_distinct_positive_evidence():
    report = success()
    assert parse(encode(report)) == report and report["outcome"] == "SUCCESS"
    for count in (0, 1):
        report = success()
        report.update(
            end="deadline", elapsed_ms=300000, updates=report["updates"][:count]
        )
        assert finish(report)["outcome"] == "INCONCLUSIVE"
        assert parse(encode(report)) == report
    assert finish(empty())["outcome"] == "NOT RUN"
    report = success()
    report["updates"][1]["applied"] = False
    assert finish(report)["outcome"] == "FAILURE"


@pytest.mark.parametrize("recalculate", [False, True])
def test_deadline_with_two_credited_notifications_is_contradictory(recalculate):
    report = success()
    report.update(end="deadline", elapsed_ms=300000)
    if recalculate:
        report["outcome"] = verdict(report)
    # The collector completes as soon as both applications are witnessed.
    # Recomputing the verdict must not turn this impossible end into valid proof.
    with pytest.raises(InvalidProof):
        validate(report)
    with pytest.raises(InvalidProof):
        parse(json.dumps(report, separators=(",", ":")))
    with pytest.raises(InvalidProof):
        finish(copy.deepcopy(report))
    assert verdict(report) == "FAILURE"


@pytest.mark.parametrize(
    "path,value",
    [
        (("wire", "reads"), 0),
        (("wire", "reads"), 2),
        (("wire", "connects"), 2),
        (("wire", "opens"), 2),
        (("wire", "forbidden"), 1),
        (("wire", "tls_policy_verified"), False),
        (("initial",), None),
        (("initial", "generation"), 2),
        (("initial", "sequence"), 2),
        (("initial", "applied"), False),
        (("updates", 1, "generation"), 2),
        (("updates", 1, "applied"), False),
        (("final", "loss_generation"), 1),
        (("final", "read_sequence"), 2),
        (("final", "read_generation"), 2),
        (("final", "generation"), 2),
        (("final", "attempts"), 2),
        (("final", "active"), False),
        (("final", "stopped"), True),
        (("final", "cleanup_failed"), True),
        (("startup_ms",), 10000),
        (("faults",), ["application"]),
        *[(("cleanup", field), False) for field in empty()["cleanup"]],
    ],
)
def test_an_established_defect_cannot_be_promoted_by_an_outcome_flag(path, value):
    report = success()
    target = report
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(InvalidProof):
        validate(report)
    assert finish(report)["outcome"] == "FAILURE"
    assert parse(encode(report)) == report


@pytest.mark.parametrize("bad", [True, "1", 1.0, None, [], {}])
@pytest.mark.parametrize(
    "path",
    [
        ("wire", "reads"),
        ("initial", "generation"),
        ("updates", 1, "sequence"),
        ("elapsed_ms",),
    ],
)
def test_coercible_or_missing_numbers_are_not_evidence(path, bad):
    report = success()
    target = report
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = bad
    with pytest.raises(InvalidProof):
        validate(report)


def test_replayed_receipt_cannot_count_twice_and_late_receipt_cannot_complete():
    report = success()
    report["updates"][1] = copy.deepcopy(report["updates"][0])
    with pytest.raises(InvalidProof):
        finish(report)
    report = success()
    report["elapsed_ms"] = report["updates"][1]["at_ms"] = 300000
    with pytest.raises(InvalidProof):
        finish(report)


def test_missing_notifications_without_full_healthy_window_cannot_be_inconclusive():
    report = success()
    report["updates"] = []
    assert finish(report)["outcome"] == "FAILURE"
    report.update(end="deadline", elapsed_ms=2000)
    with pytest.raises(InvalidProof):
        finish(report)
    report["elapsed_ms"] = 300000
    assert finish(report)["outcome"] == "INCONCLUSIVE"
    report["cleanup"]["tasks_reaped"] = False
    assert finish(report)["outcome"] == "FAILURE"


def test_unknown_or_private_fields_are_refused_at_every_public_level():
    for path in (
        (),
        ("wire",),
        ("initial",),
        ("updates", 0),
        ("final",),
        ("cleanup",),
        ("limits",),
    ):
        report = success()
        target = report
        for key in path:
            target = target[key]
        target["PRIVATE_PAYLOAD"] = "PRIVATE_PAYLOAD"
        with pytest.raises(InvalidProof, match="^invalid offline HA push proof$"):
            validate(report)


def test_canonical_bounded_encoding_has_no_raw_fallback():
    text = encode(success())
    for malformed in (
        "{}",
        "null",
        "[",
        " " + text,
        "x" * 8193,
        text.replace('"schema":1', '"schema":1,"schema":1'),
        text.replace('"schema":1', '"schema":1.0'),
    ):
        with pytest.raises(InvalidProof, match="^invalid offline HA push proof$"):
            parse(malformed)
    report = success()
    report["execution"] = "live"
    with pytest.raises(InvalidProof):
        validate(report)
    report = empty()
    report["wire"]["reads"] = 1
    with pytest.raises(InvalidProof):
        finish(report)


def test_new_collector_is_fixture_only_and_not_reachable_from_active_paths():
    root = Path(__file__).resolve().parents[1]
    for directory in ("scripts", "custom_components", ".github"):
        for path in (root / directory).rglob("*"):
            if path.suffix in {".py", ".cjs", ".yml", ".yaml"}:
                assert "ha_push_nominal_collector" not in path.read_text()
    assert (
        "subprocess" not in (root / "ha_tests/ha_push_nominal_collector.py").read_text()
    )
    assert json.loads(encode(success()))["boundary_proven"] is False
