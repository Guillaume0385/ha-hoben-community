"""Independent literal synthetic owner records, never acquired native authority."""

import ast
import copy
import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from scripts.ha_push_manual_report import (
    InvalidReport,
    budget,
    build,
    encode,
    parse,
    validate,
)
from scripts.ha_push_nominal_proof import finish
from tests.test_ha_push_nominal_proof_258 import success

ROOT = Path(__file__).resolve().parents[1]


def text(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def checksum(value):
    return hashlib.sha256(text(value).encode()).hexdigest()


def rehash(claim, sources):
    # Checksums are deliberately recomputable, not authentication/signatures.
    sources["guardian"]["claim_sha256"] = checksum(claim)
    sources["supervisor"]["guardian_sha256"] = checksum(
        {
            "schema": 1,
            "profile": "ha-push-nominal",
            "claim": claim,
            "guardian": sources["guardian"],
        }
    )


def owners(kind="SUCCESS"):
    native = {
        "repository": "Guillaume0385/ha-hoben-community",
        "event": "workflow_dispatch",
        "actor": "Guillaume0385",
        "triggering_actor": "Guillaume0385",
        "ref": "refs/heads/experimental",
        "sha": "a" * 40,
        "workflow_sha": "a" * 40,
        "run_id": 123,
        "run_attempt": 1,
        "environment": "hoben-live",
        "admission_result": "success",
        "collect_result": "success",
    }
    config = {
        "network": "bridge",
        "readonly_rootfs": True,
        "privileged": False,
        "pid_mode": "",
        "cgroupns": "private",
        "memory_bytes": 1073741824,
        "memory_swap": 1073741824,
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
            "memory_bytes": 1073741824,
            "pids": 128,
            "useful_ms": 300000,
            "process_ms": 360000,
        },
    }
    local = success()
    observation_end = 4005
    if kind == "INCONCLUSIVE":
        local.update(end="deadline", elapsed_ms=300000, updates=[])
        finish(local)
        observation_end = 302005
    if kind == "FAILURE":
        local["cleanup"]["completed"] = False
        finish(local)
    claim = {
        "schema": 1,
        "kind": "owner-observation",
        "adapter_end_ms": 331000,
        "timing": {
            "adapter_start_ms": 2000,
            "initial_ms": 2005,
            "observation_end_ms": observation_end,
            "cleanup_end_ms": observation_end + 95,
            "ha_stop_end_ms": observation_end + 195,
        },
        "local": local,
    }
    guardian = {
        "context": {"sha": "a" * 40, "run_id": 123, "run_attempt": 1},
        "arm_ms": 1000,
        "deadline_ms": 361000,
        "worker_deadline_ms": 341000,
        "worker": {
            "argv": [
                "/usr/local/bin/python",
                "-I",
                "/source/scripts/ha_push_nominal_worker.py",
            ],
            "uid": 65534,
            "gid": 65534,
            "cap_eff": 0,
            "no_new_privileges": True,
            "environment_names": [
                "HA_DEADLINE_NS",
                "HA_EVIDENCE_FD",
                "HA_IDENTITY_FD",
                "PATH",
            ],
        },
        "spawn_ms": 1900,
        "received_ms": observation_end + 295,
        "exit_ms": observation_end + 395,
        "exit_code": 0,
        "reaped": True,
        "identity_bytes": 128,
        "identity_pipe_closed": True,
        "report_pipe_closed": True,
        "claim_sha256": "0" * 64,
        "cgroup": {
            "memory_bytes": 1073741824,
            "pids": 128,
            "swap": 0,
            "oom_killed": False,
            "pids_limited": False,
        },
    }
    supervisor = {
        "context": {"sha": "a" * 40, "run_id": 123, "run_attempt": 1},
        "source_sha": "a" * 40,
        "image_sha256": "b" * 64,
        "arm_ms": 1000,
        "deadline_ms": 361000,
        "config": config,
        "started": True,
        "stopped_ms": observation_end + 495,
        "removed_ms": observation_end + 595,
        "running": False,
        "pid_zero": True,
        "oom_killed": False,
        "pids_limited": False,
        "guardian_sha256": "0" * 64,
    }
    sources = {"native": native, "supervisor": supervisor, "guardian": guardian}
    rehash(claim, sources)
    return claim, sources


