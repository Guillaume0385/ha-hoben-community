"""Closed run contracts for #126; no admission API, credentials or network I/O.

The bounds below are design ceilings decided in #126 on 27/29 October,
not measurements of Hoben behavior. Historical planning modules remain archives.
"""

import json
import re
from dataclasses import dataclass

from scripts.ha_campaign_plan import CHOICES as HA_CHOICES
from scripts.ha_campaign_plan import OPTIONAL_CHOICES
from scripts.protocol_campaign_plan import CHOICES as PROTOCOL_CHOICES

CHOICES = {"protocol": PROTOCOL_CHOICES, "ha": HA_CHOICES}
# #258: current regression subsets, separate from historical individual choices.
# HA covers initial acquisition/cleanup only, not push or loss recovery yet.
ALL_SCENARIOS = {
    "protocol": (
        "tls-only",
        "session-open",
        "read-v4-state",
        "session-300",
        "session-reconnect",
    ),
    "ha": ("open-errors", "cleanup"),
}
SECONDS = {
    "protocol": dict(zip(PROTOCOL_CHOICES, (15, 30, 45, 1800, 360, 600, 1200))),
    "ha": dict(zip(HA_CHOICES, (360, 90, 120, 180, 600, 60, 120, 420))),
}
SECONDS["ha"].update({"dual-session-observation": 900})
MAX_REPORT_BYTES = 64 * 1024
STATUSES = {"SUCCESS", "FAILURE", "INCONCLUSIVE", "NOT RUN"}
REASONS = {
    "observed",
    "not_observed",
    "not_started",
    "context_refused",
    "identity_refused",
    "worker_failure",
    "timeout",
    "cancelled",
    "cleanup_failed",
    "report_refused",
    "supervisor_refused",
    "memory",
    "processes",
    "previous_failure",
    "budget",
}


def need(value):
    if not value:
        raise ValueError("campaign_contract_refused")


def keys(value, expected):
    need(type(value) is dict and value.keys() == set(expected))


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def plan(campaign, selection):
    need(type(campaign) is str and campaign in CHOICES)
    need(
        type(selection) is str
        and (
            selection in CHOICES[campaign]
            or campaign == "ha"
            and selection in OPTIONAL_CHOICES
        )
    )
    return ALL_SCENARIOS[campaign] if selection == "all" else (selection,)


def scenarios(campaign):
    return CHOICES[campaign][:-1] + (OPTIONAL_CHOICES if campaign == "ha" else ())


def validate_context(value):
    """Informative native run metadata, never a PR/merge/SHA admission gate."""
    keys(value, ("ref", "sha", "run_id", "run_attempt"))
    need(value["ref"] in {"refs/heads/experimental", "refs/heads/main"})
    need(type(value["sha"]) is str and re.fullmatch("[a-f0-9]{40}", value["sha"]))
    for name in ("run_id", "run_attempt"):
        need(integer(value[name], 1, 2**53 - 1))
    return value


@dataclass(frozen=True)
class CampaignLimits:
    """C2a-compatible shape; only the exact new HA design ceilings are valid."""

    memory_bytes: int
    pids: int
    useful_ms: int | None
    process_ms: int

    def __post_init__(self):
        need(type(self.memory_bytes) is int and self.memory_bytes == 1024**3)
        need(type(self.pids) is int and self.pids == 128)
        need(
            type(self.process_ms) is int
            and self.process_ms in {60000, 90000, 120000, 180000, 360000, 600000}
        )
        need(
            type(self.useful_ms) is int and self.useful_ms == 300000
            if self.process_ms == 360000
            else self.useful_ms is None
        )


@dataclass(frozen=True)
class DualSessionLimits:
    """Only ha_limits can select this exact optional 900 s profile."""

    memory_bytes: int = 1024**3
    pids: int = 128
    useful_ms: None = None
    process_ms: int = 900000

    def __post_init__(self):
        need(type(self.memory_bytes) is int and self.memory_bytes == 1024**3)
        need(type(self.pids) is int and self.pids == 128)
        need(self.useful_ms is None)
        need(type(self.process_ms) is int and self.process_ms == 900000)


