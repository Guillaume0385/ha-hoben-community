"""Current all selections are independent of the preserved individual catalog."""

import copy
import json

import pytest

from scripts.campaign_runtime_contract import SECONDS, plan, stage, validate_report
from tests.test_campaign_runtime import envelope, node_accepts

EXPECTED = {
    "protocol": (
        "tls-only",
        "session-open",
        "read-v4-state",
        "session-300",
        "session-reconnect",
    ),
    "ha": ("open-errors", "cleanup"),
}


@pytest.mark.parametrize("campaign", EXPECTED)
def test_current_all_order_budget_and_excluded_rows(campaign):
    assert plan(campaign, "all") == EXPECTED[campaign]
    assert SECONDS[campaign]["all"] == {"protocol": 1200, "ha": 420}[campaign]
    report = envelope(campaign, "all")
    assert validate_report(report) and node_accepts(report)
    # Legacy all receipts are never silently relabelled as a current success.
    excluded = "h1h2" if campaign == "protocol" else "hoben-live"
    forged = copy.deepcopy(report)
    forged["stages"].insert(0, stage(campaign, excluded))
    forged["actions_result"] = "FAILURE"
    with pytest.raises(ValueError):
        validate_report(forged)
    assert not node_accepts(forged)


@pytest.mark.parametrize(
    "scenario,seconds",
    [
        ("h1h2", 1800),
        ("hoben-live", 360),
        ("refresh-v4", 120),
        ("session-reuse", 180),
        ("session-reconnect", 600),
        ("availability", 120),
        ("dual-session-observation", 900),
    ],
)
def test_excluded_individual_selections_and_budgets_remain(scenario, seconds):
    campaign = "protocol" if scenario == "h1h2" else "ha"
    assert plan(campaign, scenario) == (scenario,)
    assert SECONDS[campaign][scenario] == seconds


@pytest.mark.parametrize("campaign", EXPECTED)
def test_node_independently_refuses_a_forged_python_all_list(campaign, monkeypatch):
    from scripts.campaign_runtime_contract import ALL_SCENARIOS

    monkeypatch.setitem(ALL_SCENARIOS, campaign, EXPECTED[campaign][::-1])
    report = envelope(campaign, "all")
    assert validate_report(report)
    assert not node_accepts(report)


@pytest.mark.parametrize("campaign", EXPECTED)
def test_yaml_refusal_reports_only_current_all_as_not_run(
    campaign, tmp_path, monkeypatch
):
    import tests.test_campaign_minimal_admission as harness
    from tests.test_campaign_consolidation import workflow

    filename, current = workflow(campaign)
    monkeypatch.setattr(harness, "workflow", lambda _: current)
    result, _, summary = harness.controller(
        filename, "result", harness.context("all"), tmp_path
    )
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert [s["scenario"] for s in report["stages"]] == list(EXPECTED[campaign])
    assert all(s["status"] == "NOT RUN" for s in report["stages"])
    assert report["actions_result"] == "FAILURE"
    assert "SUCCESS" not in summary


@pytest.mark.parametrize("campaign", EXPECTED)
def test_missing_report_and_partial_report_never_credit_excluded_scenarios(
    campaign, tmp_path
):
    from tests.test_campaign_publication import node

    result = node("publish", tmp_path, campaign, "all")
    assert result.returncode == 1
    rows = (tmp_path / "summary").read_text().splitlines()
    assert [r.split(" | ")[0][2:] for r in rows if " | NOT RUN | " in r] == list(
        EXPECTED[campaign]
    )
    report = envelope(campaign, "all")
    report["stages"] = report["stages"][:-1]
    report["actions_result"] = "FAILURE"
    with pytest.raises(ValueError):
        validate_report(report)
    assert not node_accepts(report)
