"""Retained one-acquisition observers work in both manual and HA push modes."""

import asyncio

import pytest
from conftest import DEVICE_GUID, assert_private_values_absent

from custom_components.hoben.client import HobenClient
from custom_components.hoben.coordinator import HobenDataUpdateCoordinator
from ha_tests.test_persistent_client import RESPONSE, assert_stopped
from ha_tests.test_persistent_client import peers as peers  # noqa: F401
from scripts.campaign_runtime_contract import validate_report
from scripts.ha_campaign_observer import observe
from tests.test_campaign_runtime import envelope, node_accepts


@pytest.mark.parametrize("scenario", ["open-errors", "cleanup"])
@pytest.mark.parametrize("push", [False, True])
async def test_initial_acquisition_and_cleanup_do_not_require_repeated_reads(
    hass, entry, peers, scenario, push, caplog
):
    wire = peers.wire(DEVICE_GUID, [[RESPONSE]])
    client = HobenClient(
        entry.data["user_guid"], DEVICE_GUID, ha_reconnect=push, push_updates=push
    )
    coordinator = HobenDataUpdateCoordinator(hass, entry, client)
    evidence = await observe(coordinator, scenario)
    assert evidence["completed"] and len(evidence["samples"]) == 1
    assert evidence["samples"][0]["decoded"] and evidence["samples"][0]["available"]
    assert evidence["cleanup"]["completed"]
    assert evidence["cleanup"]["observation"]["stopped"]
    assert not evidence["cleanup"]["observation"]["cleanup_failed"]
    assert wire.write.await_count == 2  # One OpenClient plus one read, no polling.
    assert_stopped(peers)
    assert_private_values_absent(str(evidence) + caplog.text)


async def test_initial_read_generation_is_not_credited_again_for_push_cache(
    hass, entry, peers, caplog
):
    """Exercise the retained two-sample contract with one actual V4 exchange.

    A1 kept refresh-v4 individually available, outside all. Unlike the existing
    mocked B7-cache regressions, the second refresh here uses the real push
    client/coordinator and receives no second response or notification.
    """
    wire = peers.wire(DEVICE_GUID, [[RESPONSE]])
    client = HobenClient(
        entry.data["user_guid"], DEVICE_GUID, ha_reconnect=True, push_updates=True
    )
    coordinator = HobenDataUpdateCoordinator(hass, entry, client)
    now = [0.0]

    async def sleep(delay):
        now[0] += delay
        await asyncio.sleep(0)

    try:
        evidence = await observe(
            coordinator, "refresh-v4", clock=lambda: now[0], sleep=sleep
        )
        initial, cached = evidence["samples"]
        assert evidence["completed"] and evidence["cleanup"]["completed"]
        assert initial["decoded"] and initial["available"]
        assert (
            initial["observation"]["generation"],
            initial["observation"]["read_generation"],
            initial["observation"]["read_sequence"],
        ) == (1, 1, 1)
        assert cached["at_ms"] == 60000 and cached["available"]
        assert cached["observation"] == initial["observation"]
        assert [c.args[0][0] for c in wire.write.await_args_list] == [3, 13]
        assert_private_values_absent(str(evidence) + caplog.text)
        # The cached value remains usable, but its unchanged witness cannot
        # attest another successful read in the campaign evidence.
        assert cached["decoded"] is False

        # A forged two-read SUCCESS must also fail the published report
        # contract, even if its availability flag and cached data look valid.
        forged = envelope("ha", "refresh-v4")
        assert validate_report(forged) == forged and node_accepts(forged)
        samples = forged["stages"][0]["detail"]["evidence"]["samples"]
        assert samples[0]["observation"] == initial["observation"]
        samples[1]["observation"] = dict(cached["observation"])
        assert forged["stages"][0]["metrics"]["reads_ok"] == 2
        assert forged["actions_result"] == "SUCCESS"
        with pytest.raises(ValueError):
            validate_report(forged)
        assert not node_accepts(forged)
    finally:
        await coordinator.async_shutdown()
        await client.async_close()
    assert_stopped(peers)
