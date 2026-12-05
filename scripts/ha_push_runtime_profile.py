"""Closed nominal runtime profile; inspect owners before any container start.

The normative environment checksum and base layers come from the OCI config
be31a1a6191501ab98cbcbc1a2272efb848fbfee6b5728296c083be1bf69b211,
verified through the Dockerfile's pinned index 35caba83... (linux/amd64).
No environment values or engine response can enter a public projection.
"""

import hashlib
import json
import re

PROFILE = "python-3.14-slim-35caba83-linux-amd64"
ENVIRONMENT = {
    "injected": False,
    "profile": PROFILE,
    "effective_matches_image": True,
}
ENV_SHA256 = "db70aa999e1cdf12e3b18c4dad3994dfccb9e4b7915bc2d9748bd00da75af807"
BASE_LAYERS = (
    "sha256:a70f6272827f64e1427d048ced77491aab5d64ab95725e56920802ff391197d7",
    "sha256:994eb7fdcf71f358db4171b3a2b78d397275371509bcf85b48951b4c036542b4",
    "sha256:4222d7f3ddcd17271f0e0a9c59b65b007e5843d2a1a7119e0e8d126d96010382",
    "sha256:c3603c8a6674b32f5c7d5b56d03074a2178a902972fae1385b07b37c9e2bada3",
)


class InvalidRuntime(ValueError):
    def __init__(self):
        super().__init__("nominal runtime profile refused")


def need(value):
    if not value:
        raise InvalidRuntime()


def environment(value):
    """Exact, ordered image profile: no duplicate, coercion or new variable."""
    need(type(value) is list and len(value) == 3)
    names = []
    for entry in value:
        need(type(entry) is str and entry.isascii() and "=" in entry)
        name, content = entry.split("=", 1)
        need(name in {"PATH", "PYTHON_VERSION", "PYTHON_SHA256"})
        need(name not in names and content and "\x00" not in content)
        names.append(name)
    need(set(names) == {"PATH", "PYTHON_VERSION", "PYTHON_SHA256"})
    encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode()
    need(hashlib.sha256(encoded).hexdigest() == ENV_SHA256)
    return value


def verify(image, container, *, built_image_id):
    """Caller supplies its own build result, never an image ID from the child.

    This check is necessary, not a substitute for native source/build provenance.
    A matching image environment alone does not establish that provenance.
    """
    try:
        need(type(built_image_id) is str)
        need(re.fullmatch("sha256:[a-f0-9]{64}", built_image_id) is not None)
        need(image["Id"] == container["Image"] == built_image_id)
        need(image["Architecture"] == "amd64" and image["Os"] == "linux")
        layers = image["RootFS"]["Layers"]
        need(type(layers) is list and tuple(layers[:4]) == BASE_LAYERS)
        need(len(layers) == 6)  # pinned base + COPY requirements + pip install
        image_env = environment(image["Config"]["Env"])
        container_env = environment(container["Config"]["Env"])
        need(image_env == container_env)
        need(container["State"]["Running"] is False)
        need(type(container["State"]["Pid"]) is int and container["State"]["Pid"] == 0)
        return dict(ENVIRONMENT)
    except (KeyError, TypeError, ValueError, RecursionError):
        raise InvalidRuntime() from None