def golden(claim, sources, outcome):
    # Expected projection is specified here, not obtained from either builder.
    return {
        "schema": 1,
        "scenario": "ha-push-manual-contract",
        "execution": "passive",
        "native": sources["native"],
        "supervisor": sources["supervisor"],
        "guardian": sources["guardian"],
        "budgets": {
            "adapter_end_ms": 331000,
            "collection_end_ms": 321000,
            "ha_stop_end_ms": 341000,
            "process_end_ms": 361000,
            "cleanup_ms": 10000,
            "ha_stop_ms": 10000,
            "reaping_ms": 20000,
        },
        "claim": claim,
        "outcome": outcome,
    }


def node_cases(cases):
    program = r"""
const Module=require('node:module'),load=Module._load;
Module._load=function(n,...a){
 if(/^(node:)?(fs|http|https|net|tls|dns|child_process)$/.test(n))
   throw Error('forbidden I/O');
 return load.call(this,n,...a);};
const p=require('./.github/scripts/ha-push-manual-report.cjs');let data='';
process.stdin.on('data',d=>data+=d);process.stdin.on('end',()=>{
 const out=JSON.parse(data).map(c=>{try{
   const r=c.buildOnly
     ?p.build(JSON.parse(c.report).claim,JSON.parse(c.sources))
     :p.parse(c.report,c.sources);
   const s=JSON.parse(c.sources);
   return {accepted:true,report:p.encode(p.build(r.claim,s),s)};
 }catch(e){return {accepted:false,error:e.message};}});
 process.stdout.write(JSON.stringify(out));});
"""
    result = subprocess.run(
        ["node", "-e", program],
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        cwd=ROOT,
        check=True,
        timeout=20,
    )
    assert not result.stderr
    return json.loads(result.stdout)


def agrees(cases):
    expected = []
    for case in cases:
        try:
            report = parse(case["report"], case["sources"])
        except InvalidReport as error:
            expected.append({"accepted": False, "error": str(error)})
        else:
            expected.append({"accepted": True, "report": text(report)})
    assert node_cases(cases) == expected
    return [r["accepted"] for r in expected]


@pytest.mark.parametrize("outcome", ["SUCCESS", "INCONCLUSIVE", "FAILURE", "NOT RUN"])
def test_golden_conditional_projection_in_both_independent_implementations(outcome):
    if outcome == "NOT RUN":
        sources = {"native": None, "supervisor": None, "guardian": None}
        claim = None
        report = {
            "schema": 1,
            "scenario": "ha-push-manual-contract",
            "execution": "passive",
            "native": None,
            "supervisor": None,
            "guardian": None,
            "budgets": None,
            "claim": None,
            "outcome": "NOT RUN",
        }
    else:
        claim, sources = owners(outcome)
        report = golden(claim, sources, outcome)
    assert build(claim, sources) == report
    assert validate(report, sources) == report and encode(report, sources) == text(
        report
    )
    assert agrees([{"report": text(report), "sources": text(sources)}]) == [True]


def test_full_healthy_window_with_one_notification_is_also_inconclusive():
    claim, sources = owners("INCONCLUSIVE")
    claim["local"]["updates"] = success()["updates"][:1]
    finish(claim["local"])
    rehash(claim, sources)
    report = golden(claim, sources, "INCONCLUSIVE")
    assert build(claim, sources) == report
    assert agrees([{"report": text(report), "sources": text(sources)}]) == [True]


@pytest.mark.parametrize("role", ["native", "supervisor", "guardian"])
def test_candidate_copies_cannot_substitute_for_missing_owner_inputs(role):
    claim, sources = owners()
    report = golden(claim, copy.deepcopy(sources), "SUCCESS")
    sources[role] = None
    assert agrees([{"report": text(report), "sources": text(sources)}]) == [False]
    with pytest.raises(InvalidReport):
        validate(report, None)


@pytest.mark.parametrize("collect_result", ["success", "failure", "cancelled"])
def test_pre_execution_refusals_have_no_fabricated_positive_facts(collect_result):
    claim, sources = owners()
    sources["native"]["collect_result"] = collect_result
    sources["supervisor"].update(
        started=False, stopped_ms=None, removed_ms=None, guardian_sha256=None
    )
    sources["guardian"] = None
    report = build(None, sources)
    assert report["outcome"] == "NOT RUN" and report["claim"] is None
    assert agrees([{"report": text(report), "sources": text(sources)}]) == [True]
    with pytest.raises(InvalidReport):
        build(claim, sources)


