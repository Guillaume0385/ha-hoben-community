"""D7 wiring is reviewed separately from the unavailable live continuation proof."""

import asyncio
import copy
import hashlib
import json
import subprocess
from pathlib import Path

import pytest
import yaml

from tests.info_delivery_worker_fixture_186 import run_worker_case
from tests.tls_read_candidate_186 import RESPONSE

ROOT = Path(__file__).resolve().parents[1]
HA_WORKFLOW = ".github/workflows/hoben-ha-manual.yml"
BASE_HA_DIGEST = "f1f27e60304f2f3b44c08e9b88e13064e5e0f80de40f3396d57a84c2f7b02eff"


def previous_ha_source(candidate):
    """Invert only the authorized #258 refusal delta, anchored to exact base bytes."""
    current = (
        "        const allScenarios = {\n"
        "          protocol: ['tls-only', 'session-open', 'read-v4-state', "
        "'session-300', 'session-reconnect'],\n"
        "          ha: ['open-errors', 'cleanup'],\n"
        "        };\n"
        "        const selected = scenario === 'all' ? "
        "(allScenarios[process.env.CAMPAIGN] || []) :"
    )
    previous = (
        "        const selected = scenario === 'all' ? choices.filter("
        "x => x !== 'all' && x !== 'dual-session-observation') :"
    )
    assert candidate.count(current) == 1
    baseline = candidate.replace(current, previous)
    assert hashlib.sha256(baseline.encode()).hexdigest() == BASE_HA_DIGEST
    return baseline


def test_258_ha_yaml_changes_only_the_result_refusal_script():
    # Preserve the A1 delta on its immutable fixture; 3B3's complete authorized
    # delta is independently checked by test_ha_push_workflow_258.py.
    candidate = (ROOT / "tests/fixtures/ha_push_3b3/ha-manual-before.yml").read_text()
    before = yaml.safe_load(previous_ha_source(candidate))
    after = yaml.safe_load(candidate)
    assert (
        before["jobs"]["result"]["steps"][0]["run"]
        != after["jobs"]["result"]["steps"][0]["run"]
    )
    before["jobs"]["result"]["steps"][0]["run"] = after["jobs"]["result"]["steps"][0][
        "run"
    ]
    assert before == after  # Triggers, menus, jobs, native policy and admission.


@pytest.mark.parametrize(
    "mutation",
    [
        "old",
        "pre_3b3",
        "whitespace",
        "trigger",
        "mutex",
        "environment",
        "permissions",
        "admission",
    ],
)
def test_258_exact_ha_pin_refuses_other_sources_even_with_a_rehashed_manifest(mutation):
    manifest = json.loads((ROOT / ".github/info-manual-route.json").read_text())
    sources = {name: (ROOT / name).read_text() for name in manifest["files"]}
    code = """
const fs=require('node:fs'),route=require('./.github/scripts/info-manual-route.cjs');
const v=JSON.parse(fs.readFileSync(0,'utf8'));
try {route.assess(v.manifest,v.sources);process.stdout.write('accepted');}
catch(_){process.exitCode=1;}
"""

    def accepts(candidate_manifest, candidate_sources):
        result = subprocess.run(
            ["node", "-e", code],
            cwd=ROOT,
            input=json.dumps(
                dict(manifest=candidate_manifest, sources=candidate_sources)
            ),
            capture_output=True,
            text=True,
            timeout=5,
        )
        assert result.stderr == ""
        return result.returncode == 0 and result.stdout == "accepted"

    assert accepts(manifest, sources)
    source = sources[HA_WORKFLOW]
    if mutation == "old":
        changed = previous_ha_source(
            (ROOT / "tests/fixtures/ha_push_3b3/ha-manual-before.yml").read_text()
        )
    elif mutation == "pre_3b3":
        changed = (ROOT / "tests/fixtures/ha_push_3b3/ha-manual-before.yml").read_text()
    elif mutation == "whitespace":
        changed = source + "\n"
    else:
        old, new = {
            "trigger": ("  workflow_dispatch:", "  push:"),
            "mutex": ("cancel-in-progress: false", "cancel-in-progress: true"),
            "environment": (
                "environment: hoben-live",
                "environment: hoben-experimental",
            ),
            "permissions": ("permissions: {}", "permissions: {contents: write}"),
            "admission": ("process.exitCode = 1;", "process.exitCode = 0;"),
        }[mutation]
        assert old in source
        changed = source.replace(old, new, 1)
    forged = copy.deepcopy(manifest)
    forged["files"][HA_WORKFLOW] = hashlib.sha256(changed.encode()).hexdigest()
    assert not accepts(forged, sources | {HA_WORKFLOW: changed})


