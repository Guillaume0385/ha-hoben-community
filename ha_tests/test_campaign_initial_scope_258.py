"""Retained one-acquisition observers work in both manual and HA push modes."""

import pytest
from conftest import DEVICE_GUID, assert_private_values_absent

from custom_components.hoben.client import HobenClient
from custom_components.hoben.coordinator import HobenDataUpdateCoordinator
from ha_tests.test_persistent_client import RESPONSE, assert_stopped
from ha_tests.test_persistent_client import peers as peers  # noqa: F401
from scripts.ha_campaign_observer import observe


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
