"""Manual route, independent owner transfer and final native results, offline."""

import base64
import copy
import json
import os
import subprocess
from pathlib import Path

import pytest

from scripts import ha_push_nominal_route as route
from scripts.ha_push_manual_report import InvalidReport, canonical
from scripts.ha_push_nominal_proof import InvalidProof
from tests.test_ha_push_manual_report_258 import owners

ROOT = Path(__file__).resolve().parents[1]


def native(folder, job="result", collect="success"):
    event = folder / "event.json"
    event.write_text('{"inputs":{"scenario":"ha-push-nominal"}}')
    return dict(
        PATH=os.environ["PATH"],
        RUNNER_TEMP=str(folder),
        GITHUB_EVENT_PATH=str(event),
        GITHUB_REPOSITORY=route.REPOSITORY,
        GITHUB_ACTIONS="true",
        GITHUB_EVENT_NAME="workflow_dispatch",
        GITHUB_ACTOR="Guillaume0385",
        GITHUB_TRIGGERING_ACTOR="Guillaume0385",
        GITHUB_REF="refs/heads/experimental",
        GITHUB_SHA="a" * 40,
        GITHUB_WORKFLOW_SHA="a" * 40,
        GITHUB_RUN_ID="123",
        GITHUB_RUN_ATTEMPT="1",
        GITHUB_WORKFLOW_REF=route.WORKFLOW,
        GITHUB_JOB=job,
        ADMISSION_RESULT="success",
        COLLECT_RESULT=collect,
        GITHUB_OUTPUT=str(folder / "output"),
        GITHUB_STEP_SUMMARY=str(folder / "summary"),
    )


def owner_records(kind="SUCCESS"):
    claim, sources = owners(kind)
    return {
        "claim": claim,
        "supervisor": sources["supervisor"],
        "guardian": sources["guardian"],
    }


def node(env):
    result = subprocess.run(
        ["node", ".github/scripts/ha-push-manual-route.cjs", "publish"],
        env=env,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert "SYNTHETIC_PRIVATE" not in result.stdout + result.stderr
    return result


@pytest.mark.parametrize(
    "kind,collect,expected",
    [
        ("SUCCESS", "success", "SUCCESS"),
        ("INCONCLUSIVE", "success", "INCONCLUSIVE"),
        ("FAILURE", "success", "FAILURE"),
        ("SUCCESS", "failure", "FAILURE"),
        ("SUCCESS", "cancelled", "FAILURE"),
        (None, "skipped", "NOT RUN"),
    ],
)
def test_collect_owner_channel_to_fresh_result_runner(
    kind, collect, expected, tmp_path
):
    collector, publisher = tmp_path / "collect", tmp_path / "result"
    collector.mkdir()
    publisher.mkdir()
    environment = native(publisher, collect=collect)
    if kind is not None:
        source = collector / "hoben-push-owners"
        source.mkdir()
        source.joinpath("owners.json").write_text(canonical(owner_records(kind)))
        route.prepare(native(collector, "collect"))
        environment["OWNERS_B64"] = (
            collector.joinpath("output").read_text().strip().split("=", 1)[1]
        )
    route.publish(environment)
    result = node(environment)
    report = json.loads((publisher / "hoben-push-published/report.json").read_text())
    assert report["outcome"] == expected and report["execution"] == "passive"
    assert result.returncode == (0 if expected == "SUCCESS" else 1)
    assert expected in publisher.joinpath("summary").read_text()
    if kind is not None:
        assert report["claim"]["local"]["boundary_proven"] is False
        assert report["native"]["collect_result"] == collect


@pytest.mark.parametrize("collect", ["success", "failure", "cancelled"])
def test_missing_receipt_after_possible_execution_cannot_become_not_run(
    collect, tmp_path
):
    env = native(tmp_path, collect=collect)
    with pytest.raises(InvalidReport):
        route.publish(env)
    assert node(env).returncode == 1
    assert "FAILURE" in tmp_path.joinpath("summary").read_text()
    assert "NOT RUN" not in tmp_path.joinpath("summary").read_text()
    assert not tmp_path.joinpath("hoben-push-published/report.json").exists()


@pytest.mark.parametrize(
    "field,bad",
    [
        ("GITHUB_EVENT_NAME", "push"),
        ("GITHUB_ACTOR", "SYNTHETIC_PRIVATE"),
        ("GITHUB_TRIGGERING_ACTOR", "SYNTHETIC_PRIVATE"),
        ("GITHUB_REF", "refs/heads/main"),
        ("GITHUB_WORKFLOW_SHA", "b" * 40),
        ("GITHUB_RUN_ATTEMPT", "2"),
        ("GITHUB_WORKFLOW_REF", "SYNTHETIC_PRIVATE"),
        ("GITHUB_JOB", "other"),
    ],
)
def test_native_route_refuses_before_observation_or_publication(field, bad, tmp_path):
    env = native(tmp_path)
    env[field] = bad
    with pytest.raises(InvalidReport):
        route.native(env, "result")
    assert node(env).returncode == 1
    assert not tmp_path.joinpath("hoben-push-published").exists()


@pytest.mark.parametrize(
    "path",
    [
        (),
        ("claim",),
        ("claim", "timing"),
        ("claim", "local"),
        ("supervisor",),
        ("guardian",),
        ("guardian", "worker"),
        ("guardian", "cgroup"),
    ],
)
def test_no_private_or_unknown_field_can_enter_actions_outputs(path, tmp_path):
    value = owner_records()
    target = value
    for key in path:
        target = target[key]
    target["SYNTHETIC_PRIVATE"] = "SYNTHETIC_PRIVATE"
    with pytest.raises((InvalidReport, InvalidProof)):
        route.owner_projection(
            value, {"sha": "a" * 40, "run_id": 123, "run_attempt": 1}
        )


def test_result_does_not_trust_sources_copied_from_python_candidate(tmp_path):
    env = native(tmp_path)
    env["OWNERS_B64"] = base64.b64encode(canonical(owner_records()).encode()).decode()
    route.publish(env)
    file = tmp_path / "hoben-push-published/report.json"
    candidate = json.loads(file.read_text())
    candidate["native"]["sha"] = "b" * 40
    file.write_text(canonical(candidate))
    assert node(env).returncode == 1


@pytest.mark.parametrize(
    "legacy",
    [
        [],
        {"injected": False, "profile": "unexpected", "effective_matches_image": True},
        {
            "injected": False,
            "profile": "python-3.14-slim-35caba83-linux-amd64",
            "effective_matches_image": False,
        },
    ],
)
def test_environment_projection_requires_the_closed_verified_profile(legacy):
    value = copy.deepcopy(owner_records())
    value["supervisor"]["config"]["environment"] = legacy
    with pytest.raises(InvalidReport):
        route.owner_projection(
            value, {"sha": "a" * 40, "run_id": 123, "run_attempt": 1}
        )
