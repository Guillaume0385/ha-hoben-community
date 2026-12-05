"""Inspect the reviewed pinned build while stopped; never start a container."""

import copy
import uuid

import pytest

from scripts.ha_push_runtime_profile import ENVIRONMENT, InvalidRuntime, verify
from scripts.ha_session_supervisor import Engine
from tests.test_ha_session_sandbox import (  # noqa: F401
    forbid_network,
    sandbox_image,
)


@pytest.fixture(scope="module")
def inspected(sandbox_image):  # noqa: F811
    engine = Engine()
    name = "hoben-258-profile-" + uuid.uuid4().hex
    try:
        image = engine.request("GET", "/images/" + sandbox_image + "/json", timeout=10)
        engine.request(
            "POST",
            "/containers/create?name=" + name,
            {
                "Image": sandbox_image,
                "Env": [],
                "NetworkDisabled": True,
                "HostConfig": {"NetworkMode": "none", "LogConfig": {"Type": "none"}},
            },
            timeout=45,
        )
        container = engine.request("GET", "/containers/" + name + "/json", timeout=10)
        assert not container["State"]["Running"] and container["State"]["Pid"] == 0
        assert container["HostConfig"]["NetworkMode"] == "none"
        yield image, container, sandbox_image
    finally:
        engine.request(
            "DELETE", "/containers/" + name + "?force=true&v=true", timeout=10
        )


def test_actual_pinned_image_environment_is_compared_not_declared(inspected):
    image, container, built = inspected
    projection = verify(image, container, built_image_id=built)
    assert container["Config"]["Env"]  # Env=[] was the request, not the observation
    assert projection == ENVIRONMENT
    assert set(projection) == {"injected", "profile", "effective_matches_image"}
    assert all("=" not in str(v) for v in projection.values())


@pytest.mark.parametrize("role", ["image", "container", "both"])
@pytest.mark.parametrize("attack", ["added", "missing", "duplicate", "value", "empty"])
def test_closed_profile_refuses_tampering_even_if_image_and_container_agree(
    inspected, role, attack
):
    image, container, built = copy.deepcopy(inspected)
    for target in (
        [image, container]
        if role == "both"
        else [image if role == "image" else container]
    ):
        env = target["Config"]["Env"]
        if attack == "added":
            env.append("HOBEN_USER_GUID=SYNTHETIC_PRIVATE")
        elif attack == "missing":
            env.pop()
        elif attack == "duplicate":
            env.append(env[0])
        elif attack == "value":
            env[0] = "PATH=/tmp/untrusted"
        else:
            target["Config"]["Env"] = []
    with pytest.raises(InvalidRuntime, match="^nominal runtime profile refused$"):
        verify(image, container, built_image_id=built)


@pytest.mark.parametrize(
    "attack", ["id", "base", "missing_inspection", "started", "pid", "platform"]
)
def test_image_and_prestart_facts_are_mandatory(inspected, attack):
    image, container, built = copy.deepcopy(inspected)
    if attack == "id":
        image["Id"] = "sha256:" + "f" * 64
    elif attack == "base":
        image["RootFS"]["Layers"][0] = "sha256:" + "f" * 64
    elif attack == "missing_inspection":
        del container["Config"]
    elif attack == "started":
        container["State"]["Running"] = True
    elif attack == "pid":
        container["State"]["Pid"] = 1
    else:
        image["Architecture"] = "arm64"
    with pytest.raises(InvalidRuntime):
        verify(image, container, built_image_id=built)