def ha_limits(scenario):
    if scenario == "dual-session-observation":
        return DualSessionLimits()
    need(scenario in HA_CHOICES[:-1])
    return CampaignLimits(
        1024**3,
        128,
        300000 if scenario == "hoben-live" else None,
        SECONDS["ha"][scenario] * 1000,
    )


def empty_metrics(campaign="protocol", scenario=None):
    """Uniform closed projection. HA deliberately has no RX counter or quota."""
    value = {
        "opens": 0,
        "reads": 0,
        "reads_ok": 0,
        "pings": 0,
        "pongs": 0,
        "h1_sessions": 0,
        "h2_sessions": 0,
        "useful_ms": 0,
        "completed": False,
        "cleanup": False,
        "reused": False,
        "recovered": False,
        "available": False,
        "continuous": False,
        "loss_kind": "none",
        "close_client_subcode": None,
        "error": "none",
    }
    if campaign == "ha":
        for name in ("pings", "pongs", "h1_sessions", "h2_sessions"):
            value[name] = None
    elif scenario == "h1h2":
        value.update(pings=None, pongs=None)
    return value


ERRORS = {
    "none",
    "authentication",
    "authorization",
    "transport",
    "protocol",
    "timeout",
    "closed",
    "budget",
    "unexpected",
}


def validate_metrics(m, campaign, scenario):
    keys(m, empty_metrics())
    opens = (
        12
        if scenario == "h1h2"
        else 3
        if campaign == "ha"
        and scenario in {"dual-session-observation", "session-reconnect"}
        else 2
        if campaign == "ha"
        else 3
        if scenario in {"session-300", "session-reconnect"}
        else 1
    )
    reads = (
        15
        if scenario == "dual-session-observation"
        else (
            6
            if campaign == "ha" or scenario == "session-300"
            else {
                "tls-only": 0,
                "session-open": 0,
                "read-v4-state": 1,
                "h1h2": 12,
                "session-reconnect": 10,
            }[scenario]
        )
    )
    for name, cap in {
        "opens": opens,
        "reads": reads,
        "reads_ok": reads,
        "pings": 1048576,
        "pongs": 1048576,
        "h1_sessions": 6,
        "h2_sessions": 6,
        "useful_ms": SECONDS[campaign][scenario] * 1000,
    }.items():
        if (
            (scenario == "h1h2" and name in {"pings", "pongs"})
            or campaign == "ha"
            and name
            in {
                "pings",
                "pongs",
                "h1_sessions",
                "h2_sessions",
            }
        ):
            need(m[name] is None)
        else:
            need(integer(m[name], 0, cap))
    need(m["reads_ok"] <= m["reads"])
    if campaign == "protocol" and scenario != "h1h2":
        need(m["pongs"] <= m["pings"])
    for name in (
        "completed",
        "cleanup",
        "reused",
        "recovered",
        "available",
        "continuous",
    ):
        need(type(m[name]) is bool)
    need(
        type(m["loss_kind"]) is str
        and m["loss_kind"] in {"none", "transport", "close_client"}
    )
    need(
        integer(m["close_client_subcode"], 0, 255)
        if m["loss_kind"] == "close_client"
        else m["close_client_subcode"] is None
    )
    need(type(m["error"]) is str and m["error"] in ERRORS)
    return m