def test_bare_offline_or_relabelled_data_never_grants_admission():
    _, sources = owners()
    cases = []
    for live in (False, True):
        raw = success()
        if live:
            raw.update(execution="live", boundary_proven=True)
        with pytest.raises(InvalidReport):
            build(raw, sources)
        cases.append({"report": text(raw), "sources": text(sources)})
    claim, sources = owners()
    report = golden(claim, sources, "SUCCESS")
    report["execution"] = "live"
    cases.append({"report": text(report), "sources": text(sources)})
    assert agrees(cases) == [False] * len(cases)


def shift_tail(claim, sources, observation=None, cleanup=None, ha_stop=None):
    t = claim["timing"]
    if observation is not None:
        t["observation_end_ms"] = observation
        claim["local"]["elapsed_ms"] = min(300000, observation - t["initial_ms"])
        finish(claim["local"])
    t["cleanup_end_ms"] = (
        cleanup if cleanup is not None else t["observation_end_ms"] + 95
    )
    t["ha_stop_end_ms"] = ha_stop if ha_stop is not None else t["cleanup_end_ms"] + 100
    g, s = sources["guardian"], sources["supervisor"]
    g.update(received_ms=t["ha_stop_end_ms"] + 100, exit_ms=t["ha_stop_end_ms"] + 200)
    s.update(stopped_ms=g["exit_ms"] + 100, removed_ms=g["exit_ms"] + 200)


@pytest.mark.parametrize(
    "defect",
    [
        "initial",
        "collection",
        "cleanup",
        "ha_stop",
        "worker_end",
        "process_end",
        "running",
        "not_reaped",
        "identity_pipe",
        "report_pipe",
        "oom",
        "pids",
        "guardian_oom",
        "guardian_pids",
        "job_failure",
        "local_loss",
        "not_applied",
    ],
)
def test_measured_defects_are_failure_and_cannot_be_promoted(defect):
    claim, sources = owners()
    t, local, s, g = (
        claim["timing"],
        claim["local"],
        sources["supervisor"],
        sources["guardian"],
    )
    if defect == "initial":
        t["initial_ms"] = t["adapter_start_ms"] + 10000
        local["startup_ms"] = 10000
        shift_tail(claim, sources, observation=t["initial_ms"] + 2000)
    elif defect == "collection":
        shift_tail(claim, sources, observation=321001)
    elif defect == "cleanup":
        shift_tail(claim, sources, cleanup=t["observation_end_ms"] + 10000)
    elif defect == "ha_stop":
        shift_tail(claim, sources, ha_stop=t["cleanup_end_ms"] + 10000)
    elif defect == "worker_end":
        g["exit_ms"] = 341000
        s.update(stopped_ms=341100, removed_ms=341200)
    elif defect == "process_end":
        s["removed_ms"] = 361000
    elif defect == "running":
        s.update(running=True, pid_zero=False, stopped_ms=None, removed_ms=None)
    elif defect == "not_reaped":
        g.update(reaped=False, exit_ms=None, exit_code=None)
    elif defect in {"identity_pipe", "report_pipe"}:
        g[defect + "_closed"] = False
    elif defect in {"oom", "pids"}:
        s["oom_killed" if defect == "oom" else "pids_limited"] = True
    elif defect in {"guardian_oom", "guardian_pids"}:
        g["cgroup"]["oom_killed" if defect == "guardian_oom" else "pids_limited"] = True
    elif defect == "job_failure":
        sources["native"]["collect_result"] = "failure"
    elif defect == "local_loss":
        local["final"]["loss_generation"] = 1
        finish(local)
    elif defect == "not_applied":
        local["updates"][1]["applied"] = False
        finish(local)
    rehash(claim, sources)
    report = golden(claim, sources, "FAILURE")
    assert build(claim, sources) == report
    promoted = copy.deepcopy(report)
    promoted["outcome"] = "SUCCESS"
    assert agrees(
        [{"report": text(r), "sources": text(sources)} for r in (report, promoted)]
    ) == [True, False]