def workflow():
    return yaml.load(
        (ROOT / ".github/workflows/hoben-manual.yml").read_text(),
        Loader=yaml.BaseLoader,
    )


def test_existing_choice_routes_only_to_info_with_secrets_after_admission():
    config = workflow()
    assert config["on"]["workflow_dispatch"]["inputs"]["scenario"]["options"] == [
        "h1h2",
        "session-300",
        "session-reconnect",
        "all",
        "hoben-live",
    ]
    jobs = config["jobs"]
    assert not {"collect-ha", "publish-ha", "result-ha"}.intersection(jobs)
    assert jobs["collect-info"]["environment"] == "hoben-experimental"
    assert int(jobs["collect-info"]["timeout-minutes"]) > 60
    assert jobs["collect"]["timeout-minutes"] == "50"
    assert "selection == 'hoben-live'" in jobs["collect-info"]["if"]
    assert "selection != 'hoben-live'" in jobs["collect"]["if"]
    assert config["concurrency"]["group"] == "hoben-read-only-observation"
    assert config["concurrency"]["cancel-in-progress"] == "false"
    steps = jobs["collect-info"]["steps"]
    capture = next(i for i, step in enumerate(steps) if step.get("id") == "capture")
    assert all("secrets." not in json.dumps(step) for step in steps[:capture])
    assert steps[capture]["if"] == "steps.recheck.outputs.approved == 'true'"
    assert steps[capture]["run"] == "python -I trusted/scripts/launch_info_manual.py"
    assert all("secrets." not in json.dumps(step) for step in steps[capture + 1 :])
    for key in ("publish-info", "result-info"):
        assert "secrets." not in json.dumps(jobs[key])
        assert "environment" not in jobs[key]
    assert "continue-on-error" not in json.dumps(jobs["collect-info"])