def observed_status(campaign, scenario, m):
    """Success needs positive operation evidence, including terminal cleanup."""
    validate_metrics(m, campaign, scenario)
    if not m["cleanup"] or not m["completed"] or m["error"] != "none":
        return "FAILURE"
    if scenario == "dual-session-observation":
        return (
            "SUCCESS"
            if m["available"]
            and (
                m["opens"] == 2
                and m["reads"] == m["reads_ok"] == 13
                and m["continuous"]
                and not m["recovered"]
                or m["opens"] == 3
                and m["reads_ok"] <= m["reads"] <= 15
                and m["recovered"]
                and not m["continuous"]
            )
            else "FAILURE"
        )
    if scenario == "h1h2":
        return (
            "SUCCESS"
            if m["h1_sessions"] == m["h2_sessions"] == 6
            and m["opens"] == m["reads"] == m["reads_ok"] == 12
            else "FAILURE"
        )
    if scenario == "session-reconnect":
        return (
            "SUCCESS"
            if m["recovered"]
            and m["reads_ok"] > 0
            and m["opens"] > 1
            and m["loss_kind"] != "none"
            else "INCONCLUSIVE"
        )
    if campaign == "protocol":
        if scenario in {"tls-only", "session-open"}:
            return "SUCCESS" if m["opens"] == 1 else "FAILURE"
        if scenario == "session-300":
            return (
                "SUCCESS"
                if m["useful_ms"] >= 300000
                and m["reads_ok"] > 0
                and m["pings"] == m["pongs"]
                else "FAILURE"
            )
        return "SUCCESS" if m["reads_ok"] == 1 else "FAILURE"
    if scenario == "hoben-live":
        nominal = m["continuous"] and m["reads_ok"] == 6 and m["reused"]
        recovered = (
            m["recovered"]
            and m["opens"] == 2
            and m["reads"] == 6
            and 1 <= m["reads_ok"] <= 6
            and m["available"]
        )
        return (
            "SUCCESS"
            if m["useful_ms"] >= 300000 and (nominal or recovered)
            else "FAILURE"
        )
    if scenario in {"session-reuse", "availability"}:
        expected = 3 if scenario == "session-reuse" else 2
        nominal = m["reads"] == m["reads_ok"] == expected and (
            scenario != "session-reuse" or m["reused"]
        )
        recovered = (
            m["recovered"]
            and m["opens"] == 2
            and m["reads"] == expected
            and 1 <= m["reads_ok"] <= expected
        )
        return "SUCCESS" if m["available"] and (nominal or recovered) else "FAILURE"
    # The remaining complementary observers retain their fixed strict schedule.
    # A later successful
    # refresh cannot erase an earlier error or stand in for missing refreshes.
    # Natural reconnection above intentionally allows a failed read followed by
    # owner-attested recovery; ordinary scenarios require every planned read.
    expected_reads = {
        "open-errors": 1,
        "refresh-v4": 2,
        "session-reuse": 3,
        "cleanup": 1,
        "availability": 2,
    }[scenario]
    return (
        "SUCCESS"
        if m["available"] and m["reads"] == m["reads_ok"] == expected_reads
        else "FAILURE"
    )


def stage(
    campaign,
    scenario,
    *,
    started=False,
    elapsed_ms=0,
    reason="not_started",
    metrics=None,
    detail=None,
):
    m = empty_metrics(campaign, scenario) if metrics is None else metrics
    status = observed_status(campaign, scenario, m) if started else "NOT RUN"
    if started and reason not in {"observed", "not_observed"}:
        status = "FAILURE"
    return {
        "scenario": scenario,
        "started": started,
        "elapsed_ms": elapsed_ms,
        "reason": reason,
        "status": status,
        "metrics": m,
        "detail": detail,
    }