@pytest.mark.parametrize(
    "attack",
    [
        "native_sha",
        "source_sha",
        "guardian_context",
        "arm_reset",
        "deadline_reset",
        "adapter_deadline",
        "worker_deadline",
        "claim_digest",
        "guardian_digest",
        "approval_missing",
        "private_env",
        "privileged",
        "root_uid",
        "wrong_worker",
        "mount_writable",
        "unbounded_memory",
        "free_error",
        "private_data",
        "replay",
        "late_update",
        "deadline_two",
        "unknown_local",
        "boolean_count",
    ],
)
def test_hostile_or_unbound_attestations_are_rejected_even_after_rehash(attack):
    claim, sources = owners()
    s, g, local = sources["supervisor"], sources["guardian"], claim["local"]
    if attack == "native_sha":
        sources["native"]["sha"] = "c" * 40
    elif attack == "source_sha":
        s["source_sha"] = "c" * 40
    elif attack == "guardian_context":
        g["context"]["run_id"] += 1
    elif attack == "arm_reset":
        g["arm_ms"] += 1000
    elif attack == "deadline_reset":
        g["deadline_ms"] += 1000
    elif attack == "adapter_deadline":
        claim["adapter_end_ms"] += 1000
    elif attack == "worker_deadline":
        g["worker_deadline_ms"] += 1000
    elif attack == "approval_missing":
        sources["native"]["admission_result"] = "failure"
    elif attack == "private_env":
        g["worker"]["environment_names"].append("HOBEN_USER_GUID")
    elif attack == "privileged":
        s["config"]["privileged"] = True
    elif attack == "root_uid":
        g["worker"]["uid"] = 0
    elif attack == "wrong_worker":
        g["worker"]["argv"][-1] = "/tmp/PRIVATE_PAYLOAD"
    elif attack == "mount_writable":
        s["config"]["mounts"][0]["readonly"] = False
    elif attack == "unbounded_memory":
        s["config"]["memory_bytes"] *= 2
    elif attack == "free_error":
        g["error"] = "PRIVATE_PAYLOAD"
    elif attack == "private_data":
        claim["GUID"] = "PRIVATE_PAYLOAD"
    elif attack == "replay":
        local["updates"][1] = copy.deepcopy(local["updates"][0])
    elif attack == "late_update":
        local["updates"][1]["at_ms"] = 300000
    elif attack == "deadline_two":
        local.update(end="deadline", elapsed_ms=300000)
    elif attack == "unknown_local":
        local["payload"] = "PRIVATE_PAYLOAD"
    elif attack == "boolean_count":
        local["wire"]["connects"] = True
    rehash(claim, sources)
    if attack == "claim_digest":
        g["claim_sha256"] = "c" * 64
        s["guardian_sha256"] = checksum(
            {"schema": 1, "profile": "ha-push-nominal", "claim": claim, "guardian": g}
        )
    if attack == "guardian_digest":
        s["guardian_sha256"] = "c" * 64
    report = golden(claim, sources, "SUCCESS")
    assert agrees([{"report": text(report), "sources": text(sources)}]) == [False]


def test_canonical_closed_bounded_inputs_match_for_both_languages():
    claim, sources = owners()
    report = golden(claim, sources, "SUCCESS")
    raw, external = text(report), text(sources)
    cases = []
    for bad in (
        "null",
        "[]",
        "{}",
        " " + raw,
        raw.replace('"schema":1', '"schema":1,"schema":1', 1),
        raw.replace('"schema":1', '"schema":1.0', 1),
        "x" * 16385,
    ):
        cases.append({"report": bad, "sources": external})
    for bad in (
        "null",
        "{}",
        " " + external,
        external.replace('"run_id":123', '"run_id":123.0', 1),
        "x" * 16385,
    ):
        cases.append({"report": raw, "sources": bad})
    for path in (
        (),
        ("supervisor",),
        ("supervisor", "config"),
        ("guardian",),
        ("claim",),
        ("claim", "timing"),
        ("budgets",),
    ):
        candidate = copy.deepcopy(report)
        target = candidate
        for k in path:
            target = target[k]
        target["PRIVATE_PAYLOAD"] = "PRIVATE_PAYLOAD"
        cases.append({"report": text(candidate), "sources": external})
    assert agrees(cases) == [False] * len(cases)
    for start, end in ((1000, 361000), (1000, 321000)):
        assert budget(start, end)["process_end_ms"] == end
    for start, end in ((True, 361000), (1000, 361001), (1000, 41000)):
        with pytest.raises(InvalidReport):
            budget(start, end)


