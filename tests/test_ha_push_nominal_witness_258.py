"""Injected local witnesses only; no HA, session, worker or network entry."""

import ast
from pathlib import Path

import pytest

from scripts.ha_push_nominal_proof import encode, finish, parse
from scripts.ha_push_nominal_witness import PushWitnessCollector
from tests.test_ha_push_nominal_proof_258 import success


class Adapter:
    """Synthetic owner seam; full transport/HA behavior is covered in ha_tests."""

    def __init__(self):
        self.now, self.sequence, self.deliveries = 0.0, 0, 0
        self.raw, self.state, self.current = object(), object(), None
        self.collector = PushWitnessCollector(
            clock=lambda: self.now,
            current_sequence=lambda: self.sequence,
            application_matches=lambda data, raw, state, generation: (
                self.current is data
                and data == (self.raw, self.state)
                and raw is self.raw
                and state is self.state
                and generation == 1
            ),
        )

    def start(self):
        # Independent already-validated initial/final/cleanup fixture. These
        # flags are not observations of a real connection by this event sink.
        self.collector.report = success()
        self.collector.report["updates"] = []
        self.collector.collecting = True
        self.collector.anchor = self.collector.stamp()

    def deliver(self, sequence, *, generation=1, apply=True):
        def publish(data):
            self.current = data
            return "published"

        def receive(_generation, _item):
            self.deliveries += 1
            self.sequence = sequence
            if apply:
                assert (
                    self.collector.publish(publish, (self.raw, self.state))
                    == "published"
                )
            return "received"

        return self.collector.receive(
            receive, generation, (sequence, self.raw, self.state, None, None)
        )

    def report(self, *, complete=False):
        r = self.collector.report
        r.update(
            end="complete" if complete else "deadline",
            elapsed_ms=int(self.now * 1000),
            faults=sorted(self.collector.faults),
        )
        self.collector.collecting = False
        return parse(encode(finish(r)))


def test_construction_is_disabled_and_no_execution_or_cleanup_is_invented():
    adapter = Adapter()
    assert adapter.deliver(1) == "received" and adapter.deliveries == 1
    collector = adapter.collector
    assert collector.collecting is False and collector.pending is None
    assert finish(collector.report)["outcome"] == "NOT RUN"
    assert not collector.report["updates"] and not any(
        collector.report["cleanup"].values()
    )


@pytest.mark.parametrize(
    "count,outcome", [(0, "INCONCLUSIVE"), (1, "INCONCLUSIVE"), (2, "SUCCESS")]
)
def test_injected_notifications_keep_the_original_verdict_contract(count, outcome):
    adapter = Adapter()
    adapter.start()
    adapter.now = 1.0
    for sequence in range(1, count + 1):
        assert adapter.deliver(sequence) == "received"
    if count < 2:
        adapter.now = 300.0
    report = adapter.report(complete=count == 2)
    assert report["outcome"] == outcome and len(report["updates"]) == count
    # Equal content and the same clock tick still have distinct local receipts.
    assert [u["sequence"] for u in report["updates"]] == list(range(1, count + 1))
    assert all(u["applied"] for u in report["updates"])
    assert adapter.collector.pending is None


@pytest.mark.parametrize(
    "sequence,generation,apply,fault",
    [
        (1, 2, True, "application"),
        (1, 1, False, "application"),
        (2, 1, True, "witness"),
    ],
)
def test_owner_or_application_defect_is_not_a_healthy_silence(
    sequence, generation, apply, fault
):
    adapter = Adapter()
    adapter.start()
    adapter.now = 1.0
    assert adapter.deliver(sequence, generation=generation, apply=apply) == "received"
    assert adapter.deliveries == 1 and fault in adapter.collector.faults
    adapter.now = 300.0
    assert adapter.report()["outcome"] == "FAILURE"


def test_replay_and_exact_deadline_do_not_credit_another_receipt():
    adapter = Adapter()
    adapter.start()
    adapter.now = 1.0
    adapter.deliver(1)
    adapter.deliver(1)
    adapter.now = 300.0
    adapter.deliver(2)
    report = adapter.report()
    assert adapter.deliveries == 3 and len(report["updates"]) == 1
    assert report["outcome"] == "INCONCLUSIVE" and not report["faults"]


@pytest.mark.parametrize("bad", [True, float("nan"), float("inf"), -1.0])
def test_bad_clock_does_not_block_delivery_or_fabricate_a_notification(bad):
    adapter = Adapter()
    adapter.start()
    adapter.now = bad
    assert adapter.deliver(1) == "received"
    assert adapter.deliveries == 1 and adapter.collector.pending is None
    assert (
        "clock" in adapter.collector.faults and not adapter.collector.report["updates"]
    )


