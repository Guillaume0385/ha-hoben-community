"""Actual owned kernel/process witnesses without any identity or HA execution.

The empty private identity pipe keeps the fixed worker before HA/client imports.
All containers are network=none, and stdout/stderr/logs are disabled.
"""

import time
import uuid

from scripts.ha_push_manual_report import WORKER
from scripts.ha_push_nominal_guard import clock_base
from scripts.ha_push_nominal_supervisor import (
    NominalBundle,
    archive_read,
    cgroup_facts,
    cgroup_owner,
    container_config,
)
from scripts.ha_session_supervisor import Engine
from tests.test_ha_session_sandbox import (  # noqa: F401
    forbid_network,
    sandbox_image,
)

PROBE = r"""
import json,os,signal,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,'/source')
from scripts.ha_push_nominal_guard import clock_base,process_witness
from scripts.ha_push_manual_report import WORKER,canonical
from scripts.ha_session_guard import metrics
stage='clock_base';process=None;fds=[]
try:
    clock=clock_base()
    stage='process_witness'
    ir,iw=os.pipe();rr,rw=os.pipe();fds=[ir,iw,rr,rw]
    environment={'PATH':'/usr/local/bin:/usr/bin:/bin',
      'HA_DEADLINE_NS':str((time.monotonic_ns()//1000000+20000)*1000000),
      'HA_EVIDENCE_FD':str(rw),'HA_IDENTITY_FD':str(ir)}
    process=subprocess.Popen(WORKER['argv'],env=environment,pass_fds=(ir,rw),
      stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
      user=65534,group=65534,extra_groups=[],start_new_session=True)
    witness=process_witness(process.pid,environment)
    result={'clock':clock,'worker':witness,'metrics':metrics(),'identity_bytes':0}
except BaseException:
    result={'error':stage}
finally:
    if process is not None:
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        process.wait(timeout=1)
    for fd in fds:os.close(fd)
Path('/run/hoben/probe.json').write_text(canonical(result))
time.sleep(20)
"""


def test_actual_parent_guardian_and_unprivileged_process_sources(sandbox_image):  # noqa: F811
    engine = Engine()
    name = "hoben-258-kernel-" + uuid.uuid4().hex
    bundle = NominalBundle()
    created = False
    try:
        config = container_config(sandbox_image, bundle)
        config.update(
            Entrypoint=["python", "-I", "-c"],
            Cmd=[PROBE],
            NetworkDisabled=True,
            OpenStdin=False,
            StdinOnce=False,
            AttachStdin=False,
        )
        config["HostConfig"]["NetworkMode"] = "none"
        created = True
        engine.request("POST", "/containers/create?name=" + name, config, timeout=45)
        current = engine.request("GET", "/containers/" + name + "/json", timeout=10)
        assert current["HostConfig"]["NetworkMode"] == "none"
        assert current["Config"]["NetworkDisabled"] is True
        engine.request("POST", "/containers/" + name + "/start", timeout=10)
        current = engine.request("GET", "/containers/" + name + "/json", timeout=10)
        owner = cgroup_owner(current)
        host_metrics = cgroup_facts(owner)
        result = None
        until = time.monotonic() + 10
        while result is None and time.monotonic() < until:
            result = archive_read(engine, name, "probe.json", 2048)
            if result is None:
                time.sleep(0.02)
        assert result is not None, "kernel proof unavailable"
        assert "error" not in result, "required owned-process source unavailable"
        clock_matches = result["clock"] == clock_base()
        assert clock_matches, "original monotonic clock domain differs"
        assert result["worker"] == WORKER
        assert result["identity_bytes"] == 0
        assert not any(host_metrics.values())
        assert result["metrics"]["memory_bytes"] == 1024**3
        assert result["metrics"]["pids"] == 128 and result["metrics"]["swap"] == 0
    finally:
        try:
            if created:
                engine.request(
                    "DELETE", "/containers/" + name + "?force=true&v=true", timeout=10
                )
        finally:
            bundle.close()