def test_passive_contracts_are_only_used_by_the_dedicated_nominal_route():
    from scripts.ha_session_supervisor import SourceBundle

    py = ROOT / "scripts/ha_push_manual_report.py"
    js = ROOT / ".github/scripts/ha-push-manual-report.cjs"
    nominal = {
        ROOT / "scripts" / (name + ".py")
        for name in (
            "ha_push_nominal_guard",
            "ha_push_nominal_supervisor",
            "ha_push_nominal_route",
        )
    } | {ROOT / ".github/scripts/ha-push-manual-route.cjs"}
    for directory in ("scripts", "custom_components", ".github"):
        for path in (ROOT / directory).rglob("*"):
            if (
                path.suffix in {".py", ".cjs", ".yml", ".yaml"}
                and path not in {py, js} | nominal
            ):
                assert "ha_push_manual_report" not in path.read_text()
                assert "ha-push-manual-report" not in path.read_text()
    tree = ast.parse(py.read_text())
    assert all(
        isinstance(
            n, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.FunctionDef, ast.Assign)
        )
        or isinstance(n, ast.Expr)
        and isinstance(n.value, ast.Constant)
        for n in tree.body
    )
    assert "require.main" not in js.read_text() and "process.env" not in js.read_text()
    assert (ROOT / "scripts/ha_push_nominal_worker.py").is_file()
    for live, campaign in ((False, False), (True, False), (True, True)):
        bundle = SourceBundle(live=live, campaign=campaign)
        try:
            assert not (bundle.folder / py.relative_to(ROOT)).exists()
            assert not (bundle.folder / js.relative_to(ROOT)).exists()
            assert not (bundle.folder / "scripts/ha_push_nominal_worker.py").exists()
        finally:
            bundle.close()


@pytest.mark.parametrize("admission_result", ["success", "failure"])
def test_native_skipped_collection_has_no_admissible_execution(admission_result):
    _, sources = owners()
    sources["native"].update(
        admission_result=admission_result, collect_result="skipped"
    )
    sources.update(supervisor=None, guardian=None)
    report = build(None, sources)
    assert report["outcome"] == "NOT RUN"
    assert agrees([{"report": text(report), "sources": text(sources)}]) == [True]


def test_every_mandatory_external_field_is_required_and_metrics_are_effective():
    claim, sources = owners()
    report = golden(claim, copy.deepcopy(sources), "SUCCESS")
    cases = []
    for role in sources:
        for field in sources[role]:
            candidate = copy.deepcopy(sources)
            del candidate[role][field]
            cases.append({"report": text(report), "sources": text(candidate)})
    for field in sources["guardian"]["cgroup"]:
        candidate = copy.deepcopy(sources)
        del candidate["guardian"]["cgroup"][field]
        cases.append({"report": text(report), "sources": text(candidate)})
    for field, value in (
        ("memory_bytes", 2147483648),
        ("pids", 256),
        ("swap", 1073741824),
    ):
        candidate = copy.deepcopy(sources)
        candidate["guardian"]["cgroup"][field] = value
        rehash(claim, candidate)
        cases.append(
            {
                "report": text(golden(claim, candidate, "SUCCESS")),
                "sources": text(candidate),
            }
        )
    assert agrees(cases) == [False] * len(cases)


def test_notification_cardinality_bound_is_shared_without_unbounded_receipts():
    claim, sources = owners()
    row = claim["local"]["updates"][0]
    claim["local"]["updates"] = [dict(row, sequence=i) for i in range(1, 65)]
    finish(claim["local"])
    rehash(claim, sources)
    report = golden(claim, sources, "SUCCESS")
    assert build(claim, sources) == report
    assert agrees([{"report": text(report), "sources": text(sources)}]) == [True]
    claim["local"]["updates"].append(dict(row, sequence=65))
    rehash(claim, sources)
    assert agrees(
        [{"report": text(golden(claim, sources, "SUCCESS")), "sources": text(sources)}]
    ) == [False]


