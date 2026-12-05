"""Closed, offline-only evidence for #258; no HA, transport or live admission."""

import json

LIMITS = {"initial_ms": 10_000, "observation_ms": 300_000, "cleanup_ms": 10_000}
MAX_UPDATES = 64
MAX_BYTES = 8192
WIRE_KEYS = {"connects", "opens", "reads", "forbidden", "tls_policy_verified"}
FINAL_KEYS = {
    "attempts",
    "generation",
    "read_generation",
    "read_sequence",
    "loss_generation",
    "active",
    "stopped",
    "cleanup_failed",
}
CLEANUP_KEYS = {
    "completed",
    "client_stopped",
    "session_cleaned",
    "tasks_reaped",
    "transport_detached",
    "stream_closed",
    "loss_free",
}
FAULTS = {"initial", "loss", "application", "witness", "clock", "cancelled", "internal"}


class InvalidProof(ValueError):
    """One public error, without interpolating rejected content."""

    def __init__(self):
        super().__init__("invalid offline HA push proof")


def need(condition):
    if not condition:
        raise InvalidProof()


def keys(value, expected):
    need(type(value) is dict and value.keys() == expected)


def number(value, low, high):
    need(type(value) is int and low <= value <= high)


def verdict(report):
    """A healthy, cleaned silence is inconclusive; established faults win."""
    if not report["started"]:
        return "NOT RUN"
    w, initial, updates = report["wire"], report["initial"], report["updates"]
    failed = (
        bool(report["faults"])
        or w["connects"] != 1
        or w["opens"] != 1
        or w["reads"] != 1
        or w["forbidden"] != 0
        or not w["tls_policy_verified"]
        or initial is None
        or initial != {"generation": 1, "sequence": 1, "applied": True}
        or report["startup_ms"] >= LIMITS["initial_ms"]
        or report["final"]
        != dict(
            attempts=1,
            generation=1,
            read_generation=1,
            read_sequence=1,
            loss_generation=None,
            active=True,
            stopped=False,
            cleanup_failed=False,
        )
        or not all(report["cleanup"].values())
        or any(u["generation"] != 1 or not u["applied"] for u in updates)
    )
    if failed:
        return "FAILURE"
    if len(updates) >= 2:
        return "SUCCESS" if report["end"] == "complete" else "FAILURE"
    return "INCONCLUSIVE" if report["end"] == "deadline" else "FAILURE"


def validate(report):
    """Validate shape, types, chronology and locally scoped receipt uniqueness."""
    keys(
        report,
        {
            "schema",
            "scenario",
            "execution",
            "boundary_proven",
            "limits",
            "started",
            "startup_ms",
            "elapsed_ms",
            "end",
            "wire",
            "initial",
            "updates",
            "final",
            "cleanup",
            "faults",
            "outcome",
        },
    )
    need(type(report["schema"]) is int and report["schema"] == 1)
    need(report["scenario"] == "ha-push-nominal" and report["execution"] == "offline")
    need(report["boundary_proven"] is False)
    keys(report["limits"], LIMITS.keys())
    need(all(type(v) is int and v == LIMITS[k] for k, v in report["limits"].items()))
    need(type(report["started"]) is bool)
    keys(report["final"], FINAL_KEYS)
    number(report["final"]["attempts"], 0, MAX_UPDATES)
    for field in ("generation", "read_generation", "read_sequence", "loss_generation"):
        if report["final"][field] is not None:
            number(report["final"][field], 1, MAX_UPDATES)
    for field in ("active", "stopped", "cleanup_failed"):
        need(type(report["final"][field]) is bool)
    number(report["startup_ms"], 0, LIMITS["initial_ms"])
    number(report["elapsed_ms"], 0, LIMITS["observation_ms"])
    need(
        type(report["end"]) is str
        and report["end"] in {"complete", "deadline", "error", "not_run"}
    )
    keys(report["wire"], WIRE_KEYS)
    for field in WIRE_KEYS - {"tls_policy_verified"}:
        number(report["wire"][field], 0, MAX_UPDATES)
    need(type(report["wire"]["tls_policy_verified"]) is bool)
    initial = report["initial"]
    if initial is not None:
        keys(initial, {"generation", "sequence", "applied"})
        number(initial["generation"], 1, MAX_UPDATES)
        number(initial["sequence"], 1, MAX_UPDATES)
        need(type(initial["applied"]) is bool)
    updates = report["updates"]
    need(type(updates) is list and len(updates) <= MAX_UPDATES)
    previous = -1
    for sequence, update in enumerate(updates, 1):
        keys(update, {"generation", "sequence", "at_ms", "applied"})
        number(update["generation"], 1, MAX_UPDATES)
        number(update["sequence"], sequence, sequence)
        number(update["at_ms"], 0, LIMITS["observation_ms"] - 1)
        need(previous <= update["at_ms"] <= report["elapsed_ms"])
        need(type(update["applied"]) is bool)
        previous = update["at_ms"]
    keys(report["cleanup"], CLEANUP_KEYS)
    need(all(type(v) is bool for v in report["cleanup"].values()))
    faults = report["faults"]
    need(type(faults) is list and all(type(f) is str and f in FAULTS for f in faults))
    need(faults == sorted(set(faults)))
    if not report["started"]:
        need(report["end"] == "not_run" and not any(report["final"].values()))
        need(initial is None and not updates and not faults)
        need(report["startup_ms"] == report["elapsed_ms"] == 0)
        need(not any(report["wire"].values()) and not any(report["cleanup"].values()))
    else:
        need(report["end"] != "not_run")
        if report["end"] == "deadline":
            need(report["elapsed_ms"] == LIMITS["observation_ms"])
            # Two credited applications terminate observation as complete.
            need(len(updates) < 2)
        if report["end"] == "error":
            need(bool(faults))
    need(report["outcome"] == verdict(report))
    need(
        len(json.dumps(report, separators=(",", ":"), allow_nan=False).encode())
        <= MAX_BYTES
    )
    return report


def empty():
    """No execution and no fabricated cleanup/admission proof."""
    return {
        "schema": 1,
        "scenario": "ha-push-nominal",
        "execution": "offline",
        "boundary_proven": False,
        "limits": dict(LIMITS),
        "started": False,
        "startup_ms": 0,
        "elapsed_ms": 0,
        "end": "not_run",
        "wire": {k: False if k == "tls_policy_verified" else 0 for k in WIRE_KEYS},
        "initial": None,
        "updates": [],
        "final": {
            k: 0
            if k == "attempts"
            else False
            if k in {"active", "stopped", "cleanup_failed"}
            else None
            for k in FINAL_KEYS
        },
        "cleanup": dict.fromkeys(CLEANUP_KEYS, False),
        "faults": [],
        "outcome": "NOT RUN",
    }


def finish(report):
    try:
        report["outcome"] = verdict(report)
        return validate(report)
    except (TypeError, ValueError, OverflowError):
        raise InvalidProof() from None


def encode(report):
    return json.dumps(validate(report), separators=(",", ":"), allow_nan=False)


def parse(text):
    """Canonical, bounded JSON; duplicate keys/noncanonical numbers fail closed."""
    try:
        need(type(text) is str and len(text.encode()) <= MAX_BYTES)
        report = validate(json.loads(text))
        need(encode(report) == text)
        return report
    except (ValueError, TypeError, OverflowError, RecursionError, UnicodeError):
        raise InvalidProof() from None