@pytest.mark.parametrize("seam", ["current_sequence", "application_matches"])
@pytest.mark.parametrize("bad", [True, 1.0, "PRIVATE_PAYLOAD", None])
def test_injected_witnesses_are_not_coerced_into_positive_evidence(seam, bad):
    adapter = Adapter()
    adapter.start()
    setattr(adapter.collector, seam, lambda *args: bad)
    adapter.now = 1.0
    adapter.deliver(1)
    # bool True is the one valid application result, but never a sequence.
    if seam == "application_matches" and bad is True:
        assert not adapter.collector.faults
    else:
        assert "witness" in adapter.collector.faults
    adapter.now = 300.0
    report = adapter.report()
    assert "PRIVATE_PAYLOAD" not in encode(report)
    assert report["outcome"] == ("INCONCLUSIVE" if not report["faults"] else "FAILURE")


@pytest.mark.parametrize("seam", ["current_sequence", "application_matches"])
def test_observation_exception_delegates_once_and_retains_no_payload(seam):
    adapter = Adapter()
    adapter.start()

    def broken(*_):
        raise RuntimeError("PRIVATE_PAYLOAD")

    setattr(adapter.collector, seam, broken)
    adapter.now = 1.0
    assert adapter.deliver(1) == "received" and adapter.deliveries == 1
    assert adapter.collector.pending is None
    adapter.now = 300.0
    report = adapter.report()
    assert report["outcome"] == "FAILURE" and "PRIVATE_PAYLOAD" not in encode(report)


def test_missing_initial_witness_never_credits_a_notification():
    adapter = Adapter()
    adapter.collector.collecting = True
    assert adapter.deliver(1) == "received"
    assert adapter.collector.faults == {"initial"}
    assert not adapter.collector.report["updates"]


def test_original_delivery_error_is_not_swallowed_and_pending_is_released():
    adapter = Adapter()
    adapter.start()
    error = RuntimeError("synthetic delivery failed")

    def broken(*_):
        raise error

    with pytest.raises(RuntimeError) as caught:
        adapter.collector.receive(
            broken, 1, (1, adapter.raw, adapter.state, None, None)
        )
    assert caught.value is error and adapter.collector.pending is None
    assert not adapter.collector.report["updates"]


def test_core_only_has_nominal_importers_and_no_historical_source_bundle():
    from scripts.ha_session_supervisor import SourceBundle

    root = Path(__file__).resolve().parents[1]
    name = "ha_push_nominal_witness"
    inactive = {name, "ha_push_nominal_adapter"}
    inactive_paths = {root / "scripts" / (module + ".py") for module in inactive}
    nominal_paths = {
        root / "scripts" / (module + ".py")
        for module in (
            "ha_push_nominal_worker",
            "ha_push_nominal_supervisor",
        )
    }
    for directory in ("scripts", "custom_components", ".github"):
        for path in (root / directory).rglob("*"):
            if (
                path.suffix in {".py", ".cjs", ".yml", ".yaml"}
                and path not in inactive_paths | nominal_paths
            ):
                assert not any(n in path.read_text() for n in inactive), (
                    path.relative_to(root)
                )
    tree = ast.parse((root / "scripts" / (name + ".py")).read_text())
    imports = [
        ast.unparse(node)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    assert imports == [
        "import math",
        "from scripts.ha_push_nominal_proof import LIMITS, MAX_UPDATES, empty",
    ]
    assert not any(
        isinstance(node, (ast.AsyncFunctionDef, ast.If)) for node in tree.body
    )
    adapter = ast.parse((root / "scripts/ha_push_nominal_adapter.py").read_text())
    assert all(
        isinstance(node, (ast.Import, ast.ImportFrom, ast.ClassDef))
        or isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and type(node.value.value) is str
        for node in adapter.body
    )  # No top-level execution, CLI, default instance or session factory call.
    for live, campaign in ((False, False), (True, False), (True, True)):
        bundle = SourceBundle(live=live, campaign=campaign)
        try:
            for module in inactive:
                assert not (bundle.folder / "scripts" / (module + ".py")).exists()
            assert not (bundle.folder / "scripts/ha_push_nominal_proof.py").exists()
            assert not (bundle.folder / "ha_tests").exists()
        finally:
            bundle.close()


@pytest.mark.parametrize("forged_live", [False, True])
def test_offline_adapter_format_cannot_replace_manual_evidence(forged_live):
    from scripts.campaign_runtime_contract import validate_report
    from tests.test_campaign_runtime import envelope, node_accepts

    manual = envelope("ha", "hoben-live")
    assert validate_report(manual) == manual and node_accepts(manual)
    proof = success()
    if forged_live:
        proof.update(execution="live", boundary_proven=True)
    manual["stages"][0]["detail"]["evidence"] = proof
    with pytest.raises(ValueError):
        validate_report(manual)
    assert not node_accepts(manual)