def test_existing_manual_routes_still_refuse_this_passive_format():
    from scripts.campaign_runtime_contract import validate_report
    from tests.test_campaign_runtime import envelope, node_accepts

    claim, sources = owners()
    for execution in ("passive", "live"):
        candidate = golden(claim, sources, "SUCCESS")
        candidate["execution"] = execution
        manual = envelope("ha", "hoben-live")
        manual["stages"][0]["detail"]["evidence"] = candidate
        with pytest.raises(ValueError):
            validate_report(manual)
        assert not node_accepts(manual)


def api_results(report, sources):
    """Exercise build separately from parse, including the Node refusal path."""
    observed = {}
    for name, call in (
        ("python_build", lambda: build(report["claim"], sources)),
        ("python_parse", lambda: parse(text(report), text(sources))),
    ):
        try:
            result = call()
        except InvalidReport as error:
            assert str(error) == "invalid passive HA push report"
            observed[name] = False
        else:
            assert result == report
            observed[name] = True
    case = {"report": text(report), "sources": text(sources)}
    for name, result in zip(
        ("node_parse", "node_build"), node_cases([case, dict(case, buildOnly=True)])
    ):
        if result["accepted"]:
            assert result["report"] == text(report)
        else:
            assert result["error"] == "invalid passive HA push report"
        observed[name] = result["accepted"]
    return observed


@pytest.mark.parametrize("collect_result", ["success", "failure", "cancelled"])
def test_missing_supervisor_receipt_is_not_proof_of_non_execution(collect_result):
    _, sources = owners()
    sources["native"]["collect_result"] = collect_result
    sources.update(supervisor=None, guardian=None)
    no_context = {"native": None, "supervisor": None, "guardian": None}
    candidate = build(None, no_context)
    observed = api_results(candidate, sources)
    assert observed == dict.fromkeys(observed, False)


@pytest.mark.parametrize("admission_result", ["success", "failure"])
def test_native_skipped_branch_is_valid_for_build_and_parse(admission_result):
    _, sources = owners()
    sources["native"].update(
        admission_result=admission_result, collect_result="skipped"
    )
    sources.update(supervisor=None, guardian=None)
    candidate = build(None, {"native": None, "supervisor": None, "guardian": None})
    observed = api_results(candidate, sources)
    assert observed == dict.fromkeys(observed, True)


@pytest.mark.parametrize("collect_result", ["success", "failure", "cancelled"])
def test_valid_independent_non_start_receipt_survives_job_outcome(collect_result):
    _, sources = owners()
    sources["native"]["collect_result"] = collect_result
    sources["supervisor"].update(
        started=False, stopped_ms=None, removed_ms=None, guardian_sha256=None
    )
    sources["guardian"] = None
    candidate = build(None, {"native": None, "supervisor": None, "guardian": None})
    observed = api_results(candidate, sources)
    assert observed == dict.fromkeys(observed, True)


@pytest.mark.parametrize(
    "contradiction",
    ["guardian", "claim", "running", "pid", "stopped", "removed", "receipt_digest"],
)
def test_non_start_receipt_with_contradictory_execution_facts_is_refused(contradiction):
    claim, sources = owners()
    guardian = sources["guardian"]
    sources["supervisor"].update(
        started=False, stopped_ms=None, removed_ms=None, guardian_sha256=None
    )
    sources["guardian"] = None
    candidate = build(None, {"native": None, "supervisor": None, "guardian": None})
    if contradiction == "guardian":
        sources["guardian"] = guardian
    elif contradiction == "claim":
        candidate["claim"] = claim
    elif contradiction == "running":
        sources["supervisor"]["running"] = True
    elif contradiction == "pid":
        sources["supervisor"]["pid_zero"] = False
    elif contradiction == "stopped":
        sources["supervisor"]["stopped_ms"] = 4500
    elif contradiction == "removed":
        sources["supervisor"]["removed_ms"] = 4600
    elif contradiction == "receipt_digest":
        sources["supervisor"]["guardian_sha256"] = "b" * 64
    observed = api_results(candidate, sources)
    assert observed == dict.fromkeys(observed, False)