def validate_stage(value, campaign):
    keys(
        value,
        ("scenario", "started", "elapsed_ms", "reason", "status", "metrics", "detail"),
    )
    scenario = value["scenario"]
    need(type(scenario) is str and scenario in scenarios(campaign))
    need(type(value["started"]) is bool)
    need(integer(value["elapsed_ms"], 0, SECONDS[campaign][scenario] * 1000))
    need(type(value["reason"]) is str and value["reason"] in REASONS)
    need(type(value["status"]) is str and value["status"] in STATUSES)
    validate_metrics(value["metrics"], campaign, scenario)
    expected = stage(
        campaign,
        scenario,
        started=value["started"],
        elapsed_ms=value["elapsed_ms"],
        reason=value["reason"],
        metrics=value["metrics"],
        detail=value["detail"],
    )
    need(value == expected)
    if not value["started"]:
        need(
            value["metrics"] == empty_metrics(campaign, scenario)
            and value["detail"] is None
        )
    if campaign == "protocol":
        if value["started"]:
            d = value["detail"]
            need(
                type(d) is dict
                and set(d) - {"recovery_witness"}
                in (
                    {"rx_bytes", "rx_chunks"},
                    {"rx_bytes", "rx_chunks", "ignored_messages"},
                )
            )
            cap = 12 * 1048576 if scenario == "h1h2" else 1048576
            need(
                integer(d["rx_bytes"], 0, cap)
                and integer(d["rx_chunks"], 0, d["rx_bytes"])
            )
            need(
                d["rx_bytes"]
                >= value["metrics"]["reads_ok"] * 50 + (value["metrics"]["pings"] or 0)
            )
            if "recovery_witness" in d:
                need(scenario == "session-reconnect")
                validate_recovery_witness(d["recovery_witness"], value["metrics"])
            if value["metrics"]["recovered"]:
                need("recovery_witness" in d)
            if "ignored_messages" in d:
                from scripts.run_session_300 import valid_ignored_messages

                need(valid_ignored_messages(d["ignored_messages"], d["rx_bytes"]))
    elif value["detail"] is not None:
        from scripts.ha_campaign_evidence import project, validate_detail

        validate_detail(scenario, value["detail"])
        need(value["metrics"] == project(scenario, value["detail"]))
        need(value["detail"]["supervisor"]["elapsed_ms"] <= value["elapsed_ms"])
    if value["status"] in {"SUCCESS", "INCONCLUSIVE"}:
        need(value["metrics"]["useful_ms"] <= value["elapsed_ms"])
        need(campaign != "ha" or value["detail"] is not None)
    return value


def validate_recovery_witness(w, metrics):
    """A controlled experiment needs causal receipts, never a completed job alone.

    Historical incomplete receipts remain readable. They cannot attest success
    under the owner's current inhibition/240 s/120 s experimental contract.
    """
    need(type(w) is dict)
    original = {"loss_generation", "read_generation", "read_sequence", "stable_ms"}
    controlled = "mode" in w
    keys(
        w,
        original
        | (
            {
                "mode",
                "boundary_proven",
                "outcome",
                "suppressed_pongs",
                "loss_after_ms",
                "reopened_after_ms",
                "recovery_pongs",
            }
            if controlled
            else set()
        ),
    )
    for name in ("loss_generation", "read_generation"):
        need(w[name] is None or integer(w[name], 1, 3))
    need(w["read_sequence"] is None or integer(w["read_sequence"], 1, 10))
    need(integer(w["stable_ms"], 0, 120000 if controlled else 480000))
    if controlled:
        need(
            w["mode"] == "pong_inhibition_after_120s" and w["boundary_proven"] is False
        )
        need(
            type(w["outcome"]) is str
            and w["outcome"]
            in {
                "verified",
                "not_exercised",
                "no_disconnect",
                "reopen_failed",
                "stability_lost",
                "timeout",
                "budget",
                "transport",
                "protocol",
                "internal",
                "closed",
                "first_not_admissible",
            }
        )
        need(integer(w["suppressed_pongs"], 0, metrics["pings"] - metrics["pongs"]))
        need(integer(w["recovery_pongs"], 0, metrics["pongs"]))
        for name in ("loss_after_ms", "reopened_after_ms"):
            need(w[name] is None or integer(w[name], 0, 600000))
        need(w["read_sequence"] is None or w["read_sequence"] <= metrics["reads_ok"])
    if metrics["recovered"]:
        need(controlled and w["outcome"] == "verified")
        need(
            w["loss_generation"] is not None
            and w["read_generation"] is not None
            and w["loss_generation"] < w["read_generation"] <= metrics["opens"]
        )
        need(
            w["read_sequence"] is not None
            and w["stable_ms"] == 120000
            and w["suppressed_pongs"] > 0
            and w["recovery_pongs"] > 0
        )
        need(
            w["loss_after_ms"] is not None
            and w["reopened_after_ms"] is not None
            and 120000 <= w["loss_after_ms"] < w["reopened_after_ms"] < 240000
        )
        need(w["reopened_after_ms"] + w["stable_ms"] <= metrics["useful_ms"])