def test_d7_route_manifest_binds_sources_and_opaque_candidate_policy():
    manifest = json.loads((ROOT / ".github/info-manual-route.json").read_text())
    assert manifest["limits"] == {
        "observation_ms": 3540000,
        "cleanup_ms": 60000,
        "total_ms": 3600000,
    }
    assert manifest["schema"] == 2
    assert manifest["policy"] == {
        "observation": "continuous_opaque_tls",
        "continuation": "diagnostic_v4_30s_uncorrelated",
        "info_framing": "INCONCLUSIVE",
        "boundary_proven": False,
    }
    for name, digest in manifest["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest


def test_historical_jobs_and_dedicated_ha_workflow_are_identical_to_d7_base():
    # Generated from the exact authorized base 4fdcf03, independent of the
    # manifest. These protected parts must not change to enable Info.
    jobs = workflow()["jobs"]
    historical = {
        name: jobs[name] for name in ("preflight", "collect", "publish", "result")
    }
    # Only the Info source-contract output is added to shared preflight.
    del historical["preflight"]["outputs"]["contract"]
    script = historical["preflight"]["steps"][-1]["with"]["script"]
    # Normalize only the reviewed diagnostic delta, without weakening
    # the historical digest of the other protected steps and jobs.
    new_catch = (
        "}catch(error){\n"
        "  // Only a fixed public category, never an exception or API response.\n"
        "  const category=require('./.github/scripts/manual-hoben-gate.cjs')"
        ".publicFailureCategory(error);\n"
        "  core.setFailed('NOT RUN: manual admission refused; phase='"
        "+category+'.');\n"
        "}"
    )
    old_catch = (
        "}catch(_){core.setFailed('NOT RUN: manual provenance, review, CI, "
        "environment or claim refused.');}"
    )
    assert script.count(new_catch) == 1
    script = script.replace("  core.setOutput('contract',d.contract_digest||'');\n", "")
    historical["preflight"]["steps"][-1]["with"]["script"] = script.replace(
        new_catch, old_catch
    )
    assert hashlib.sha256(
        json.dumps(historical, sort_keys=True).encode()
    ).hexdigest() == (
        "b385c52d37eabba97105ff9fa061f541a786600704abc9169ae3f19ae0c5e656"
    )
    # #258 authorizes only the refusal-script delta, reconstructed against the
    # exact old bytes and checked structurally above. All other D7 jobs stay pinned.
    assert (
        hashlib.sha256(
            (ROOT / ".github/workflows/hoben-ha-manual.yml").read_bytes()
        ).hexdigest()
        == "f33e3d52e586132cbd382f413157ae3940d6f509150471d65d8bfb596db82e32"
    )


def test_live_report_authentication_with_synthetic_github():
    result = subprocess.run(
        ["node", "tests/js/info-manual-live-report.test.cjs"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_gate_report_and_tampering_with_synthetic_github():
    result = subprocess.run(
        ["node", "tests/js/info-manual-route.test.cjs"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("suffix", [b"", b"\x00", b"\x07", b"\xff", b"\x0a", RESPONSE])
def test_actual_read_delivery_cannot_claim_isolated_info_from_its_shape(
    monkeypatch, suffix
):
    # The same byte prefix is compatible with an Info fragment or a coalesced
    # following message. No fixture declaration is supplied by the TLS stream.
    result = asyncio.run(
        run_worker_case(
            monkeypatch,
            adapter=True,
            delivery_layout="unknown",
            replies=(),
            plan=((1000, b"\x0c" + suffix), (1100, b"\x0a"), (1200, RESPONSE)),
        )
    )
    assert result.adapter_report["result"] == "FAILURE"
    assert result.adapter_report["first_error"] == "ambiguous_delivery"
    assert result.wire.requests == result.session.verified_read_sequence == 0
    assert result.factory.calls == result.wire.connect_count == 1
    assert result.wire.closed and result.session.cleanup_succeeded
    assert result.session._rx_task.done()


def test_offline_success_is_not_a_live_attestation(monkeypatch):
    result = asyncio.run(
        run_worker_case(
            monkeypatch,
            adapter=True,
            delivery_layout="isolated_fixture",
            replies=(),
            plan=((1000, b"\x0c"), (1100, b"\x0a"), (1200, RESPONSE)),
        )
    )
    assert result.adapter_report["result"] == "SUCCESS"
    assert result.adapter_report["tls_provenance"] == "not_proven"
    assert result.adapter_report["process_reap"] == "not_proven"
    assert result.adapter_report["mode"] == "offline"
    assert result.adapter_report["boundary_proven"] is False


def test_collect_info_is_only_passed_user_secret():
    """The historic collect campaign stays byte-for-byte under its own contract."""
    jobs = workflow()["jobs"]
    capture = next(
        step for step in jobs["collect-info"]["steps"] if step.get("id") == "capture"
    )
    secret_env = {k: v for k, v in capture["env"].items() if "secrets." in str(v)}
    assert secret_env == {"HOBEN_USER_GUID": "${{ secrets.HOBEN_USER_GUID }}"}
    assert "HOBEN_DEVICE_GUID" not in json.dumps(jobs["collect-info"])
