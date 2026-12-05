"""Exact authorized YAML delta and real native controller, no dispatch."""

import copy
import hashlib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "tests/fixtures/ha_push_3b3/ha-manual-before.yml"
CURRENT = ROOT / ".github/workflows/hoben-ha-manual.yml"
CATALOG = "'dual-session-observation']"


def replace_once(value, before, after):
    assert value.count(before) == 1
    return value.replace(before, after)


def test_only_the_reviewed_nominal_route_is_added_to_the_manual_workflow():
    assert (
        hashlib.sha256(BASE.read_bytes()).hexdigest()
        == "f8548c9283804770af7d04debe30b4c80d55d346f0013fbea61f5131f1adc311"
    )
    before = yaml.safe_load(BASE.read_text())
    expected = copy.deepcopy(before)
    expected["on"]["workflow_dispatch"]["inputs"]["scenario"]["options"].append(
        "ha-push-nominal"
    )
    admission = expected["jobs"]["admission"]["steps"][0]
    admission["env"].update(
        REQUEST_RUN_ATTEMPT="${{ github.run_attempt }}",
        REQUEST_SHA="${{ github.sha }}",
        REQUEST_WORKFLOW_SHA="${{ github.workflow_sha }}",
    )
    script = replace_once(
        admission["run"], CATALOG, "'dual-session-observation', 'ha-push-nominal']"
    )
    script = replace_once(
        script, "let scenario;", "let scenario, closedNominalInput = false;"
    )
    line = "scenario = event && event.inputs && event.inputs.scenario;"
    script = replace_once(
        script,
        line,
        line + "\n    closedNominalInput = event && event.inputs && "
        "Object.keys(event.inputs).join() === 'scenario';",
    )
    script = replace_once(
        script,
        "choices.includes(scenario);",
        """choices.includes(scenario) &&
  (scenario !== 'ha-push-nominal' || (closedNominalInput &&
    process.env.REQUEST_REF === 'refs/heads/experimental' &&
    process.env.REQUEST_RUN_ATTEMPT === '1' &&
    /^[a-f0-9]{40}$/.test(process.env.REQUEST_SHA || '') &&
    process.env.REQUEST_WORKFLOW_SHA === process.env.REQUEST_SHA));""",
    )
    admission["run"] = script
    collect = expected["jobs"]["collect"]
    steps = collect["steps"]
    capture = next(s for s in steps if s.get("id") == "capture")
    capture["if"] = "inputs.scenario != 'ha-push-nominal'"
    steps.insert(
        steps.index(capture) + 1,
        {
            "id": "capture-push",
            "if": "inputs.scenario == 'ha-push-nominal'",
            "name": "HA nominal push — une seule session, aucune sortie privée",
            "env": {"HOBEN_USER_GUID": "${{ secrets.HOBEN_USER_GUID }}"},
            "run": "python -I scripts/ha_push_nominal_route.py collect",
        },
    )
    exports = next(s for s in steps if s.get("id") == "exports")
    exports["if"] = "always() && inputs.scenario != 'ha-push-nominal'"
    steps.insert(
        steps.index(exports) + 1,
        {
            "id": "exports-push",
            "if": "always() && inputs.scenario == 'ha-push-nominal'",
            "name": "Expurger les témoins propriétaires avant transfert",
            "run": "python -I scripts/ha_push_nominal_route.py prepare",
        },
    )
    collect["outputs"]["owners_b64"] = "${{ steps.exports-push.outputs.owners_b64 }}"
    result = expected["jobs"]["result"]["steps"]
    result[0]["run"] = replace_once(
        result[0]["run"], CATALOG, "'dual-session-observation', 'ha-push-nominal']"
    )
    public = next(s for s in result if s.get("id") == "public")
    public["if"] += " && inputs.scenario != 'ha-push-nominal'"
    result.insert(
        result.index(public) + 1,
        {
            "id": "public-push",
            "if": (
                "needs.admission.result == 'success' && "
                "needs.admission.outputs.admitted == 'true' && "
                "inputs.scenario == 'ha-push-nominal'"
            ),
            "name": "Résultats natifs finaux et double validation nominale",
            "env": {
                "OWNERS_B64": "${{ needs.collect.outputs.owners_b64 }}",
                "ADMISSION_RESULT": "${{ needs.admission.result }}",
                "COLLECT_RESULT": "${{ needs.collect.result }}",
            },
            "run": (
                "python -I scripts/ha_push_nominal_route.py publish || {\n"
                "  printf '## HA nominal push — FAILURE\\n\\n"
                "Preuve obligatoire absente ou refusée.\\n' "
                '>> "$GITHUB_STEP_SUMMARY"\n'
                "  exit 1\n}\n"
                "node .github/scripts/ha-push-manual-route.cjs publish\n"
            ),
        },
    )
    artifact = copy.deepcopy(result[-1])
    artifact["if"] = "always() && steps.public-push.outputs.report == 'true'"
    artifact["with"].update(
        name=(
            "ha-push-nominal-${{ github.sha }}-"
            "${{ github.run_id }}-a${{ github.run_attempt }}"
        ),
        path="${{ runner.temp }}/hoben-push-published/report.json",
    )
    result.append(artifact)
    assert yaml.safe_load(CURRENT.read_text()) == expected


@pytest.mark.parametrize(
    "field,value",
    [
        (None, None),
        ("github.ref", "refs/heads/main"),
        ("github.run_attempt", "2"),
        ("github.workflow_sha", "b" * 40),
        ("github.actor", "SYNTHETIC_PRIVATE_INPUT"),
        ("github.event_name", "push"),
    ],
)
def test_actual_nominal_controller_accepts_only_first_experimental_owner_dispatch(
    field, value, tmp_path, monkeypatch
):
    import tests.test_campaign_minimal_admission as harness

    monkeypatch.setattr(
        harness, "workflow", lambda _: yaml.safe_load(CURRENT.read_text())
    )
    ctx = harness.context("ha-push-nominal")
    if field is not None:
        ctx[field] = value
    result, outputs, _ = harness.controller(
        "hoben-ha-manual.yml", "admission", ctx, tmp_path
    )
    assert (result.returncode == 0) == (field is None)
    assert outputs == {
        "admitted": str(field is None).lower(),
        "collector_ready": str(field is None).lower(),
    }