def continuation_stop_reason(value, campaign, *, selection=None):
    """For an already validated stage, return a closed stop reason or None.

    HA functional failure is independent of the next observer only after the
    parent received/reaped its worker normally (observed) and the confined
    supervisor proved termination/removal and client cleanup. Metrics alone
    cannot attest isolation. Protocol/all keeps its historical stop policy.
    """
    if campaign != "ha":
        return (
            "previous_failure"
            if value["status"] in {"FAILURE", "NOT RUN"}
            or not value["metrics"]["cleanup"]
            else None
        )
    if not value["started"] or value["reason"] != "observed":
        return (
            value["reason"]
            if value["reason"] not in {"observed", "not_observed", "not_started"}
            else "supervisor_refused"
        )
    if value["detail"] is None:
        return "supervisor_refused"
    r = value["detail"]["supervisor"]
    if not r["reaped"] or not value["metrics"]["cleanup"]:
        return "cleanup_failed"
    if r["reason"] != "completed":
        return "supervisor_refused" if r["reason"] == "unavailable" else r["reason"]
    if value["metrics"]["error"] == "budget":
        return "budget"
    if selection == "all":
        # A clean summary cannot override contrary owner/stop evidence. This
        # boundary policy applies only to HA/all, never individual verdicts.
        d = value["detail"]["evidence"].get("diagnostic")
        if d is not None:
            categories = {
                event[3] for event in (d["first"], d["terminal"]) if event is not None
            }
            if (
                d["cleanup"] is not None
                or "cleanup_failed" in categories
                or any(
                    row["stage"] != "reaped"
                    or row["pending"] != 0
                    or row["close"][3] is None
                    for row in d["owners"]
                )
            ):
                return "cleanup_failed"
            if "cancelled" in categories:
                return "cancelled"
            if categories & {"authentication", "authorization"}:
                return "identity_refused"
            if "internal" in categories:
                return "worker_failure"
        if value["metrics"]["error"] in {"authentication", "authorization"}:
            return "identity_refused"
    return None


def validate_report(report):
    keys(
        report,
        (
            "schema",
            "campaign",
            "selection",
            "provenance",
            "elapsed_ms",
            "stages",
            "collection_result",
            "actions_result",
        ),
    )
    need(type(report["schema"]) is int and report["schema"] == 1)
    campaign, selection = report["campaign"], report["selection"]
    names = plan(campaign, selection)
    validate_context(report["provenance"])
    need(integer(report["elapsed_ms"], 0, SECONDS[campaign][selection] * 1000))
    need(type(report["stages"]) is list and len(report["stages"]) == len(names))
    stopped = False
    for index, (name, value) in enumerate(zip(names, report["stages"])):
        need(value["scenario"] == name)
        validate_stage(value, campaign)
        if stopped:
            need(not value["started"] and value["status"] == "NOT RUN")
        if (
            campaign == "ha"
            and selection == "all"
            and index
            and not stopped
            and not value["started"]
        ):
            # Previous functional failure did not stop this campaign. A new
            # refusal needs a real worker/global cause, not a fabricated skip.
            need(
                value["reason"]
                not in {"previous_failure", "not_started", "not_observed", "observed"}
            )
        stopped |= (
            continuation_stop_reason(value, campaign, selection=selection) is not None
        )
    need(sum(s["elapsed_ms"] for s in report["stages"]) <= report["elapsed_ms"])
    if campaign == "ha":
        need(
            sum(s["metrics"]["opens"] for s in report["stages"])
            <= (4 if selection == "all" else 15)
        )
        need(
            sum(s["metrics"]["reads"] for s in report["stages"])
            <= (12 if selection == "all" else 42)
        )
    need(
        report["collection_result"]
        in {"pending", "success", "failure", "cancelled", "skipped", "unattested"}
    )
    success = report["collection_result"] == "success" and all(
        s["status"] == "SUCCESS" for s in report["stages"]
    )
    need(report["actions_result"] == ("SUCCESS" if success else "FAILURE"))
    need(
        len(json.dumps(report, separators=(",", ":"), allow_nan=False).encode())
        <= MAX_REPORT_BYTES
    )
    return report
